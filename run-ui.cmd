@echo off
rem Bug Factory (Windows): forwards to bugfactory.py ui
setlocal
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 "%~dp0bugfactory.py" ui %*
) else (
  python "%~dp0bugfactory.py" ui %*
)
exit /b %errorlevel%
