@echo off
cd /d "%~dp0"
if exist "%~dp0Win7VideoLoopPlayer.exe" (
  start "" "%~dp0Win7VideoLoopPlayer.exe" %*
  exit /b 0
)
set "PY="
where pythonw.exe >nul 2>nul
if %errorlevel%==0 set "PY=pythonw.exe"
if not defined PY (
  where python.exe >nul 2>nul
  if %errorlevel%==0 set "PY=python.exe"
)
if not defined PY if exist "C:\Python38\pythonw.exe" set "PY=C:\Python38\pythonw.exe"
if not defined PY if exist "C:\Python38\python.exe" set "PY=C:\Python38\python.exe"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python38\pythonw.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python38\pythonw.exe"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python38\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python38\python.exe"
if not defined PY for /d %%D in ("%USERPROFILE%\.workbuddy\binaries\python\versions\*") do (
  if not defined PY if exist "%%D\pythonw.exe" set "PY=%%D\pythonw.exe"
  if not defined PY if exist "%%D\python.exe" set "PY=%%D\python.exe"
)
if not defined PY (
  echo [ERROR] Python 3.8 not found. Install Python 3.8.10 x64:
  echo https://www.python.org/downloads/release/python-3810/
  echo Then run this file again.
  pause
  exit /b 1
)
"%PY%" "%~dp0player.py" %*
if %errorlevel% neq 0 pause
