#!/bin/bash

# Electron 启动脚本 - Linux/Mac

echo "===================================="
echo "启动 Obsidian Publisher (Electron)"
echo "===================================="
echo ""

# 检查 node_modules 是否存在
if [ ! -d "node_modules" ]; then
    echo "[提示] 首次运行，需要先安装依赖"
    chmod +x install_electron.sh
    ./install_electron.sh
    if [ $? -ne 0 ]; then
        exit 1
    fi
fi

echo "正在启动 Electron 应用..."
echo ""

npm run electron

if [ $? -ne 0 ]; then
    echo ""
    echo "[错误] 启动失败"
fi
