@echo off
powershell.exe -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "%~dp0relay.ps1" Enable
set "result=%errorlevel%"
pause
exit /b %result%
