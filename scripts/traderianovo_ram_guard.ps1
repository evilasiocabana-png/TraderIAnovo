param(
    [int]$Port = 8532,
    [int]$MemoryLimitMB = 1600,
    [int]$CheckIntervalSeconds = 60,
    [int]$HealthyLogIntervalSeconds = 600,
    [int]$HealthFailureThreshold = 5,
    [switch]$Once
)

$ErrorActionPreference = "Continue"
$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$DashboardPath = Join-Path $ProjectRoot "dashboard_app.py"
$RuntimeDir = Join-Path $ProjectRoot ".traderia\runtime"
$LogPath = Join-Path $RuntimeDir "streamlit_ram_guard.jsonl"
$LastHealthyLogAt = [datetime]::MinValue
$ConsecutiveHealthFailures = 0
$TrackedProcessId = 0
$GuardStatePath = Join-Path $RuntimeDir 'streamlit_ram_guard_state.json'
$GuardStartedAt = (Get-Process -Id $PID).StartTime.ToUniversalTime().ToString('o')
$LastCompletedAt = $null
$RecoveryAttempt = $null
try {
    if (Test-Path -LiteralPath $GuardStatePath) {
        $RecoveryAttempt = (Get-Content -LiteralPath $GuardStatePath -Raw | ConvertFrom-Json).recovery_attempt
    }
} catch { }
$Mutex = New-Object System.Threading.Mutex(
    $false,
    "Local\TraderIANovoRamGuard_$Port"
)
if (-not $Mutex.WaitOne(0)) {
    exit 0
}

function Write-GuardState {
    param([string]$Phase)
    $state = [ordered]@{
        version = 1
        updated_at = [datetime]::UtcNow.ToString('o')
        guard_pid = $PID
        guard_started_at = $GuardStartedAt
        phase = $Phase
        last_completed_at = $script:LastCompletedAt
        memory_limit_mb = $MemoryLimitMB
        check_interval_seconds = $CheckIntervalSeconds
        tracked_process_id = $script:TrackedProcessId
        recovery_attempt = $script:RecoveryAttempt
    }
    try {
        New-Item -ItemType Directory -Force -Path $RuntimeDir | Out-Null
        $temporaryState = "$GuardStatePath.$PID.new"
        $state | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $temporaryState -Encoding UTF8 -ErrorAction Stop
        Move-Item -LiteralPath $temporaryState -Destination $GuardStatePath -Force -ErrorAction Stop
    } catch { }
}

function Record-RecoveryAttempt {
    param([string]$Reason, [int]$PreviousProcessId = 0)
    $script:RecoveryAttempt = [ordered]@{
        attempted_at = [datetime]::UtcNow.ToString('o')
        reason = $Reason
        previous_process_id = $PreviousProcessId
    }
    Write-GuardState -Phase 'RECOVERING'
}

function Write-GuardLog {
    param(
        [string]$Event,
        [object]$Payload
    )
    New-Item -ItemType Directory -Force -Path $RuntimeDir | Out-Null
    $record = [ordered]@{
        timestamp = (Get-Date).ToString("o")
        event = $Event
        payload = $Payload
    }
    try {
        ($record | ConvertTo-Json -Compress -Depth 6) |
            Add-Content -Path $LogPath -Encoding UTF8 -ErrorAction Stop
    } catch {
        return
    }
}

function Get-TraderIAStreamlitProcess {
    if ($script:TrackedProcessId -gt 0) {
        $tracked = Get-Process -Id $script:TrackedProcessId -ErrorAction SilentlyContinue
        if ($null -ne $tracked) {
            return [PSCustomObject]@{
                ProcessId = $script:TrackedProcessId
                Name = $tracked.ProcessName
                WorkingSetMB = [math]::Round($tracked.WorkingSet64 / 1MB, 2)
            }
        }
        $script:TrackedProcessId = 0
    }
    $listeningOwners = @(
        netstat -ano -p tcp |
            Select-String -Pattern ":$Port\s+.*LISTENING\s+(\d+)\s*$" |
            ForEach-Object { [int]$_.Matches[0].Groups[1].Value } |
            Select-Object -Unique
    )
    foreach ($processId in $listeningOwners) {
        $process = Get-Process -Id $processId -ErrorAction SilentlyContinue
        if ($null -ne $process) {
            $script:TrackedProcessId = $processId
            [PSCustomObject]@{
                ProcessId = $processId
                Name = $process.ProcessName
                WorkingSetMB = [math]::Round($process.WorkingSet64 / 1MB, 2)
            }
            break
        }
    }
}

