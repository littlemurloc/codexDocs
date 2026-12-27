@echo off
setlocal
cd /d "%~dp0.."
"D:\tools\IndexTTS2\index-tts\.venv\Scripts\python.exe" -B -u -X utf8 tools\qwen_voice.py %*
if errorlevel 1 pause
