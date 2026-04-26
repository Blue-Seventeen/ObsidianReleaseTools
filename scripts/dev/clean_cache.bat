@echo off
REM Clean Electron Cache - Run this if you see "Unable to create cache" error

echo Cleaning Electron cache...

REM Kill any running processes
taskkill /f /im python.exe 2>nul
taskkill /f /im electron.exe 2>nul

REM Clean Electron cache directories
if exist "%APPDATA%\electron\Cache" rmdir /s /q "%APPDATA%\electron\Cache"
if exist "%APPDATA%\electron\Code Cache" rmdir /s /q "%APPDATA%\electron\Code Cache"
if exist "%APPDATA%\electron\GPUCache" rmdir /s /q "%APPDATA%\electron\GPUCache"
if exist "%APPDATA%\electron\DawnCache" rmdir /s /q "%APPDATA%\electron\DawnCache"

echo.
echo Cache cleaned successfully!
echo You can now run start_electron.bat
pause
