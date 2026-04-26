@echo off
setlocal
REM Electron Start Script - Windows

pushd "%~dp0" >nul

echo ====================================
echo Starting Obsidian Publisher
echo ====================================
echo.

where npm >nul 2>nul
if errorlevel 1 (
    echo [ERROR] npm was not found. Please install Node.js first.
    echo Download: https://nodejs.org/
    echo.
    pause
    popd >nul
    exit /b 1
)

REM Check if dependencies are installed.
if not exist "node_modules\.bin\electron.cmd" (
    echo [INFO] First run, installing dependencies...
    call "%~dp0install_electron.bat"
    if errorlevel 1 (
        popd >nul
        exit /b 1
    )
)

echo Starting Electron application...
echo.

call npm run electron

if errorlevel 1 (
    echo.
    echo [ERROR] Failed to start
    pause
    popd >nul
    exit /b 1
)

popd >nul
endlocal
