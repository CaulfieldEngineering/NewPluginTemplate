@echo off
rem Double-click to build this plug-in on this Windows PC: the plug-in, then its installer.
rem It runs scripts\win\Build-All.ps1, the same steps GitHub runs (scripts\README.md). Nothing is uploaded, and nothing
rem is installed outside this folder.
rem From a terminal: "Build.bat web" adds the web version; "Build.bat nopause" does not wait or open a folder.
setlocal
cd /d "%~dp0"

set "WEB=-NoWeb"
set "WAIT=1"
:args
if "%~1"=="" goto check
if /i "%~1"=="web" set "WEB="
if /i "%~1"=="nopause" set "WAIT="
shift
goto args

:check
python -c "import sys; sys.exit(sys.version_info < (3, 9))" >nul 2>&1
if errorlevel 1 (
    echo Python 3.9 or newer is needed to build, and this PC does not have it. Get it from https://www.python.org/downloads/
    echo and tick "Add python.exe to PATH" while installing. Then run this again.
    set "CODE=1"
    goto end
)

powershell -NoProfile -ExecutionPolicy Bypass -File scripts\win\Build-All.ps1 %WEB%
set "CODE=%ERRORLEVEL%"
echo.
if "%CODE%"=="0" (
    echo BUILD FINISHED. The plug-in and its installer are in the build folder.
    if defined WAIT for /d %%d in (build\plugin\*_artefacts) do if exist "%%d\Release" start "" "%%d\Release"
) else (
    echo BUILD FAILED. The lines above say which step, and scripts\results has the details.
)

:end
if defined WAIT pause
exit /b %CODE%
