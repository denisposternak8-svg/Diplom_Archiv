$pidFile=Join-Path $PSScriptRoot 'server.pid'
if(Test-Path -LiteralPath $pidFile){
 $p=Get-Process -Id ([int](Get-Content -LiteralPath $pidFile)) -ErrorAction SilentlyContinue
 if($p -and $p.Path -eq (Join-Path $PSScriptRoot 'llama-cpu/llama-server.exe')){Stop-Process -Id $p.Id}
}