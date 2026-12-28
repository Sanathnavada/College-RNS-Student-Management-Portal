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
if ($uvTool) { $uvExecutable = $uvTool.Source }
else {
    $uvExecutable = Join-Path $PSScriptRoot '.bootstrap\Scripts\uv.exe'
    if (-not (Test-Path -LiteralPath $uvExecutable)) {
        $bootstrapPython = Get-Command python -ErrorAction SilentlyContinue
        if ($bootstrapPython) { Run-Checked $bootstrapPython.Source @('-m', 'venv', '.bootstrap') }
        else {
            $pythonLauncher = Get-Command py -ErrorAction SilentlyContinue
            if (-not $pythonLauncher) { throw 'Install Python 3.9+ (python.org), then re-run setup-demo.ps1.' }
            Run-Checked $pythonLauncher.Source @('-3', '-m', 'venv', '.bootstrap')
        }
        Run-Checked (Join-Path $PSScriptRoot '.bootstrap\Scripts\python.exe') @('-m', 'pip', 'install', 'uv==0.14.0')
    }
}
$env:UV_PYTHON_INSTALL_DIR = Join-Path $PSScriptRoot '.python'
if (-not (Test-Path -LiteralPath $demoPython)) { Run-Checked $uvExecutable @('venv', '--python', '3.11', '.venv') }
Run-Checked $demoPython @('-c', 'import sys; assert sys.version_info[:2] == (3, 11), "Use a Python 3.11 .venv for this legacy app"')
Run-Checked $uvExecutable @('pip', 'install', '--python', $demoPython, '-r', 'requirements-demo.txt')
Run-Checked $demoPython @('manage.py', 'migrate', '--noinput', '--settings=student_management_system.settings_local')
Run-Checked $demoPython @('manage.py', 'seed_demo', '--settings=student_management_system.settings_local')
Run-Checked $demoPython @('manage.py', 'check', '--settings=student_management_system.settings_local')
Write-Host "Ready: http://127.0.0.1:$Port/"
if (-not $NoStart) { Run-Checked $demoPython @('manage.py', 'runserver', "127.0.0.1:$Port", '--noreload', '--settings=student_management_system.settings_local') }
