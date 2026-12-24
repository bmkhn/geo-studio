@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" py -3.14 -m venv .venv || goto failed
".venv\Scripts\python.exe" -m pip install --only-binary=:all: -r requirements.txt || goto failed
echo Ready. Open Launch.cmd.
pause
exit /b 0
:failed
echo Check your internet connection and install Python 3.14 x64 with the py launcher.
pause
exit /b 1