function Remove-DuplicateTraderIAListeners {
    param(
        [int]$KeepProcessId
    )
    $listeningOwners = @(
        netstat -ano -p tcp |
            Select-String -Pattern ":$Port\s+.*LISTENING\s+(\d+)\s*$" |
            ForEach-Object { [int]$_.Matches[0].Groups[1].Value } |
            Select-Object -Unique
    )
    foreach ($processId in $listeningOwners) {
        if ($processId -eq $KeepProcessId) {
            continue
        }
        $process = Get-CimInstance Win32_Process `
            -Filter "ProcessId = $processId" `
            -ErrorAction SilentlyContinue
        $commandLine = [string]$process.CommandLine
        if ($commandLine -notmatch "streamlit" -or $commandLine -notmatch "dashboard_app\.py") {
            continue
        }
        Write-GuardLog -Event "duplicate_listener_stopped" -Payload @{
            port = $Port
            kept_process_id = $KeepProcessId
            stopped_process_id = $processId
            command_line = $commandLine
        }
        Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
    }
}

function Start-TraderIAStreamlit {
    $python = (Get-Command python -ErrorAction SilentlyContinue).Source
    if (-not $python) {
        Write-GuardLog -Event "start_failed" -Payload @{ reason = "python_not_found" }
        return
    }
    $script = @"
`$env:TRADERIA_DEMO_EXECUTION_ENABLED='1'
`$env:TRADERIA_EXECUTION_ACCOUNT_MODE='DEMO'
`$env:TRADERIA_REAL_EXECUTION_ENABLED='0'
`$env:TRADERIA_DEMO_ACCOUNT_LOGIN='61628148'
`$env:TRADERIA_DEMO_ACCOUNT_SERVER='Pepperstone-Demo'
`$env:TRADERIA_WEEKLY_ROBOT_SCHEDULE_ENABLED='1'
`$env:TRADERIA_MT5_INPROCESS_ENABLED='1'
`$env:TRADERIA_MT5_MARKET_DATA_EXTERNAL_PROCESS_ENABLED='1'
`$env:TRADERIA_MT5_WARM_CACHE_ENABLED='1'
`$env:TRADERIA_MT5_REPORT_EXTERNAL_PROCESS_ENABLED='1'
`$env:TRADERIA_MT5_EXECUTION_READ_EXTERNAL_PROCESS_ENABLED='1'
`$env:TRADERIA_MT5_EXTERNAL_TIMEOUT_SECONDS='30'
`$env:TRADERIA_MT5_ONLINE_MAX_CANDLES='260'
`$env:TRADERIA_MT5_REQUEST_QUEUE_TTL_SECONDS='10'
`$env:TRADERIA_MT5_EXECUTION_READ_CACHE_SECONDS='10'
`$env:TRADERIA_MT5_SERVER_TIME_CACHE_SECONDS='10'
`$env:TRADERIA_MT5_REPORT_EXTERNAL_TIMEOUT_SECONDS='15'
`$env:TRADERIA_MT5_EXECUTION_READ_TIMEOUT_SECONDS='8'
`$env:MT5_PATH=Join-Path `$env:LOCALAPPDATA 'TraderIANovo\MT5-Demo\terminal64.exe'
`$env:MT5_PORTABLE='1'
Set-Location '$ProjectRoot'
& '$python' -m streamlit run '$DashboardPath' --server.port $Port --server.address 127.0.0.1 --server.headless true --server.fileWatcherType none --browser.gatherUsageStats false
"@
    $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($script))
    Start-Process -FilePath "powershell.exe" -WindowStyle Hidden -ArgumentList @(
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-EncodedCommand",
        $encoded
    ) | Out-Null
    Write-GuardLog -Event "started" -Payload @{ port = $Port; memory_limit_mb = $MemoryLimitMB }
}

function Test-TraderIAStreamlitHealth {
    try {
        $response = Invoke-WebRequest `
            -Uri "http://127.0.0.1:$Port/_stcore/health" `
            -UseBasicParsing `
            -TimeoutSec 15 `
            -ErrorAction Stop
        return [int]$response.StatusCode -eq 200
    } catch {
        return $false
    }
}

function Invoke-GuardCycle {
    $processes = @(Get-TraderIAStreamlitProcess)
    if ($processes.Count -eq 0 -and (Test-TraderIAStreamlitHealth)) {
        & "$env:LOCALAPPDATA/Python/pythoncore-3.14-64/python.exe" (Join-Path $PSScriptRoot "ensure_runtime_started.py")
        return
    }
    if ($processes.Count -eq 0) {
        Record-RecoveryAttempt -Reason 'not_running'
        Write-GuardLog -Event "not_running" -Payload @{ port = $Port }
        Start-TraderIAStreamlit
        return
    }
    Remove-DuplicateTraderIAListeners -KeepProcessId $processes[0].ProcessId
    if (-not (Test-TraderIAStreamlitHealth)) {
        $script:ConsecutiveHealthFailures += 1
        Write-GuardLog -Event "health_check_pending" -Payload @{
            port = $Port
            process_ids = @($processes | Select-Object -ExpandProperty ProcessId)
            consecutive_failures = $script:ConsecutiveHealthFailures
            threshold = $HealthFailureThreshold
        }
        if ($script:ConsecutiveHealthFailures -lt $HealthFailureThreshold) {
            return
        }
        Record-RecoveryAttempt -Reason 'health_failures' -PreviousProcessId $processes[0].ProcessId
        foreach ($proc in $processes) {
            Stop-Process -Id $proc.ProcessId -Force -ErrorAction SilentlyContinue
        }
        $script:TrackedProcessId = 0
        $script:ConsecutiveHealthFailures = 0
        Start-Sleep -Seconds 3
        Start-TraderIAStreamlit
        return
    }
    $script:ConsecutiveHealthFailures = 0
    & "$env:LOCALAPPDATA/Python/pythoncore-3.14-64/python.exe" (Join-Path $PSScriptRoot "ensure_runtime_started.py")
    $cycleVerified = ($LASTEXITCODE -eq 0)
    if (-not $cycleVerified) {
        Write-GuardLog -Event "cycle_not_confirmed" -Payload @{ port = $Port; server_responding = $true; cycle_confirmed = $false }
    }
    foreach ($proc in $processes) {
        if ([double]$proc.WorkingSetMB -ge $MemoryLimitMB) {
            Record-RecoveryAttempt -Reason 'memory_limit' -PreviousProcessId $proc.ProcessId
            Write-GuardLog -Event "memory_limit_reached" -Payload $proc
            Stop-Process -Id $proc.ProcessId -Force -ErrorAction SilentlyContinue
            $script:TrackedProcessId = 0
            Start-Sleep -Seconds 3
            Start-TraderIAStreamlit
        } else {
            $now = Get-Date
            if ($cycleVerified -and (($now - $script:LastHealthyLogAt).TotalSeconds -ge $HealthyLogIntervalSeconds)) {
                Write-GuardLog -Event "healthy" -Payload $proc
                $script:LastHealthyLogAt = $now
            }
        }
    }
}

try {
    do {
        Write-GuardState -Phase 'CHECKING'
        Invoke-GuardCycle
        $script:LastCompletedAt = [datetime]::UtcNow.ToString('o')
        Write-GuardState -Phase 'COMPLETED'
        if ($Once) {
            break
        }
        Start-Sleep -Seconds $CheckIntervalSeconds
    } while ($true)
} finally {
    $Mutex.ReleaseMutex()
    $Mutex.Dispose()
}
