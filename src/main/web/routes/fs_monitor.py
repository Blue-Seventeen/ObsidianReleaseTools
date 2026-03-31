"""
文件系统监控 API 路由
提供文件监控、目录浏览等 API 端点
"""

from flask import Flask, request

from src.main.web.routes.utils import (
    api_error,
    api_success,
    get_json_payload,
    get_services,
    handle_route_errors,
)


def _get_repository_path_from_config() -> str:
    """从配置文件获取仓库路径"""
    from src.main.config.loader import load_config_payload

    # 优先从 resource_repository.json 获取
    try:
        repo_config = load_config_payload("resource_repository.json")
        if repo_config:
            repo_path = (
                repo_config.get("repository", {}).get("repository_directory")
                or repo_config.get("repository", {}).get("default_open_directory")
            )
            if repo_path:
                return str(repo_path)
    except Exception:
        pass

    # 兼容从 settings.json 获取
    try:
        settings = load_config_payload("settings.json")
        storage = settings.get("storage", {})
        return str(
            storage.get("repository_directory", "")
            or storage.get("default_open_directory", "")
        )
    except Exception:
        return ""


def _enrich_files_with_metadata(directory_path: str, files: list) -> list:
    """为文件列表添加元数据信息

    Args:
        directory_path: 目录路径
        files: 文件列表

    Returns:
        添加了元数据的文件列表
    """
    from src.main.articles.article_metadata_service import get_article_metadata_service
    from src.main.articles.metadata_repository import get_metadata_repository
    from pathlib import Path

    # 获取仓库路径
    repo_path = _get_repository_path_from_config()
    if not repo_path:
        return files

    # 初始化元数据服务
    service = get_article_metadata_service(repository_path=repo_path)

    # 获取元数据仓库（用于批量查询优化）
    repo = get_metadata_repository(repo_path)

    enriched_files = []
    for file_info in files:
        file_path = file_info.get("full_path") or file_info.get("path")
        if not file_path:
            enriched_files.append(file_info)
            continue

        # 查询元数据
        block = service.read_file_metadata(file_path)

        # 添加元数据字段
        enriched = dict(file_info)
        if block:
            enriched["resource_type"] = block.resource_type
            enriched["paid_price"] = block.paid_price
            enriched["tags"] = [t.to_dict() for t in block.tags]
            enriched["article_id"] = block.article_id

            # 添加标签显示
            resource_labels = {
                "private": ("私密资源", "red"),
                "local": ("本地资源", "cyan"),
                "public": ("公开资源", "green"),
                "paid": (f"付费资源 ¥{block.paid_price}" if block.paid_price else "付费资源", "orange"),
            }
            label, tone = resource_labels.get(block.resource_type, ("本地资源", "cyan"))
            enriched["resource_label"] = label
            enriched["resource_tone"] = tone
        else:
            # 默认值
            enriched["resource_type"] = "local"
            enriched["paid_price"] = None
            enriched["tags"] = []
            enriched["article_id"] = None
            enriched["resource_label"] = "本地资源"
            enriched["resource_tone"] = "cyan"

        enriched_files.append(enriched)

    return enriched_files


