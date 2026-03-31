const { app, BrowserWindow, ipcMain, dialog, Menu } = require('electron');
const path = require('path');
const { spawn } = require('child_process');

let mainWindow = null;
let pythonProcess = null;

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
    // Remove default menu bar
    Menu.setApplicationMenu(null);

    await startPythonServer();
    createWindow();
});

app.on('window-all-closed', () => {
    // On macOS, keep app running when all windows are closed
    if (process.platform !== 'darwin') {
        // Kill Python server when quitting
        if (pythonProcess) {
            pythonProcess.kill();
        }
        app.quit();
    }
});

app.on('activate', () => {
    if (mainWindow === null) {
        createWindow();
    }
});

app.on('before-quit', () => {
    // Cleanup Python process
    if (pythonProcess) {
        pythonProcess.kill();
    }
});
