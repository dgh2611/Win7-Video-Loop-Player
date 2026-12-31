@echo off
cd /d "%~dp0"
if exist "%~dp0Win7VideoLoopPlayer.exe" (
  start "" "%~dp0Win7VideoLoopPlayer.exe" %*
  exit /b 0
)
if not exist "%~dp0python38\python.exe" (
  echo [INFO] Downloading portable Python 3.8.10 x64 ~8MB...
  powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; try{[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12}catch{}; $urls=@('https://mirrors.huaweicloud.com/python/3.8.10/python-3.8.10-embed-amd64.zip','https://www.python.org/ftp/python/3.8.10/python-3.8.10-embed-amd64.zip'); $z=Join-Path (Get-Location) 'python38.zip'; foreach($u in $urls){try{(New-Object Net.WebClient).DownloadFile($u,$z); break}catch{Write-Host 'Mirror failed:' $u}}; if(Test-Path $z){try{Add-Type -AssemblyName System.IO.Compression.FileSystem; [System.IO.Compression.ZipFile]::ExtractToDirectory($z,(Join-Path (Get-Location) 'python38')); Write-Host '[OK] Portable Python installed'}catch{Write-Host '[ERROR] Unzip failed, need .NET 4.5+'}; Remove-Item $z -Force} else {Write-Host '[ERROR] Python download failed'}"
)
set "PY="
if exist "%~dp0python38\python.exe" set "PY=%~dp0python38\python.exe"
where pythonw.exe >nul 2>nul
if not defined PY if %errorlevel%==0 set "PY=pythonw.exe"
if not defined PY (
  where python.exe >nul 2>nul
  if %errorlevel%==0 set "PY=python.exe"
)
if not defined PY if exist "C:\Python38\python.exe" set "PY=C:\Python38\python.exe"
if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python38\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python38\python.exe"
if not defined PY for /d %%D in ("%USERPROFILE%\.workbuddy\binaries\python\versions\*") do (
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
