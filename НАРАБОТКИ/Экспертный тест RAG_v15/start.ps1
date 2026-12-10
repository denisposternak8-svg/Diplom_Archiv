param([Parameter(Mandatory=$true, Position=0, ValueFromRemainingArguments=$true)][string[]]$Patents)
$ErrorActionPreference = 'Stop'
$baseDir = Split-Path $PSScriptRoot
$runtime = Join-Path $baseDir 'Локальный ИИ'
$python = Join-Path $baseDir 'служебное/rag_20261204/Scripts/python.exe'
$model = Join-Path $runtime 'Модели/Ternary-Bonsai-2-9B-PQ2_0.gguf'
$params = @('-m', ('"' + $model + '"'), '--alias', 'bonsai-2-9b', '--host', '127.0.0.1', '--port', '8546', '-c', '8192', '-t', '6', '-ngl', '0', '--parallel', '1')
$server = Start-Process -FilePath (Join-Path $runtime 'llama-cpu/llama-server.exe') -ArgumentList $params -PassThru -WindowStyle Hidden -RedirectStandardError (Join-Path $PSScriptRoot 'server.log')
try {
    $ready = $false
    for ($i=0; $i -lt 180; $i++) {
        if ($server.HasExited) { throw 'Сервер завершился при запуске' }
        try { $ready = (Invoke-RestMethod 'http://127.0.0.1:8546/health' -TimeoutSec 2).status -eq 'ok' } catch {}
        if ($ready) { break }
        Start-Sleep -Seconds 1
    }
    if (-not $ready) { throw 'Сервер не ответил' }
    & $python (Join-Path $PSScriptRoot 'run.py') @Patents
    if ($LASTEXITCODE -ne 0) { throw "Код завершения $LASTEXITCODE" }
} finally {
    if (-not $server.HasExited) { $server.Kill(); $server.WaitForExit() }
}
