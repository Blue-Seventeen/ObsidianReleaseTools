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

    @app.post("/api/fs/file/open")
    @handle_route_errors(
        default_error_code="file_open_error",
        exception_map={
            FileNotFoundError: ("file_not_found", 404),
            ValueError: ("invalid_path", 400),
        },
    )
    def open_file():
        """用系统默认编辑器打开文件（优先使用 Obsidian URL）

        Request Body:
            path: 文件路径（必填）

        Returns:
            success: 是否成功
            message: 结果消息
            obsidian_url: Obsidian URL（如果是 Obsidian 仓库）
            method: 打开方式 ("obsidian" 或 "system")
        """
        import json
        import subprocess
        import sys
        from pathlib import Path
        from urllib.parse import quote

        payload = get_json_payload()
        file_path = payload.get("path")

        if not file_path:
            return api_error("path is required", code="missing_path", status_code=400)

        path = Path(file_path)
        if not path.exists():
            return api_error(f"文件不存在: {file_path}", code="file_not_found", status_code=404)

        # 获取仓库根路径
        repo_path = _get_repository_path_from_config()

        # 检测是否是 Obsidian 仓库
        if repo_path:
            repo_path_obj = Path(repo_path)
            obsidian_folder = repo_path_obj / ".obsidian"

            if obsidian_folder.exists() and obsidian_folder.is_dir():
                # 这是 Obsidian 仓库，尝试获取 vault 名称
                vault_name = None

                # 尝试从 .obsidian/app.json 读取 vault 名称
                app_json_path = obsidian_folder / "app.json"
                if app_json_path.exists():
                    try:
                        with open(app_json_path, "r", encoding="utf-8") as f:
                            app_config = json.load(f)
                            vault_name = app_config.get("vault")
                    except Exception:
                        pass

                # 如果没有配置 vault 名称，使用文件夹名称
                if not vault_name:
                    vault_name = repo_path_obj.name

                # 计算文件相对于仓库的相对路径
                try:
                    relative_path = path.relative_to(repo_path_obj)
                    # URL 编码路径，Obsidian 使用正斜杠
                    encoded_path = quote(str(relative_path).replace("\\", "/"))
                    encoded_vault = quote(vault_name)

                    # 构建 Obsidian URL
                    obsidian_url = f"obsidian://open?vault={encoded_vault}&file={encoded_path}"

                    return api_success({
                        "message": f"已打开 Obsidian 文件: {file_path}",
                        "obsidian_url": obsidian_url,
                        "vault": vault_name,
                        "method": "obsidian"
                    })
                except ValueError:
                    # 文件不在仓库路径下，使用系统编辑器
                    pass

        # 不是 Obsidian 仓库或文件不在仓库中，使用系统默认编辑器
        try:
            if sys.platform == "win32":
                # Windows: 使用 start 命令打开文件
                subprocess.run(["start", "", str(path)], shell=True, check=True)
            elif sys.platform == "darwin":
                # macOS: 使用 open 命令
                subprocess.run(["open", str(path)], check=True)
            else:
                # Linux: 使用 xdg-open
                subprocess.run(["xdg-open", str(path)], check=True)

            return api_success({
                "message": f"已用系统编辑器打开文件: {file_path}",
                "method": "system"
            })
        except Exception as e:
            return api_error(f"打开文件失败: {str(e)}", code="file_open_error", status_code=500)

    @app.post("/api/fs/file/locate")
    @handle_route_errors(
        default_error_code="file_locate_error",
        exception_map={
            FileNotFoundError: ("file_not_found", 404),
            ValueError: ("invalid_path", 400),
        },
    )
    def locate_file():
        """打开文件所在目录（定位文件）

        Request Body:
            path: 文件路径（必填）

        Returns:
            success: 是否成功
            message: 结果消息
        """
        import subprocess
        import sys
        from pathlib import Path

        payload = get_json_payload()
        file_path = payload.get("path")

        if not file_path:
            return api_error("path is required", code="missing_path", status_code=400)

        path = Path(file_path)
        if not path.exists():
            return api_error(f"文件不存在: {file_path}", code="file_not_found", status_code=404)

        try:
            if sys.platform == "win32":
                # Windows: 使用 explorer 并选中文件
                # 注意：explorer.exe 是独立进程，退出码不可靠（经常返回1即使成功）
                if path.is_file():
                    subprocess.run(f'explorer /select,"{path}"', shell=True)
                else:
                    subprocess.run(["explorer", str(path)], shell=True)
            elif sys.platform == "darwin":
                # macOS: 使用 open -R 在 Finder 中显示并选中
                subprocess.run(["open", "-R", str(path)], check=True)
            else:
                # Linux: 打开目录
                parent_dir = path.parent if path.is_file() else path
                subprocess.run(["xdg-open", str(parent_dir)], check=True)

            return api_success({"message": f"已定位文件: {file_path}"})
        except Exception as e:
            return api_error(f"定位文件失败: {str(e)}", code="file_locate_error", status_code=500)

    @app.post("/api/fs/file/delete")
    @handle_route_errors(
        default_error_code="file_delete_error",
        exception_map={
            FileNotFoundError: ("file_not_found", 404),
            ValueError: ("invalid_path", 400),
            PermissionError: ("permission_denied", 403),
        },
    )
    def delete_file():
        """删除文件

        Request Body:
            path: 文件路径（必填）
            force: 是否放入回收站（默认 true），如果 send2trash 不可用则永久删除

        Returns:
            success: 是否成功
            message: 结果消息
        """
        import shutil
        import sys
        from pathlib import Path

        payload = get_json_payload()
        file_path = payload.get("path")
        use_trash = payload.get("force", True)

        if not file_path:
            return api_error("path is required", code="missing_path", status_code=400)

        path = Path(file_path)
        if not path.exists():
            return api_error(f"文件不存在: {file_path}", code="file_not_found", status_code=404)

        try:
            if use_trash:
                # 尝试放入回收站
                try:
                    import send2trash
                    send2trash.send2trash(str(path))
                    return api_success({"message": f"已将文件移至回收站: {file_path}"})
                except ImportError:
                    # send2trash 不可用，降级为永久删除
                    pass

            # 永久删除
            if path.is_file():
                path.unlink()
            else:
                shutil.rmtree(str(path))
            return api_success({"message": f"已删除文件: {file_path}"})
        except PermissionError as e:
            return api_error(f"没有权限删除文件: {str(e)}", code="permission_denied", status_code=403)
        except Exception as e:
            return api_error(f"删除文件失败: {str(e)}", code="file_delete_error", status_code=500)

    @app.get("/api/fs/file/preview")
    @handle_route_errors(
        default_error_code="file_preview_error",
        exception_map={
            FileNotFoundError: ("file_not_found", 404),
            ValueError: ("invalid_path", 400),
        },
    )
    def get_file_preview():
        """获取文件内容预览（仅支持文本文件）

        Query Parameters:
            path: 文件路径（必填）
            max_lines: 最大行数（默认 50）
            max_chars: 最大字符数（默认 3000）

        Returns:
            content: 文件内容（部分）
            total_lines: 文件总行数
            total_chars: 文件总字符数
            preview_type: 预览类型 ("full" | "partial" | "unsupported")
            file_type: 文件类型 ("markdown" | "text" | "json" | "code" | "binary")
        """
        from pathlib import Path

        file_path = request.args.get("path")
        if not file_path:
            return api_error("path is required", code="missing_path", status_code=400)

        max_lines = request.args.get("max_lines", default=50, type=int)
        max_chars = request.args.get("max_chars", default=3000, type=int)

        path = Path(file_path)
        if not path.exists():
            return api_error(f"文件不存在: {file_path}", code="file_not_found", status_code=404)

        if not path.is_file():
            return api_error(f"不是文件: {file_path}", code="not_a_file", status_code=400)

        # 获取文件扩展名
        ext = path.suffix.lower()

        # 支持预览的文件类型
        markdown_exts = {'.md', '.markdown'}
        text_exts = {'.txt', '.log', '.cfg', '.conf', '.ini'}
        json_exts = {'.json'}
        code_exts = {'.py', '.js', '.ts', '.jsx', '.tsx', '.html', '.css', '.scss', '.less',
                     '.yaml', '.yml', '.xml', '.sql', '.sh', '.bat', '.ps1', '.go', '.java',
                     '.c', '.cpp', '.h', '.rs', '.rb', '.php', '.swift', '.kt', '.vue'}

        supported_exts = markdown_exts | text_exts | json_exts | code_exts

        if ext not in supported_exts:
            return api_success({
                "content": "",
                "preview_type": "unsupported",
                "file_type": "binary",
                "message": "该文件类型不支持内容预览"
            })

        # 确定文件类型
        if ext in markdown_exts:
            file_type = "markdown"
        elif ext in text_exts:
            file_type = "text"
        elif ext in json_exts:
            file_type = "json"
        else:
            file_type = "code"

        try:
            # 尝试多种编码读取文件
            encodings = ['utf-8', 'utf-8-sig', 'gbk', 'gb2312', 'latin-1']
            content = None
            used_encoding = None

            for encoding in encodings:
                try:
                    with open(path, 'r', encoding=encoding) as f:
                        content = f.read()
                    used_encoding = encoding
                    break
                except UnicodeDecodeError:
                    continue

            if content is None:
                return api_success({
                    "content": "",
                    "preview_type": "unsupported",
                    "file_type": "binary",
                    "message": "无法解码文件内容"
                })

            total_chars = len(content)
            lines = content.split('\n')
            total_lines = len(lines)

            # 截取部分内容
            preview_lines = lines[:max_lines]
            preview_content = '\n'.join(preview_lines)

            # 如果字符数超过限制，进一步截断
            if len(preview_content) > max_chars:
                preview_content = preview_content[:max_chars]
                # 尝试在完整行截断
                last_newline = preview_content.rfind('\n')
                if last_newline > max_chars // 2:
                    preview_content = preview_content[:last_newline]

            preview_type = "full" if total_lines <= max_lines and total_chars <= max_chars else "partial"

            return api_success({
                "content": preview_content,
                "total_lines": total_lines,
                "total_chars": total_chars,
                "preview_lines": len(preview_lines) if preview_type == "full" else max_lines,
                "preview_type": preview_type,
                "file_type": file_type,
                "encoding": used_encoding
            })

        except Exception as e:
            return api_error(f"读取文件失败: {str(e)}", code="file_read_error", status_code=500)

    @app.get("/api/fs/file/image")
    @handle_route_errors(
        default_error_code="image_read_error",
        exception_map={
            FileNotFoundError: ("file_not_found", 404),
            ValueError: ("invalid_path", 400),
        },
    )
    def get_image_file():
        """读取图片文件并返回 base64 数据用于预览

        Query Parameters:
            path: 图片文件路径（必填）

        Returns:
            data_url: base64 编码的 Data URL (data:image/xxx;base64,...)
            mime_type: MIME 类型
            size: 文件大小（字节）
        """
        import base64
        from pathlib import Path
        import mimetypes

        file_path = request.args.get("path")
        if not file_path:
            return api_error("path is required", code="missing_path", status_code=400)

        path = Path(file_path)
        if not path.exists():
            return api_error(f"文件不存在: {file_path}", code="file_not_found", status_code=404)

        if not path.is_file():
            return api_error(f"不是文件: {file_path}", code="not_a_file", status_code=400)

        # 支持的图片格式
        supported_exts = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp', '.svg', '.ico'}
        ext = path.suffix.lower()

        if ext not in supported_exts:
            return api_error(f"不支持的图片格式: {ext}", code="unsupported_format", status_code=400)

        # 限制文件大小（最大 10MB）
        max_size = 10 * 1024 * 1024
        file_size = path.stat().st_size
        if file_size > max_size:
            return api_error(f"图片文件过大，最大支持 10MB", code="file_too_large", status_code=400)

        try:
            # 读取文件并编码为 base64
            with open(path, 'rb') as f:
                image_data = f.read()

            # 获取 MIME 类型
            mime_type, _ = mimetypes.guess_type(str(path))
            if not mime_type:
                mime_type = 'application/octet-stream'

            # 生成 Data URL
            base64_data = base64.b64encode(image_data).decode('utf-8')
            data_url = f"data:{mime_type};base64,{base64_data}"

            return api_success({
                "data_url": data_url,
                "mime_type": mime_type,
                "size": file_size,
                "path": str(path)
            })

        except Exception as e:
            return api_error(f"读取图片失败: {str(e)}", code="image_read_error", status_code=500)
