@echo off
setlocal
chcp 65001 >nul
set "PY=D:\tools\IndexTTS2\index-tts\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"
"%PY%" -B -X utf8 "%~dp0check_wav.py"
pause
