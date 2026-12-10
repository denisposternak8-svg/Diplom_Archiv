$ErrorActionPreference = 'Stop'
$studyDir = $PSScriptRoot
$draftsDir = Split-Path $studyDir -Parent
$modelDir = Join-Path $draftsDir 'Локальный ИИ'
$ready = $false
try { $ready = (Invoke-RestMethod 'http://127.0.0.1:8087/health' -TimeoutSec 2).status -eq 'ok' } catch {}
if (-not $ready) { & (Join-Path $modelDir 'start_model.ps1') -Model 8B -NoBrowser }
$pythonExe = Join-Path $studyDir 'venv/Scripts/pythonw.exe'
$codeDir = Join-Path $studyDir 'Рабочая копия'
$mainPath = Join-Path $codeDir 'main.py'
Start-Process -FilePath $pythonExe -ArgumentList ('"' + $mainPath + '"') -WorkingDirectory $codeDir -WindowStyle Hidden
Write-Output 'Приложение открыто. Модель остаётся запущенной до Stop-Bonsai.cmd.'
