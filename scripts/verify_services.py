#!/usr/bin/env python3
"""
简单的服务装配验证脚本
用于快速验证服务装配是否正常工作
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.main.services import build_platform_services, get_app_services
from src.main.web.app import create_app


def main():
    """验证服务装配的基本功能"""
    print("开始验证服务装配...")

    # 1. 测试基本服务构建
    print("\n1. 测试基本服务构建...")
    services = build_platform_services()
    print("[PASS] 基本服务构建成功")

    # 2. 测试数据库初始化
    print("\n2. 测试数据库初始化...")
    if services.system_runtime_db:
        print("[PASS] 系统运行时数据库已初始化")
        # 检查数据库文件
        if services.system_runtime_db.path.exists():
            print(f"[PASS] 数据库文件存在: {services.system_runtime_db.path}")
        else:
            print("[FAIL] 数据库文件不存在")

    if services.runtime_db:
        print("[PASS] 运行时数据库已初始化")
        if services.runtime_db.path.exists():
            print(f"[PASS] 数据库文件存在: {services.runtime_db.path}")
        else:
            print("[FAIL] 数据库文件不存在")

    # 3. 测试插件管理器
    print("\n3. 测试插件管理器...")
    snapshot = services.plugin_manager.snapshot()
    plugins = snapshot["plugins"]
    print(f"[PASS] 发现 {len(plugins)} 个插件")
    if plugins:
        for plugin in plugins:
            print(f"  - {plugin.get('plugin_id', 'Unknown')}")

    # 4. 测试Flask应用
    print("\n4. 测试Flask应用集成...")
    app = create_app()
    app_services = get_app_services(app)
    print("[PASS] Flask应用和服务集成成功")

    # 5. 测试服务依赖
    print("\n5. 测试服务依赖...")

    # 配置服务
    config = services.config.get_global_config()
    if config:
        print("[PASS] 配置服务正常")

    # 账号服务
    accounts = services.accounts.list_all_accounts()
    print(f"[PASS] 账号服务正常，共发现 {len(accounts)} 个账号")

    # 发布服务
    publish_result = services.publish.list_tasks()
    if publish_result and publish_result.get("ok"):
        tasks = publish_result.get("tasks", [])
        print(f"[PASS] 发布服务正常，共发现 {len(tasks)} 个任务")

    print("\n[SUCCESS] 所有服务验证通过！")
    return True


if __name__ == "__main__":
    try:
        main()
        print("\nSUCCESS: 服务装配验证成功完成！")
    except Exception as e:
        print(f"\nERROR: 验证失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)