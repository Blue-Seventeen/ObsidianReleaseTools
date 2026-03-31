import os

from src.main.web.app import create_app


app = create_app()


if __name__ == "__main__":
    # 禁用 watchdog 对 plugins 目录的监控
    # 方式1: 设置环境变量让 watchdog 使用 stat 而非 inotify
    # 方式2: 使用 exclude_patterns 排除特定目录
    app.run(
        debug=True,
        use_reloader=False,  # 禁用 reloader，避免进程残留导致端口占用
        reloader_type="stat",  # 使用 stat 轮询而非 watchdog
        exclude_patterns=[
            "*/plugins/*",
            "*\\plugins\\*",
            "*/res/cache/*",
            "*\\res\\cache\\*",
        ],
    )
