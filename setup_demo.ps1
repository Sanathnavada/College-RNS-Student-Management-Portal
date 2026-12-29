param([switch]$NoStart, [int]$Port = 8000)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
function Run-Checked {
    param([string]$Program, [string[]]$Arguments)
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Command failed: $Program $($Arguments -join ' ')" }
}
if ($Port -lt 1 -or $Port -gt 65535) { throw 'Port must be between 1 and 65535.' }
$demoPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$uvTool = Get-Command uv -ErrorAction SilentlyContinue
if (-not $uvTool) { throw 'Install uv and add it to PATH, then re-run setup_demo.ps1.' }
$uvExecutable = $uvTool.Source
$env:UV_PYTHON_INSTALL_DIR = Join-Path $PSScriptRoot '.python'
if (-not (Test-Path -LiteralPath $demoPython)) { Run-Checked $uvExecutable @('venv', '--python', '3.11', '.venv') }
Run-Checked $demoPython @('-c', 'import sys; assert sys.version_info[:2] == (3, 11), "Use a Python 3.11 .venv for this legacy app"')
Run-Checked $uvExecutable @('pip', 'install', '--python', $demoPython, '-r', 'requirements.txt')
Run-Checked $demoPython @('scripts/prepare_local_data.py')
Run-Checked $demoPython @('manage.py', 'migrate', '--noinput', '--settings=config.settings')
Run-Checked $demoPython @('manage.py', 'seed_demo', '--settings=config.settings')
Run-Checked $demoPython @('manage.py', 'check', '--settings=config.settings')
Write-Host "Ready: http://127.0.0.1:$Port/"
if (-not $NoStart) { Run-Checked $demoPython @('manage.py', 'runserver', "127.0.0.1:$Port", '--noreload', '--settings=config.settings') }
