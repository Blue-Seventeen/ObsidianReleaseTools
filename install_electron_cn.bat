@echo off
REM Electron Install Script with China Mirror

echo ====================================
echo Installing Electron (China Mirror)
echo ====================================
echo.

REM Set China mirror for Electron
set ELECTRON_MIRROR=https://npmmirror.com/mirrors/electron/
set ELECTRON_CUSTOM_DIR={{ version }}

echo Installing Electron...
echo.

call npm install electron --save-dev

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERROR] Installation failed
    echo Please check your internet connection
    pause
    exit /b 1
)

echo.
echo ====================================
echo Installation Complete!
echo ====================================
echo.
pause
