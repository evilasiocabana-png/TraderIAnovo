param([switch]$CheckOnly)

$ErrorActionPreference = 'Stop'
$project = Join-Path $HOME 'OneDrive\Documentos\traderiaianovo'
$worker = Join-Path $project 'scripts\run_additional_real.py'
$python = Join-Path $HOME 'AppData\Local\Python\pythoncore-3.14-64\python.exe'
$statusFile = Join-Path $project '.traderia\accounts\real-51618035\status.json'

function Find-RealWorker {
    $s = Get-Content -LiteralPath $statusFile -Raw | ConvertFrom-Json
    if ($s.login -ne 51618035 -or $s.server -ne 'PepperstoneBS-MT5-Live01') {
        throw 'O status nao corresponde a conta Real esperada. Nada foi encerrado.'
    }
    $age = ([DateTimeOffset]::UtcNow - [DateTimeOffset]$s.updated_at).TotalSeconds
    if ($age -lt -5 -or $age -gt 35 -or $s.status -ne 'FOLLOW_WAITING_DEMO') {
        throw 'O executor nao esta confirmado como aguardando a Demo. Nenhum processo foi encerrado.'
    }
    $procId = [int]$s.pid
    if ($procId -le 0) { throw 'PID da conta Real invalido.' }
    $proc = Get-CimInstance -ClassName Win32_Process -Filter "ProcessId = $procId"
    $workerPattern = '(?i)(?:^|[\s"])' + [regex]::Escape($worker) + '(?=$|[\s"])'
    if (-not $proc -or $proc.Name -notmatch '^pythonw?\.exe$' -or $proc.CommandLine -notmatch $workerPattern) {
        throw 'Nao foi possivel identificar o executor exato da Real. Nenhum processo foi encerrado.'
    }
    return $proc
}

try {
    if (-not (Test-Path -LiteralPath $python -PathType Leaf) -or
        -not (Test-Path -LiteralPath $worker -PathType Leaf) -or
        -not (Select-String -LiteralPath (Join-Path $project 'infrastructure\execution\mt5_demo_execution_provider.py') -SimpleMatch 'TRADERIA_REAL_TP_ONE_TICK' -Quiet)) {
        throw 'Nao encontrei o ajuste e o executor no projeto. Nada foi alterado.'
    }
    $first = Find-RealWorker
    if ($CheckOnly) { Write-Output 'PRECHECK_OK'; return }
    Write-Host 'TraderIA Novo - executor da conta REAL (nao fecha a Demo nem o MetaTrader).'
    Write-Host 'Durante o reinicio, o TraderIA para brevemente de gerenciar a conta Real.'
    Write-Host 'Ao iniciar, o executor pode enviar ordens reais conforme a configuracao ja existente.'
    Write-Host 'Novas entradas originais e reforcos na Real exigirao permissao M29 da mesma fonte/ativo Demo.'
    $confirmation = [string](Read-Host 'Digite ATIVAR para carregar a politica M29 na Real, ou Enter para cancelar')
    if ($confirmation.Trim() -ine 'ATIVAR') {
        Write-Host 'Cancelado. Nada foi alterado.'
        return
    }
    $latest = Find-RealWorker
    if ($first.ProcessId -ne $latest.ProcessId -or $first.CreationDate -ne $latest.CreationDate) {
        throw 'O executor mudou durante a confirmacao. Nenhum processo foi encerrado.'
    }
    $process = Get-Process -Id $latest.ProcessId
    if ([Math]::Abs(($process.StartTime - [datetime]$latest.CreationDate).TotalSeconds) -gt 1) {
        throw 'O processo mudou. Nenhum processo foi encerrado.'
    }
    Stop-Process -InputObject $process -ErrorAction Stop
    if (-not $process.WaitForExit(5000)) { throw 'O executor antigo nao saiu. Nao iniciei outro.' }
    $env:TRADERIA_REAL_TP_ONE_TICK = '1'
    Set-Location -LiteralPath $project
    $runtimeRoot = Split-Path -Parent $statusFile
    $workerOut = Join-Path $runtimeRoot 'background.out.log'
    $workerErr = Join-Path $runtimeRoot 'background.err.log'
    Write-Host 'Iniciando somente o executor Real em segundo plano...'
    Start-Process -FilePath $python -ArgumentList ('"' + $worker + '"') -WorkingDirectory $project -WindowStyle Hidden -RedirectStandardOutput $workerOut -RedirectStandardError $workerErr
    $deadline = [DateTimeOffset]::UtcNow.AddSeconds(45)
    do {
        Start-Sleep -Milliseconds 500
        try {
            $running = Find-RealWorker
            $confirmed = Get-Content -LiteralPath $statusFile -Raw | ConvertFrom-Json
            if ($running.ProcessId -ne $first.ProcessId -and
                $confirmed.pid -eq $running.ProcessId -and
                $confirmed.real_tp_one_tick -eq $true -and
                $confirmed.real_entry_policy -eq 'DEMO_PARALLEL_M29_AUTHORIZED_SOURCE_V3' -and
                $confirmed.real_equity_entry_filter -eq 'DEMO_M29_PERMISSION_REQUIRED' -and
                $confirmed.source_exit_management -eq 'RECORDED_SOURCE_EXITS_V1') {
                Write-Host 'CONFIRMADO: Real em segundo plano, filtro M29 por fonte/ativo, um tick e saidas por modelo ativos.'
                Write-Host 'Pode fechar esta janela e a janela antiga. Mantenha MT5 e TraderIA funcionando.'
                return
            }
        } catch { }
    } while ([DateTimeOffset]::UtcNow -lt $deadline)
    throw 'Nao confirmei o novo executor em 45 segundos. Nao repita o reinicio; solicite verificacao do status e dos logs.'
} catch {
    Write-Warning $_.Exception.Message
    exit 1
}
