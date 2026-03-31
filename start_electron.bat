@echo off
REM Electron Start Script - Windows

echo ====================================
echo Starting Obsidian Publisher
echo ====================================
echo.

REM Check if node_modules exists
if not exist "node_modules\" (
    echo [INFO] First run, installing dependencies...
    call install_electron.bat
    if %ERRORLEVEL% NEQ 0 (
        pause
        exit /b 1
    )
)

echo Starting Electron application...
echo.

call npm run electron

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] Failed to start
    pause
)
