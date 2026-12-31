@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist "%~dp0Win7VideoLoopPlayer.exe" (
  start "" "%~dp0Win7VideoLoopPlayer.exe" %*
  exit /b 0
)
set "PY="

rem 1) PATH 中查找 Python（优先无控制台的 pythonw.exe）
where pythonw.exe >nul 2>nul
if %errorlevel%==0 set "PY=pythonw.exe"
if not defined PY (
  where python.exe >nul 2>nul
  if %errorlevel%==0 set "PY=python.exe"
)

rem 2) 常见安装位置
if not defined PY if exist "C:\Python38\pythonw.exe" set "PY=C:\Python38\pythonw.exe"
if not defined PY if exist "C:\Python38\python.exe" set "PY=C:\Python38\python.exe"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python38\pythonw.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python38\pythonw.exe"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python38\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python38\python.exe"

if not defined PY (
  echo [错误] 未找到 Python 3.8（Win7 最高支持 3.8.10）
  echo 请下载安装 64 位版本：https://www.python.org/downloads/release/python-3810/
  echo 安装时勾选 "Add Python 3.8 to PATH"，然后重新双击本文件。
  echo.
  pause
  exit /b 1
)

"%PY%" "%~dp0player.py" %*
if %errorlevel% neq 0 pause
