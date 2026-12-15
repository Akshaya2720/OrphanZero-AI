$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (!(Test-Path '.venv\Scripts\python.exe')) { throw 'Run .\setup.ps1 first.' }
if (!(Test-Path 'Workspace.html')) { throw 'Frontend missing. Run npm ci and npm run build.' }
& .\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
