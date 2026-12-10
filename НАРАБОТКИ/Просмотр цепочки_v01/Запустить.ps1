$ErrorActionPreference = 'Stop'
$baseDir = Split-Path $PSScriptRoot
$python = Join-Path $baseDir 'служебное/rag_20261204/Scripts/python.exe'
Set-Location -LiteralPath $PSScriptRoot
Write-Host 'Откройте http://127.0.0.1:8765 . Для остановки страницы нажмите Ctrl+C.'
& $python -B -u server.py
