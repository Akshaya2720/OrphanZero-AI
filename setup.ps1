$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
function Invoke-CheckedPython {
    param([string[]]$Arguments)
    & $script:PythonPath @Arguments
    if ($LASTEXITCODE -ne 0) { throw 'Python command failed. Check the error above and README.md. No other interpreter will be installed.' }
}
$script:PythonPath = (Get-Command python -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
Invoke-CheckedPython -Arguments @('-c','import sys,platform; print(sys.executable,sys.version,platform.machine()); sys.exit(0 if sys.version_info >= (3,10) and sys.maxsize > 2**32 else 1)')
if (!(Test-Path '.venv\Scripts\python.exe')) { Invoke-CheckedPython -Arguments @('-m','venv','.venv') }
$script:PythonPath = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
Invoke-CheckedPython -Arguments @('-V')
Invoke-CheckedPython -Arguments @('-m','pip','install','--only-binary=:all:','--dry-run','-r','requirements.txt')
Invoke-CheckedPython -Arguments @('-m','pip','install','--only-binary=:all:','-r','requirements.txt')
Invoke-CheckedPython -Arguments @('-m','pip','check')
Invoke-CheckedPython -Arguments @('-m','pytest','-q')
Write-Output 'Setup passed. Run .\start.ps1'
