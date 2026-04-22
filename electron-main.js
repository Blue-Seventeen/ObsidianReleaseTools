const { app, BrowserWindow, ipcMain, dialog, Menu, session } = require('electron');
const path = require('path');
const { spawn } = require('child_process');
const fs = require('fs');

// 忽略 SSL 证书错误（仅开发环境，解决 DevTools 连接 Google 服务失败的问题）
app.commandLine.appendSwitch('ignore-certificate-errors');
// 禁用 GPU 硬件加速（可选，解决某些渲染问题）
// app.disableHardwareAcceleration();

let mainWindow = null;
let pythonProcess = null;
let isQuitting = false;

// Single instance lock - 防止多实例运行导致缓存冲突
const gotTheLock = app.requestSingleInstanceLock();

if (!gotTheLock) {
    // 如果已经有实例在运行，退出当前实例
    console.log('Another instance is already running, quitting...');
    app.quit();
}

// 清理 GPU/磁盘缓存目录
function cleanupCacheDirectories() {
    const userDataPath = app.getPath('userData');
    const cacheDirs = ['Cache', 'Code Cache', 'GPUCache', 'DawnCache'];

    for (const dir of cacheDirs) {
        const cachePath = path.join(userDataPath, dir);
        try {
            if (fs.existsSync(cachePath)) {
                fs.rmSync(cachePath, { recursive: true, force: true });
                console.log(`Cleaned up cache directory: ${dir}`);
            }
        } catch (err) {
            console.log(`Cache cleanup warning for ${dir}:`, err.message);
        }
    }
}

// 清理可能残留的锁文件
function cleanupLockFiles() {
    const userDataPath = app.getPath('userData');
    const lockFiles = ['SingletonLock', 'SingletonCookie', 'SingletonSocket'];

    for (const file of lockFiles) {
        const lockPath = path.join(userDataPath, file);
        try {
            if (fs.existsSync(lockPath)) {
                fs.unlinkSync(lockPath);
                console.log(`Cleaned up lock file: ${file}`);
            }
        } catch (err) {
            // 忽略清理错误
        }
    }
}

// 优雅关闭 Python 进程（Windows 兼容）
function gracefulShutdown(callback) {
    if (isQuitting) return;
    isQuitting = true;

    console.log('Shutting down gracefully...');

    if (pythonProcess) {
        console.log('Sending shutdown request to Python server...');

        // 先尝试通过 API 优雅关闭
        const http = require('http');
        const req = http.request({
            hostname: '127.0.0.1',
            port: 5000,
            path: '/api/system/shutdown',
            method: 'POST',
            timeout: 3000
        }, (res) => {
            console.log('Python server acknowledged shutdown');
            setTimeout(() => {
                forceKillPythonProcess();
                if (callback) callback();
            }, 1000);
        });

        req.on('error', () => {
            // API 调用失败，强制杀死进程
            console.log('API shutdown failed, force killing Python server');
            forceKillPythonProcess();
            setTimeout(() => {
                if (callback) callback();
            }, 500);
        });

        req.on('timeout', () => {
            console.log('API shutdown timeout, force killing Python server');
            req.destroy();
            forceKillPythonProcess();
            setTimeout(() => {
                if (callback) callback();
            }, 500);
        });

        req.end();
    } else {
        if (callback) callback();
    }
}

// 强制杀死 Python 进程及其子进程（Windows 兼容）
function forceKillPythonProcess() {
    if (!pythonProcess) return;

    const pid = pythonProcess.pid;
    console.log(`Force killing Python process tree (PID: ${pid})...`);

    if (process.platform === 'win32') {
        // Windows: 使用 taskkill 杀死整个进程树
        spawn('taskkill', ['/pid', String(pid), '/f', '/t'], {
            stdio: 'ignore'
        });
    } else {
        // Unix: 使用 SIGKILL
        try {
            process.kill(-pid, 'SIGKILL');  // 负号表示进程组
        } catch (e) {
            pythonProcess.kill('SIGKILL');
        }
    }

    pythonProcess = null;
}

// Start Python Flask server
function startPythonServer() {
    const pythonScript = path.join(__dirname, 'app.py');
    const pythonExecutable = process.platform === 'win32' ? 'python' : 'python3';

    pythonProcess = spawn(pythonExecutable, [pythonScript], {
        cwd: __dirname,
        stdio: 'inherit'
    });

    pythonProcess.on('error', (error) => {
        console.error('Failed to start Python server:', error);
    });

    pythonProcess.on('exit', (code) => {
        console.log(`Python server exited with code ${code}`);
    });

    // Wait a bit for the server to start
    return new Promise((resolve) => {
        setTimeout(resolve, 2000);
    });
}

