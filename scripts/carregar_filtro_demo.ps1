param([switch]$CheckOnly)
$ErrorActionPreference = 'Stop'
$project = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$dashboard = Join-Path $project 'dashboard_app.py'
$runtime = Join-Path $project '.traderia\runtime'

function Get-Panel {
    $owners = @(Get-NetTCPConnection -LocalPort 8532 -State Listen -ErrorAction Stop |
        Select-Object -ExpandProperty OwningProcess -Unique)
    if ($owners.Count -ne 1) { throw 'Nao ha um unico painel confirmado na porta 8532.' }
    $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$($owners[0])"
    if ($proc.Name -notmatch '^python(w)?\.exe$' -or
        $proc.CommandLine -notmatch 'streamlit\s+run') {
        throw 'A porta nao pertence ao painel deste projeto. Nada foi encerrado.'
    }
    # Resolve the actual process argument against its own cwd, not this shell's.
    # Both absolute and relative launchers must identify this exact dashboard.
    $verify = @'
import sys
from pathlib import Path
import psutil
p = psutil.Process(int(sys.argv[1]))
a = p.cmdline()
valid = len(a) >= 5 and a[1:4] == ['-m', 'streamlit', 'run']
target = (Path(p.cwd()) / a[4]).resolve() if valid else None
print('PANEL_IDENTITY_OK' if target == Path(sys.argv[2]).resolve() else 'PANEL_IDENTITY_REJECTED')
'@
    $identity = & $proc.ExecutablePath -c $verify $proc.ProcessId $dashboard
    if ($LASTEXITCODE -ne 0 -or $identity -ne 'PANEL_IDENTITY_OK') {
        throw 'Diretorio e argumento do painel nao confirmam este projeto. Nada foi encerrado.'
    }
    return $proc
}

function Test-Guard {
    $state = Get-Content (Join-Path $runtime 'streamlit_ram_guard_state.json') -Raw | ConvertFrom-Json
    $age = ([DateTimeOffset]::UtcNow - [DateTimeOffset]$state.updated_at).TotalSeconds
    $guard = Get-CimInstance Win32_Process -Filter "ProcessId=$($state.guard_pid)"
    $scriptPath = Join-Path $PSScriptRoot 'traderianovo_ram_guard.ps1'
    if ($age -lt -5 -or $age -gt 90 -or -not $guard -or
        $guard.CommandLine -notmatch [regex]::Escape($scriptPath)) {
        throw 'Recuperacao automatica do painel nao confirmada; nada foi encerrado.'
    }
}

try {
    $config = Get-Content (Join-Path $runtime 'gold_volatility_config.json') -Raw | ConvertFrom-Json
    if ($config.enabled -ne $true -or $config.version -ne 'DEMO_GOLD_CLOSED_M5_V2' -or $config.mode -ne 'DEMO') {
        throw 'Solicitacao do filtro Demo nao esta preparada.'
    }
    $first = Get-Panel
    Test-Guard
    if ($CheckOnly) { Write-Output 'PRECHECK_OK'; return }
    Write-Host 'Carregar filtro do ouro na DEMO antes de compartilhar sinais com a Real.'
    Write-Host 'Reinicia apenas o painel/ciclo Demo. Nao encerra MT5 nem executor Real.'
    Write-Host 'Ao retomar, o robo pode gerar sinais e enviar ordens nas contas autorizadas.'
    $answer = Read-Host 'Digite ATIVAR para executar, ou Enter para cancelar'
    if ($answer.Trim() -ine 'ATIVAR') { Write-Host 'Cancelado; nada reiniciado.'; return }
    $latest = Get-Panel
    Test-Guard
    if ($latest.ProcessId -ne $first.ProcessId -or $latest.CreationDate -ne $first.CreationDate) {
        throw 'Painel mudou durante a confirmacao. Nao repita; solicite nova verificacao.'
    }
    $process = Get-Process -Id $latest.ProcessId
    if ([Math]::Abs(($process.StartTime - [datetime]$latest.CreationDate).TotalSeconds) -gt 1) {
        throw 'Identidade do processo mudou. Nada encerrado.'
    }
    Stop-Process -InputObject $process -ErrorAction Stop
    Write-Host 'Aguardando a protecao existente recuperar o painel com a versao nova...'
    $deadline = [DateTimeOffset]::UtcNow.AddSeconds(100)
    do {
        Start-Sleep -Seconds 2
        try {
            $newPanel = Get-Panel
            if ($newPanel.ProcessId -ne $first.ProcessId) {
                $health = Invoke-WebRequest 'http://127.0.0.1:8532/_stcore/health' -UseBasicParsing -TimeoutSec 3
                if ($health.Content.Trim() -eq 'ok') {
                    Write-Host 'Novo painel respondendo. Abra/atualize o TraderIA local para carregar a sessao.'
                    Write-Host 'Isso ainda nao confirma avaliacao do filtro. Solicite a conferencia do ciclo e do recibo Demo.'
                    return
                }
            }
        } catch { }
    } while ([DateTimeOffset]::UtcNow -lt $deadline)
    throw 'Recuperacao nao confirmada no prazo. Nao repita; solicite verificacao.'
} catch {
    Write-Warning $_.Exception.Message
    exit 1
}
