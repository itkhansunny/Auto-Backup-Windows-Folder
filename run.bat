@echo off
setlocal

set "SCRIPT_DIR=%~dp0"
set "SCRIPT=%SCRIPT_DIR%backup_user_folders.py"

if not exist "%SCRIPT%" (
    echo Python script not found: %SCRIPT%
    pause
    exit /b 1
)

where py >nul 2>nul
if %errorlevel%==0 (
    py -3 "%SCRIPT%"
) else (
    python "%SCRIPT%"
)

echo.
echo Finished. Press any key to close.
pause >nul
endlocal