function createWindow() {
    mainWindow = new BrowserWindow({
        width: 1400,
        height: 900,
        minWidth: 1200,
        minHeight: 700,
        frame: false,              // Hide default title bar
        titleBarStyle: 'hidden',   // Hide title bar on macOS
        backgroundColor: '#0d0d14', // Match app background
        webPreferences: {
            nodeIntegration: false,
            contextIsolation: true,
            preload: path.join(__dirname, 'electron-preload.js')
        },
        icon: path.join(__dirname, 'res', 'icon.png'),
    });

    // Load the Flask app
    mainWindow.loadURL('http://127.0.0.1:5000');

    // Maximize window on startup
    mainWindow.maximize();

    // Open DevTools (remove the environment check for easier debugging)
    mainWindow.webContents.openDevTools();

    // Register F12 to toggle DevTools
    mainWindow.webContents.on('before-input-event', (event, input) => {
        if (input.key === 'F12') {
            if (mainWindow.webContents.isDevToolsOpened()) {
                mainWindow.webContents.closeDevTools();
            } else {
                mainWindow.webContents.openDevTools();
            }
        }
    });

    mainWindow.on('closed', () => {
        mainWindow = null;
    });
}

// IPC handlers for file/folder dialogs
ipcMain.handle('select-file', async (event, options = {}) => {
    const result = await dialog.showOpenDialog(mainWindow, {
        title: options.title || '选择文件',
        defaultPath: options.defaultPath || undefined,
        properties: ['openFile'],
        filters: options.filters || []
    });

    if (result.canceled || result.filePaths.length === 0) {
        return null;
    }

    return result.filePaths[0];
});

ipcMain.handle('select-folder', async (event, options = {}) => {
    const result = await dialog.showOpenDialog(mainWindow, {
        title: options.title || '选择文件夹',
        defaultPath: options.defaultPath || undefined,
        properties: ['openDirectory']
    });

    if (result.canceled || result.filePaths.length === 0) {
        return null;
    }

    return result.filePaths[0];
});

ipcMain.handle('save-file', async (event, options = {}) => {
    const result = await dialog.showSaveDialog(mainWindow, {
        title: options.title || '保存文件',
        defaultPath: options.defaultPath || '',
        filters: options.filters || []
    });

    if (result.canceled || !result.filePath) {
        return null;
    }

    return result.filePath;
});

// Window control handlers
ipcMain.handle('window-minimize', () => {
    if (mainWindow) {
        mainWindow.minimize();
    }
});

ipcMain.handle('window-maximize', () => {
    if (mainWindow) {
        if (mainWindow.isMaximized()) {
            mainWindow.unmaximize();
        } else {
            mainWindow.maximize();
        }
    }
});

ipcMain.handle('window-close', () => {
    if (mainWindow) {
        mainWindow.close();
    }
});

ipcMain.handle('window-is-maximized', () => {
    if (mainWindow) {
        return mainWindow.isMaximized();
    }
    return false;
});

// App lifecycle
app.on('ready', async () => {
    // 清理残留锁文件（只在必要时清理）
    cleanupLockFiles();

    // 注意：不再每次启动都清理缓存，只在出现问题时处理
    // 如果遇到 "Unable to create cache" 错误，请手动运行清理脚本

    // Remove default menu bar
    Menu.setApplicationMenu(null);

    await startPythonServer();
    createWindow();
});

// 当第二个实例尝试启动时，聚焦到已有窗口
app.on('second-instance', () => {
    if (mainWindow) {
        if (mainWindow.isMinimized()) {
            mainWindow.restore();
        }
        mainWindow.focus();
    }
});

app.on('window-all-closed', () => {
    // On macOS, keep app running when all windows are closed
    if (process.platform !== 'darwin') {
        gracefulShutdown(() => {
            app.quit();
        });
    }
});

app.on('activate', () => {
    if (mainWindow === null) {
        createWindow();
    }
});

app.on('before-quit', (event) => {
    if (isQuitting) return;

    // 阻止默认退出，先完成优雅关闭
    event.preventDefault();
    gracefulShutdown(() => {
        app.exit(0);
    });
});
