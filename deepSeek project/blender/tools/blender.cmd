@echo off
rem ---------------------------------------------------------------------------
rem Unified entry point for launching Blender in this project (batch version).
rem
rem Why .cmd and not .ps1: this machine's PowerShell execution policy blocks
rem scripts, while .cmd is unaffected and works from both agents and humans.
rem
rem It does three things:
rem   1. Pins the Blender executable path (currently 5.2.3 LTS portable build).
rem   2. Redirects config/scripts/extensions into the project-local
rem      env\blender-user, keeping the old 4.2 profile in %APPDATA% untouched and
rem      keeping all writes inside the sandbox-writable workspace.
rem   3. Passes arguments and the exit code straight through.
rem
rem NOTE: keep this file ASCII-only. cmd.exe reads it in the OEM code page and
rem multibyte CJK comments can corrupt parsing.
rem
rem Usage:
rem   tools\blender.cmd --version
rem   tools\blender.cmd -b --factory-startup --python tools\verify_env.py -- --render renders\x.png
rem ---------------------------------------------------------------------------

setlocal

set "PROJECT_ROOT=%~dp0.."
set "BLENDER_EXE=D:\tools\blender-5.2.3-windows-x64\blender.exe"

if not exist "%BLENDER_EXE%" (
    echo [blender.cmd] Missing executable: %BLENDER_EXE% 1>&2
    echo [blender.cmd] See docs\WORKLOG.md for redeployment steps. 1>&2
    exit /b 127
)

set "BLENDER_USER_RESOURCES=%PROJECT_ROOT%\env\blender-user"
set "BLENDER_USER_CONFIG=%BLENDER_USER_RESOURCES%\config"
set "BLENDER_USER_SCRIPTS=%BLENDER_USER_RESOURCES%\scripts"
set "BLENDER_USER_EXTENSIONS=%BLENDER_USER_RESOURCES%\extensions"

if not exist "%BLENDER_USER_RESOURCES%" mkdir "%BLENDER_USER_RESOURCES%"

"%BLENDER_EXE%" %*
exit /b %ERRORLEVEL%
