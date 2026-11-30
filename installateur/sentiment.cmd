@echo off
setlocal
"%~dp0python\python.exe" -s "%~dp0python\Scripts\sentiment-script.py" %*
exit /b %ERRORLEVEL%
