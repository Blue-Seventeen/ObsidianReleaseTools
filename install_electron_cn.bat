@echo off
setlocal
REM Electron dependency install script with China mirrors - Windows

pushd "%~dp0" >nul

echo ====================================
echo Installing Electron dependencies
echo China mirror mode
echo ====================================
echo.

where node >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Node.js was not found.
    echo Please install Node.js first: https://nodejs.org/
    echo.
    pause
    popd >nul
    exit /b 1
)

where npm >nul 2>nul
if errorlevel 1 (
    echo [ERROR] npm was not found.
    echo Please reinstall Node.js with npm enabled.
    echo.
    pause
    popd >nul
    exit /b 1
)

set "ELECTRON_MIRROR=https://npmmirror.com/mirrors/electron/"
set "ELECTRON_BUILDER_BINARIES_MIRROR=https://npmmirror.com/mirrors/electron-builder-binaries/"

echo [INFO] Node version:
node --version
echo [INFO] npm version:
call npm --version
echo.

echo [INFO] Running npm install with npmmirror registry...
call npm install --registry=https://registry.npmmirror.com
if errorlevel 1 (
    echo.
    echo [ERROR] npm install failed.
    echo Please check your network or proxy settings.
    echo.
    pause
    popd >nul
    exit /b 1
)

if not exist "node_modules\.bin\electron.cmd" (
    echo.
    echo [ERROR] Electron binary was not installed under node_modules.
    echo.
    pause
    popd >nul
    exit /b 1
)

echo.
echo ====================================
echo Installation complete
echo ====================================
echo.

popd >nul
endlocal
