@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist "%~dp0vlc\libvlc.dll" (
  echo [提示] 便携版 VLC 已安装：%~dp0vlc
  pause
  exit /b 0
)
echo ============================================
echo  下载便携版 VLC 3.0.21 (64位，约 75MB)
echo  目标目录：%~dp0vlc
echo ============================================
powershell -NoProfile -ExecutionPolicy Bypass -Command "try{[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12}catch{}; $u='https://download.videolan.org/pub/videolan/vlc/3.0.21/win64/vlc-3.0.21-win64.zip'; $z=Join-Path (Get-Location) 'vlc-3.0.21-win64.zip'; Write-Host '正在下载，请稍候...'; Invoke-WebRequest -Uri $u -OutFile $z -UseBasicParsing; Add-Type -AssemblyName System.IO.Compression.FileSystem; $t=Join-Path (Get-Location) '_vlc_tmp'; if(Test-Path $t){Remove-Item $t -Recurse -Force}; [System.IO.Compression.ZipFile]::ExtractToDirectory($z,$t); Move-Item (Join-Path $t 'vlc-3.0.21') (Join-Path (Get-Location) 'vlc'); Remove-Item $t -Recurse -Force; Remove-Item $z -Force; Write-Host '安装完成'"
if exist "%~dp0vlc\libvlc.dll" (
  echo [完成] 现在可直接双击「启动播放器.bat」运行，无需安装 VLC。
) else (
  echo [失败] 请检查网络连接，或手动下载 https://download.videolan.org/pub/videolan/vlc/3.0.21/win64/vlc-3.0.21-win64.zip 并把 vlc-3.0.21 目录改名为 vlc。
)
pause
