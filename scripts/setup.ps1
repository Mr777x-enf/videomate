$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/.."
foreach($tool in 'python','node','npm.cmd','psql','pg_isready'){Get-Command $tool | Out-Null}
pg_isready
if($LASTEXITCODE){throw 'Start PostgreSQL first'}
foreach($dir in 'frontend','backend'){if(!(Test-Path "$dir/.env")){Copy-Item "$dir/.env.example" "$dir/.env"}}
Set-Location frontend
npm.cmd ci
if($LASTEXITCODE){throw 'npm ci failed'}
Set-Location ../backend
python -c "import sys; assert sys.version_info >= (3,11)"
if($LASTEXITCODE){throw 'Python 3.11 or later required'}
if(!(Test-Path .venv/Scripts/python.exe)){python -m venv .venv}
$py='.venv/Scripts/python.exe'
& $py -m pip install -r requirements.txt
if($LASTEXITCODE){throw 'pip install failed'}
& $py -c "from app.config import binaries; import subprocess; binaries(); [subprocess.run([tool,'-version'],check=True,stdout=subprocess.DEVNULL) for tool in ('ffmpeg','ffprobe')]"
if($LASTEXITCODE){throw 'FFmpeg or FFprobe unavailable'}
& $py bootstrap.py
if($LASTEXITCODE){throw 'Configure backend/.env, then rerun setup'}
