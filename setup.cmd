@echo off
rem Bug Factory (Windows): forwards to bugfactory.py setup
setlocal
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 "%~dp0bugfactory.py" setup %*
) else (
  python "%~dp0bugfactory.py" setup %*
)
exit /b %errorlevel%
