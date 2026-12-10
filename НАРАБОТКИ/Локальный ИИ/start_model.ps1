param([ValidateSet('9B','27B')][string]$Model='9B',[switch]$NoBrowser)
$ErrorActionPreference='Stop'
$base=$PSScriptRoot
$exe=Join-Path $base 'llama-cpu/llama-server.exe'
$modelFile=Join-Path $base ('Модели/Ternary-Bonsai-2-'+$Model+'-PQ2_0.gguf')
if(-not(Test-Path -LiteralPath $modelFile)){throw 'Model missing'}
$pidFile=Join-Path $base 'server.pid'
if(Test-Path $pidFile){$old=Get-Process -Id ([int](Get-Content $pidFile)) -ErrorAction SilentlyContinue;if($old -and $old.Path -eq $exe){Stop-Process -Id $old.Id}}
$arguments='-m "'+$modelFile+'" --host 127.0.0.1 --port 8087 -c 4096 -t 6 -ngl 0 --parallel 1'
$process=Start-Process -FilePath $exe -ArgumentList $arguments -WindowStyle Hidden -RedirectStandardOutput (Join-Path $base 'server.stdout.log') -RedirectStandardError (Join-Path $base 'server.stderr.log') -PassThru
$process.Id | Set-Content $pidFile
Write-Output ('Starting Bonsai 2 '+$Model+' on http://127.0.0.1:8087; see logs for readiness')
if(-not $NoBrowser){Start-Process 'http://127.0.0.1:8087'}
