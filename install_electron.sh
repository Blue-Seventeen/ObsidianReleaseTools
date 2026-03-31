#!/bin/bash

# Electron 安装脚本 - Linux/Mac

echo "===================================="
echo "Obsidian Publisher - Electron 安装"
echo "===================================="
echo ""

# 检查 Node.js 是否已安装
if ! command -v node &> /dev/null; then
    echo "[错误] 未检测到 Node.js"
    echo "请先安装 Node.js: https://nodejs.org/"
    exit 1
fi

echo "[1/2] 检测到 Node.js 版本:"
node --version
echo ""

echo "[2/2] 正在安装 Electron 及依赖..."
npm install
if [ $? -ne 0 ]; then
    echo "[错误] npm install 失败"
    exit 1
fi

echo ""
echo "===================================="
echo "安装完成！"
echo "===================================="
echo ""
echo "启动方式:"
echo "  - 运行: ./start_electron.sh"
echo "  - 或运行: npm run electron-dev"
echo ""
