$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/../backend"
$server=Start-Process -FilePath .venv/Scripts/python.exe -ArgumentList '-m','uvicorn','app.main:app','--port','8000' -WindowStyle Hidden -PassThru
try {
 $ready=$false
 for($i=0;$i -lt 40;$i++){
  Start-Sleep -Seconds 1
  if($server.HasExited){throw 'API exited. Run the manual backend command to see details.'}
  try {$ready=(Invoke-RestMethod http://127.0.0.1:8000/api/health -TimeoutSec 2).status -eq 'ok'} catch {}
  if($ready){break}
 }
 if(!$ready){throw 'Backend did not respond'}
 Write-Host 'Studio http://localhost:5173  Swagger http://localhost:8000/docs'
 Set-Location ../frontend
 npm.cmd run dev
 if($LASTEXITCODE){throw 'Vite exited with an error'}
} finally {if(!$server.HasExited){Stop-Process -Id $server.Id}}
