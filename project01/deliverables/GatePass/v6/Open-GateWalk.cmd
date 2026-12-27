@echo off
setlocal
set "BLENDER=D:\tools\blender-5.2.3-windows-x64\blender.exe"
if defined BLENDER_EXE set "BLENDER=%BLENDER_EXE%"
if not exist "%BLENDER%" (
  echo Blender not found. Set BLENDER_EXE to the full executable path.
  pause
  exit /b 1
)
start "" "%BLENDER%" --disable-autoexec "%~dp0GateWalk.blend" --python "%~dp0start_panel.py"
