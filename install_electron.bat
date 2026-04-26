@echo off
setlocal
REM Electron dependency install script - Windows

pushd "%~dp0" >nul

echo ====================================
echo Installing Electron dependencies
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

if "%ELECTRON_MIRROR%"=="" set "ELECTRON_MIRROR=https://npmmirror.com/mirrors/electron/"
if "%ELECTRON_BUILDER_BINARIES_MIRROR%"=="" set "ELECTRON_BUILDER_BINARIES_MIRROR=https://npmmirror.com/mirrors/electron-builder-binaries/"

echo [INFO] Node version:
node --version
echo [INFO] npm version:
call npm --version
echo [INFO] Electron mirror:
echo %ELECTRON_MIRROR%
echo.

echo [INFO] Running npm install...
call npm install
if errorlevel 1 (
    echo.
    echo [ERROR] npm install failed.
    echo If the network is slow, try: install_electron_cn.bat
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
