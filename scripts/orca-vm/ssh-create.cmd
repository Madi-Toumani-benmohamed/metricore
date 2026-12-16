@echo off
REM SSH create script wrapper for Windows
REM Invokes the PowerShell script with proper interpreter

setlocal enabledelayedexpansion

REM Pass through all environment variables to PowerShell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0\ssh-create.ps1"
exit /b %ERRORLEVEL%