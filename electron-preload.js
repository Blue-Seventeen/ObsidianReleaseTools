/**
 * Electron Preload Script
 *
 * This script runs before the web page loads and exposes
 * a safe API to the renderer process via contextBridge.
 */

const { contextBridge, ipcRenderer } = require('electron');

// Expose protected methods that allow the renderer process to use
// the ipcRenderer without exposing the entire object
contextBridge.exposeInMainWorld('electronAPI', {
    // File selection
    selectFile: (options) => ipcRenderer.invoke('select-file', options),
    selectFolder: (options) => ipcRenderer.invoke('select-folder', options),
    saveFile: (options) => ipcRenderer.invoke('save-file', options),

    // Window controls
    windowMinimize: () => ipcRenderer.invoke('window-minimize'),
    windowMaximize: () => ipcRenderer.invoke('window-maximize'),
    windowClose: () => ipcRenderer.invoke('window-close'),
    windowIsMaximized: () => ipcRenderer.invoke('window-is-maximized'),

    // Platform info
    platform: process.platform,

    // Check if running in Electron
    isElectron: true
});
