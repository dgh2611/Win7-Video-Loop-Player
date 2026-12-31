@echo off
cd /d "%~dp0"
if exist "%~dp0vlc\libvlc.dll" (
  echo [INFO] Portable VLC already installed: %~dp0vlc
  pause
  exit /b 0
)
echo ============================================
echo  Downloading portable VLC 3.0.21 x64 ~75MB
echo  Target: %~dp0vlc
echo ============================================
powershell -NoProfile -ExecutionPolicy Bypass -Command "try{[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12}catch{}; $u='https://download.videolan.org/pub/videolan/vlc/3.0.21/win64/vlc-3.0.21-win64.zip'; $z=Join-Path (Get-Location) 'vlc-3.0.21-win64.zip'; Write-Host 'Downloading...'; Invoke-WebRequest -Uri $u -OutFile $z -UseBasicParsing; Add-Type -AssemblyName System.IO.Compression.FileSystem; $t=Join-Path (Get-Location) '_vlc_tmp'; if(Test-Path $t){Remove-Item $t -Recurse -Force}; [System.IO.Compression.ZipFile]::ExtractToDirectory($z,$t); Move-Item (Join-Path $t 'vlc-3.0.21') (Join-Path (Get-Location) 'vlc'); Remove-Item $t -Recurse -Force; Remove-Item $z -Force; Write-Host 'Done'"
if exist "%~dp0vlc\libvlc.dll" (
  echo [OK] Portable VLC installed. Run launcher bat now.
) else (
  echo [FAILED] Check network, or download manually:
  echo https://download.videolan.org/pub/videolan/vlc/3.0.21/win64/vlc-3.0.21-win64.zip
  echo and rename vlc-3.0.21 folder to vlc
)
pause
