@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在生成安装包...
echo.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\build_windows.ps1"
if errorlevel 1 (
  echo.
  echo 生成运行程序失败。
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\build_installer.ps1"
if errorlevel 1 (
  echo.
  echo 生成安装包失败。
  pause
  exit /b 1
)
echo.
echo 完成。
echo 安装包位置：release\PddCollector_Setup_0.2.0.exe
echo 运行程序位置：dist\拼多多竞品资料采集助手\拼多多竞品资料采集助手.exe
pause