def register_fs_monitor_routes(app: Flask) -> None:
    """注册文件系统监控路由

    Endpoints:
        POST /api/fs/monitor/start - 开始监控指定路径
        POST /api/fs/monitor/stop - 停止监控
        GET /api/fs/monitor/status - 获取监控状态
        GET /api/fs/directory - 获取目录树
        GET /api/fs/directory/files - 获取目录文件列表
        POST /api/fs/events/poll - 轮询文件系统事件
    """

    @app.post("/api/fs/monitor/start")
    @handle_route_errors(
        default_error_code="monitor_start_error",
        exception_map={
            ValueError: ("invalid_path", 400),
            RuntimeError: ("monitor_error", 500),
        },
    )
    def start_fs_monitoring():
        """开始监控指定路径

        Request Body:
            path: 监控路径（必填）
            recursive: 是否递归监控（默认 true）
            monitor_id: 监控器ID（可选）

        Returns:
            monitor_id: 监控器ID
            path: 监控路径
            status: started
        """
        payload = get_json_payload()
        services = get_services()

        path = payload.get("path")
        if not path:
            return api_error("path is required", code="missing_path", status_code=400)

        recursive = payload.get("recursive", True)
        monitor_id = payload.get("monitor_id")

        try:
            result_id = services.fs_monitor.start_monitoring(path, recursive, monitor_id)
            return api_success({
                "monitor_id": result_id,
                "path": path,
                "recursive": recursive,
                "status": "started",
            })
        except ValueError as e:
            return api_error(str(e), code="invalid_path", status_code=400)
        except RuntimeError as e:
            return api_error(str(e), code="monitor_error", status_code=500)

    @app.post("/api/fs/monitor/stop")
    @handle_route_errors(
        default_error_code="monitor_stop_error",
    )
    def stop_fs_monitoring():
        """停止监控

        Request Body:
            monitor_id: 监控器ID（必填）

        Returns:
            monitor_id: 监控器ID
            status: stopped
        """
        payload = get_json_payload()
        services = get_services()

        monitor_id = payload.get("monitor_id")
        if not monitor_id:
            return api_error("monitor_id is required", code="missing_monitor_id", status_code=400)

        success = services.fs_monitor.stop_monitoring(monitor_id)

        if success:
            return api_success({
                "monitor_id": monitor_id,
                "status": "stopped",
            })
        else:
            return api_success({
                "monitor_id": monitor_id,
                "status": "not_found",
                "message": "监控器不存在或已停止",
            })

    @app.get("/api/fs/monitor/status")
    @handle_route_errors(
        default_error_code="monitor_status_error",
    )
    def get_fs_monitor_status():
        """获取监控状态

        Query Parameters:
            monitor_id: 监控器ID（可选）

        Returns:
            监控状态信息
        """
        services = get_services()
        monitor_id = request.args.get("monitor_id")
        status = services.fs_monitor.get_monitor_status(monitor_id)
        return api_success(status)

    @app.get("/api/fs/directory")
    @handle_route_errors(
        default_error_code="directory_error",
        exception_map={
            ValueError: ("invalid_path", 400),
        },
    )
    def get_fs_directory():
        """获取目录树

        Query Parameters:
            path: 目录路径（必填）
            recursive: 是否递归（默认 false）
            max_depth: 最大深度（默认 3）

        Returns:
            目录树结构
        """
        path = request.args.get("path")
        if not path:
            return api_error("path is required", code="missing_path", status_code=400)

        recursive = request.args.get("recursive", "false").lower() == "true"
        max_depth = request.args.get("max_depth", default=3, type=int)

        services = get_services()
        tree = services.fs_monitor.get_directory_tree(path, recursive=recursive, max_depth=max_depth)

        return api_success(tree)

    @app.get("/api/fs/directory/files")
    @handle_route_errors(
        default_error_code="directory_files_error",
        exception_map={
            ValueError: ("invalid_path", 400),
        },
    )
    def get_fs_directory_files():
        """获取目录文件列表

        Query Parameters:
            path: 目录路径（必填）
            pattern: 文件过滤模式（可选，如 *.md）

        Returns:
            文件列表
        """
        path = request.args.get("path")
        if not path:
            return api_error("path is required", code="missing_path", status_code=400)

        pattern = request.args.get("pattern")

        services = get_services()
        files = services.fs_monitor.list_directory(path, pattern=pattern)

        return api_success({
            "path": path,
            "files": files,
            "total": len(files),
        })

    @app.get("/api/fs/directory/status")
    @handle_route_errors(
        default_error_code="directory_status_error",
        exception_map={
            ValueError: ("invalid_path", 400),
        },
    )
    def get_fs_directory_status():
        """获取目录完整状态（用于被动同步）

        Query Parameters:
            path: 目录路径（必填）
            include_files: 是否包含文件列表（默认 true）
            include_tree: 是否包含目录树（默认 true）
            include_metadata: 是否包含文件元数据（默认 true）
            max_depth: 目录树最大深度（默认 2）

        Returns:
            path: 当前路径
            folders: 文件夹列表（当前目录下的子文件夹）
            files: 文件列表（当前目录下的文件，包含元数据）
            tree: 目录树结构（可选）
        """
        path = request.args.get("path")
        if not path:
            return api_error("path is required", code="missing_path", status_code=400)

        include_files = request.args.get("include_files", "true").lower() == "true"
        include_tree = request.args.get("include_tree", "true").lower() == "true"
        include_metadata = request.args.get("include_metadata", "true").lower() == "true"
        max_depth = request.args.get("max_depth", default=2, type=int)

        services = get_services()

        result = {
            "path": path,
            "folders": [],
            "files": [],
            "tree": None,
        }

        # 获取当前目录的内容
        all_items = services.fs_monitor.list_directory(path)

        # 分离文件夹和文件
        for item in all_items:
            if item.get("file_type") == "directory":
                result["folders"].append(item)
            else:
                result["files"].append(item)

        # 获取文件元数据
        if include_metadata and result["files"]:
            result["files"] = _enrich_files_with_metadata(path, result["files"])

        # 获取目录树（可选）
        if include_tree:
            result["tree"] = services.fs_monitor.get_directory_tree(
                path, recursive=True, max_depth=max_depth
            )

        return api_success(result)

    @app.post("/api/fs/events/poll")
    @handle_route_errors(
        default_error_code="events_poll_error",
    )
    def poll_fs_events():
        """轮询文件系统事件

        Request Body:
            last_event_id: 上次轮询的最后一个事件ID（可选）
            event_types: 事件类型过滤（可选，如 ["created", "modified"]）
            path_prefix: 路径前缀过滤（可选）
            limit: 最大返回事件数（默认 100）

        Returns:
            events: 事件列表
            has_more: 是否还有更多事件
        """
        payload = get_json_payload()
        services = get_services()

        last_event_id = payload.get("last_event_id")
        event_types = payload.get("event_types")
        path_prefix = payload.get("path_prefix")
        limit = payload.get("limit", 100)

        events, has_more = services.fs_monitor.poll_events(
            last_event_id=last_event_id,
            event_types=event_types,
            path_prefix=path_prefix,
            limit=limit,
        )

        return api_success({
            "events": events,
            "has_more": has_more,
            "count": len(events),
        })

    @app.post("/api/fs/events/clear")
    @handle_route_errors(
        default_error_code="events_clear_error",
    )
    def clear_fs_events():
        """清空事件队列"""
        services = get_services()
        services.fs_monitor.clear_event_queue()
        return api_success({"message": "事件队列已清空"})
