# Electron 集成说明

## 概述

项目已集成 Electron 桌面框架，允许应用作为原生桌面程序运行，并支持原生文件/文件夹选择对话框。

## 安装步骤

### 前置要求

1. **Node.js**: 需要 Node.js 16 或更高版本
   - 下载: https://nodejs.org/

2. **Python**: 需要 Python 3.8 或更高版本
   - 确保已安装项目所需的所有 Python 依赖

### 安装 Electron

#### Windows:
```batch
# 方式1: 双击运行
install_electron.bat

# 方式2: 命令行运行
npm install
```

#### Linux/Mac:
```bash
# 方式1: 运行脚本
chmod +x install_electron.sh
./install_electron.sh

# 方式2: 直接运行
npm install
```

## 启动方式

### 方式1: 使用脚本启动

#### Windows:
双击运行 `start_electron.bat`

#### Linux/Mac:
```bash
chmod +x start_electron.sh
./start_electron.sh
```

### 方式2: 使用 npm 命令

```bash
# 仅启动 Electron (需要 Python 服务器已运行)
npm run electron

# 同时启动 Python 服务器和 Electron (开发模式)
npm run electron-dev
```

### 方式3: 传统方式

```bash
# 终端1: 启动 Python 服务器
python app.py

# 终端2: 启动 Electron
npm run electron
```

## 文件说明

| 文件 | 说明 |
|------|------|
| `package.json` | Node.js 项目配置文件 |
| `electron-main.js` | Electron 主进程，创建窗口并启动 Python 服务器 |
| `electron-preload.js` | 预加载脚本，暴露安全 API 给渲染进程 |
| `install_electron.bat` | Windows 安装脚本 |
| `start_electron.bat` | Windows 启动脚本 |
| `install_electron.sh` | Linux/Mac 安装脚本 |
| `start_electron.sh` | Linux/Mac 启动脚本 |

## 功能特性

### 原生文件/文件夹选择

在 Electron 环境中，系统设置页面的"更改路径"按钮将使用原生系统对话框：

- **文件选择**: 支持选择单个文件（如浏览器可执行文件）
- **文件夹选择**: 支持选择目录

### 浏览器兼容性

如果应用在普通浏览器中运行（非 Electron），会自动降级使用 HTML5 File API，但功能受限（无法获取完整文件路径）。

## 开发说明

### 检测 Electron 环境

在前端 JavaScript 中，可以通过以下方式检测是否在 Electron 环境：

```javascript
if (window.electronAPI && window.electronAPI.isElectron) {
    // 运行在 Electron 中
} else {
    // 运行在浏览器中
}
```

### 调用 Electron API

```javascript
// 选择文件
const filePath = await window.electronAPI.selectFile({
    title: '选择文件',
    filters: [{ name: '可执行文件', extensions: ['exe'] }]
});

// 选择文件夹
const folderPath = await window.electronAPI.selectFolder({
    title: '选择文件夹'
});

// 保存文件
const savePath = await window.electronAPI.saveFile({
    title: '保存文件',
    defaultPath: 'default.txt',
    filters: [{ name: '文本文件', extensions: ['txt'] }]
});
```

## 故障排除

### 问题: 启动时显示 "Failed to load URL"

**原因**: Python 服务器未启动或端口被占用

**解决**:
1. 确保 Python 服务器正在运行: `python app.py`
2. 检查端口 5000 是否被占用
3. 使用 `npm run electron-dev` 同时启动两者

### 问题: npm install 失败

**原因**: 网络问题或 Node.js 版本过低

**解决**:
1. 检查 Node.js 版本: `node --version`
2. 尝试使用国内镜像: `npm install --registry=https://registry.npmmirror.com`

### 问题: Electron 窗口显示空白

**原因**: Flask 应用未正确加载

**解决**:
1. 打开开发者工具查看错误 (DevTools 会自动在开发模式打开)
2. 检查 Python 服务器是否正常运行
3. 访问 http://127.0.0.1:5000 确认 Flask 应用可以正常访问
