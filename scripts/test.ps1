$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/../backend"
.venv/Scripts/python.exe -m pytest -q
if($LASTEXITCODE){throw 'Backend tests failed'}
Set-Location ../frontend
npm.cmd run lint
if($LASTEXITCODE){throw 'Lint failed'}
npm.cmd run build
if($LASTEXITCODE){throw 'Frontend build failed'}
