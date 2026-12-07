$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (!(Test-Path '.venv\Scripts\python.exe')) { py -3 -m venv .venv; if ($LASTEXITCODE) { throw 'Virtual environment creation failed' } }
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
& $python -m pip install -r backend\requirements.txt
if ($LASTEXITCODE) { throw 'Python dependency installation failed' }
if (!(Test-Path 'backend\.env')) { Copy-Item backend\.env.example backend\.env }
Push-Location frontend
try { npm ci; if ($LASTEXITCODE) { throw 'npm installation failed' } } finally { Pop-Location }
Start-Process -FilePath $python -ArgumentList '-m','uvicorn','app.main:app','--app-dir','backend','--host','127.0.0.1','--port','8000' -WorkingDirectory $PSScriptRoot
Set-Location frontend
npm run dev -- --host 127.0.0.1
