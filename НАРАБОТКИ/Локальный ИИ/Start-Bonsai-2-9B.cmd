@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_model.ps1" -Model 9B
if errorlevel 1 pause
