"""
文章元数据 API 路由
提供文章标签、资源类型等元数据的读写接口

存储策略：
- Markdown 文件：内嵌标识块 (%%marker_name\n{json}\n%%)
- 非 Markdown 文件：运行时数据库 ({仓库根路径}/.Hack3rxReleaseTools/runtime.db)
"""

from datetime import datetime

from flask import Flask, request

from src.main.web.routes.utils import (
    api_error,
    api_success,
    get_json_payload,
    handle_route_errors,
)

from src.main.articles.article_metadata_service import (
    get_article_metadata_service,
    ArticleMetadataService,
)
from src.main.parser.metadata import TagRecord, VALID_RESOURCE_TYPES


def _get_repository_path() -> str:
    """从配置或请求中获取仓库路径"""
    from src.main.config.loader import load_config_payload

    # 先尝试从请求参数获取
    repo_path = request.args.get("repository_path")
    if not repo_path and request.is_json:
        try:
            repo_path = request.json.get("repository_path")
        except Exception:
            pass

    if repo_path:
        return repo_path

    # 从 resource_repository.json 获取（优先）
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

    # 从 settings.json 获取（兼容）
    settings = load_config_payload("settings.json")
    storage = settings.get("storage", {})
    return str(
        storage.get("repository_directory", "")
        or storage.get("default_open_directory", "")
    )


def register_article_metadata_routes(app: Flask) -> None:
    """注册文章元数据路由

    Endpoints:
        GET /api/articles/metadata - 获取文件元数据
        POST /api/articles/metadata/tags - 更新文件标签
        POST /api/articles/metadata/resource-type - 更新资源类型
        POST /api/articles/metadata/tags/add - 添加标签
        POST /api/articles/metadata/tags/remove - 移除标签
    """

    @app.get("/api/articles/metadata")
    @handle_route_errors(default_error_code="metadata_read_error")
    def get_article_metadata():
        """获取文件元数据

        Query Parameters:
            path: 文件路径（必填）

        Returns:
            元数据信息，如果不存在则返回空对象
        """
        file_path = request.args.get("path")
        if not file_path:
            return api_error("path is required", code="missing_path", status_code=400)

        repo_path = _get_repository_path()
        service = get_article_metadata_service(repository_path=repo_path)
        block = service.read_file_metadata(file_path)

        if block is None:
            return api_success({
                "exists": False,
                "marker_enabled": service.is_enabled,
                "marker_name": service.marker_name,
            })

        return api_success({
            "exists": True,
            "marker_enabled": service.is_enabled,
            "marker_name": service.marker_name,
            "article_id": block.article_id,
            "content_md5": block.content_md5,
            "tags": [t.to_dict() for t in block.tags],
            "resource_type": block.resource_type,
            "paid_price": block.paid_price,
            "published_platforms": [p.to_dict() for p in block.published_platforms],
        })

    @app.post("/api/articles/metadata/tags")
    @handle_route_errors(default_error_code="tags_update_error")
    def update_article_tags():
        """更新文件标签（全量替换）

        Request Body:
            path: 文件路径（必填）
            tags: 标签列表（必填），格式: [{"name": "React", "tone": "purple"}, ...]

        Returns:
            更新结果
        """
        payload = get_json_payload()

        file_path = payload.get("path")
        if not file_path:
            return api_error("path is required", code="missing_path", status_code=400)

        tags_data = payload.get("tags", [])
        if not isinstance(tags_data, list):
            return api_error("tags must be a list", code="invalid_tags", status_code=400)

        # 转换标签格式
        tags = [TagRecord.from_dict(t) for t in tags_data if isinstance(t, (dict, str))]

        repo_path = _get_repository_path()
        service = get_article_metadata_service(repository_path=repo_path)
        success = service.update_tags(file_path, tags)

        if success:
            return api_success({
                "message": "标签已更新",
                "tags_count": len(tags),
            })
        else:
            return api_error("更新标签失败", code="update_failed", status_code=500)

    @app.post("/api/articles/metadata/resource-type")
    @handle_route_errors(default_error_code="resource_type_update_error")
    def update_article_resource_type():
        """更新文件资源类型

        Request Body:
            path: 文件路径（必填）
            resource_type: 资源类型（必填）：private/local/public/paid
            paid_price: 付费金额（仅当 resource_type == paid 时有效）

        Returns:
            更新结果
        """
        payload = get_json_payload()

        file_path = payload.get("path")
        if not file_path:
            return api_error("path is required", code="missing_path", status_code=400)

        resource_type = payload.get("resource_type")
        if not resource_type:
            return api_error("resource_type is required", code="missing_resource_type", status_code=400)

        if resource_type not in VALID_RESOURCE_TYPES:
            return api_error(
                f"无效的资源类型，可选值: {', '.join(VALID_RESOURCE_TYPES)}",
                code="invalid_resource_type",
                status_code=400,
            )

        # 付费金额
        paid_price = None
        if resource_type == "paid":
            paid_price = payload.get("paid_price")
            if paid_price is None:
                return api_error("付费资源必须提供 paid_price", code="missing_paid_price", status_code=400)
            try:
                paid_price = float(paid_price)
                if paid_price <= 0:
                    return api_error("付费金额必须大于 0", code="invalid_paid_price", status_code=400)
            except (ValueError, TypeError):
                return api_error("付费金额格式无效", code="invalid_paid_price", status_code=400)

        repo_path = _get_repository_path()
        service = get_article_metadata_service(repository_path=repo_path)
        success = service.update_resource_type(file_path, resource_type, paid_price)

        if success:
            resource_labels = {
                "private": "私密资源",
                "local": "本地资源",
                "public": "公开资源",
                "paid": f"付费资源 ¥{paid_price}",
            }
            return api_success({
                "message": f"资源类型已更新为: {resource_labels.get(resource_type, resource_type)}",
                "resource_type": resource_type,
                "paid_price": paid_price,
            })
        else:
            return api_error("更新资源类型失败", code="update_failed", status_code=500)

    @app.post("/api/articles/metadata/tags/add")
    @handle_route_errors(default_error_code="tag_add_error")
    def add_article_tag():
        """添加单个标签

        Request Body:
            path: 文件路径（必填）
            name: 标签名称（必填）
            tone: 标签颜色（可选，默认 purple）

        Returns:
            添加结果
        """
        from loguru import logger

        payload = get_json_payload()

        file_path = payload.get("path")
        if not file_path:
            return api_error("path is required", code="missing_path", status_code=400)

        tag_name = payload.get("name")
        if not tag_name:
            return api_error("name is required", code="missing_name", status_code=400)

        tag_tone = payload.get("tone", "purple")
        tag = TagRecord(name=str(tag_name), tone=str(tag_tone))

        repo_path = _get_repository_path()
        logger.info(f"添加标签 - 文件: {file_path}, 标签: {tag_name}, 仓库路径: {repo_path}")

        service = get_article_metadata_service(repository_path=repo_path)
        logger.info(f"服务仓库路径: {service.repository_path}")

        try:
            success = service.add_tag(file_path, tag)
            logger.info(f"添加标签结果: {success}")
        except Exception as e:
            logger.error(f"添加标签异常: {e}")
            return api_error(f"添加标签异常: {e}", code="add_failed", status_code=500)

        if success:
            return api_success({
                "message": f"标签已添加: {tag_name}",
                "tag": tag.to_dict(),
            })
        else:
            return api_error("添加标签失败", code="add_failed", status_code=500)

    @app.post("/api/articles/metadata/tags/remove")
    @handle_route_errors(default_error_code="tag_remove_error")
    def remove_article_tag():
        """移除标签

        Request Body:
            path: 文件路径（必填）
            name: 标签名称（必填）

        Returns:
            移除结果
        """
        payload = get_json_payload()

        file_path = payload.get("path")
        if not file_path:
            return api_error("path is required", code="missing_path", status_code=400)

        tag_name = payload.get("name")
        if not tag_name:
            return api_error("name is required", code="missing_name", status_code=400)

        repo_path = _get_repository_path()
        service = get_article_metadata_service(repository_path=repo_path)
        success = service.remove_tag(file_path, str(tag_name))

        if success:
            return api_success({
                "message": f"标签已移除: {tag_name}",
            })
        else:
            return api_error("移除标签失败", code="remove_failed", status_code=500)

    @app.get("/api/articles/tags/stats")
    @handle_route_errors(default_error_code="tags_stats_error")
    def get_tags_statistics():
        """获取仓库中所有标签的使用统计

        Query Parameters:
            include_system: 是否包含系统标签（默认 true）

        Returns:
            tags: 标签列表，按使用次数降序排列
                [{name, tone, count, is_system}, ...]
        """
        import json
        from collections import Counter
        from pathlib import Path

        repo_path = _get_repository_path()
        if not repo_path:
            return api_error("未配置仓库路径", code="missing_repository", status_code=400)

        include_system = request.args.get("include_system", "true").lower() == "true"

        # 统计标签使用次数
        tag_counter: Counter = Counter()
        tag_tones: dict[str, str] = {}  # 记录每个标签的颜色
        # 记录每个文件已统计的标签，避免重复计数
        file_tags_map: dict[str, set] = {}  # file_path -> set of tag names

        # 1. 从 Markdown 文件中提取标签
        repo = Path(repo_path)
        service = get_article_metadata_service(repository_path=repo_path)

        if repo.exists():
            for md_file in repo.rglob("*.md"):
                # 跳过隐藏目录
                if any(part.startswith(".") for part in md_file.parts):
                    continue

                block = service.read_file_metadata(md_file)
                if block and block.tags:
                    file_path_str = str(md_file.resolve())
                    file_tags_map[file_path_str] = set()
                    for tag in block.tags:
                        if tag.name not in file_tags_map[file_path_str]:
                            file_tags_map[file_path_str].add(tag.name)
                            tag_counter[tag.name] += 1
                            if tag.tone:
                                tag_tones[tag.name] = tag.tone

        # 2. 从运行时数据库中提取标签（非 Markdown 文件）
        from src.main.articles.metadata_repository import get_metadata_repository

        db_repo = get_metadata_repository(repo_path)

        # 获取所有记录，并检查文件是否存在
        cursor = db_repo.conn.cursor()
        cursor.execute("SELECT file_path, tags_json FROM file_metadata WHERE tags_json IS NOT NULL")

        for row in cursor.fetchall():
            # 检查文件是否存在
            file_path_str = row["file_path"]
            if not file_path_str:
                continue
            file_path = Path(file_path_str)
            if not file_path.exists():
                continue

            # 如果该文件已在 Markdown 统计中处理过，跳过
            if file_path_str in file_tags_map:
                continue

            try:
                tags_data = json.loads(row["tags_json"])
                file_tags_map[file_path_str] = set()
                for tag in tags_data:
                    name = tag.get("name") if isinstance(tag, dict) else str(tag)
                    tone = tag.get("tone", "purple") if isinstance(tag, dict) else "purple"
                    if name and name not in file_tags_map[file_path_str]:
                        file_tags_map[file_path_str].add(name)
                        tag_counter[name] += 1
                        if tone:
                            tag_tones[name] = tone
            except (json.JSONDecodeError, TypeError):
                pass

        # 3. 构建结果列表
        result = []

        # 系统标签（常驻）
        system_tags = [
            {"name": "付费资源", "tone": "orange", "is_system": True},
            {"name": "私密资源", "tone": "red", "is_system": True},
        ]

        if include_system:
            for sys_tag in system_tags:
                # 计算系统标签对应的实际使用数量（通过 resource_type 统计）
                resource_type = ""
                if sys_tag["name"] == "付费资源":
                    resource_type = "paid"
                elif sys_tag["name"] == "私密资源":
                    resource_type = "private"

                # 使用 set 去重
                counted_files = set()

                if resource_type:
                    # 从数据库统计（检查文件是否存在）
                    cursor.execute("SELECT file_path FROM file_metadata WHERE resource_type = ?", (resource_type,))
                    for row in cursor.fetchall():
                        if row["file_path"] and Path(row["file_path"]).exists():
                            counted_files.add(row["file_path"])

                    # 从 Markdown 文件统计
                    if repo.exists():
                        for md_file in repo.rglob("*.md"):
                            if any(part.startswith(".") for part in md_file.parts):
                                continue
                            block = service.read_file_metadata(md_file)
                            if block and block.resource_type == resource_type:
                                counted_files.add(str(md_file.resolve()))

                result.append({
                    "id": f"system-{sys_tag['name']}",
                    "name": sys_tag["name"],
                    "tone": sys_tag["tone"],
                    "count": len(counted_files),
                    "is_system": True,
                })

        # 用户标签（按使用次数排序）
        for name, count in tag_counter.most_common():
            # 排除系统标签名称
            if name in ["付费资源", "私密资源"]:
                continue

            result.append({
                "id": f"tag-{name}",
                "name": name,
                "tone": tag_tones.get(name, "purple"),
                "count": count,
                "is_system": False,
            })

        return api_success({
            "tags": result,
            "total": len(result),
        })

    @app.get("/api/articles/tags/files")
    @handle_route_errors(default_error_code="tag_files_error")
    def get_files_by_tag():
        """根据标签获取文件列表

        Query Parameters:
            tag: 标签名称（必填）
            is_system: 是否为系统标签（默认 false）

        Returns:
            files: 包含该标签的文件路径列表
        """
        from pathlib import Path

        repo_path = _get_repository_path()
        if not repo_path:
            return api_error("未配置仓库路径", code="missing_repository", status_code=400)

        tag_name = request.args.get("tag")
        if not tag_name:
            return api_error("tag is required", code="missing_tag", status_code=400)

        is_system = request.args.get("is_system", "false").lower() == "true"

        file_paths = set()

        if is_system:
            # 系统标签：按 resource_type 过滤
            from src.main.articles.metadata_repository import get_metadata_repository

            db_repo = get_metadata_repository(repo_path)
            resource_type = ""

            if tag_name == "付费资源":
                resource_type = "paid"
            elif tag_name == "私密资源":
                resource_type = "private"

            if resource_type:
                # 从数据库获取
                file_paths.update(db_repo.get_files_by_resource_type(resource_type))

                # 从 Markdown 文件获取（遍历所有 md 文件）
                repo = Path(repo_path)
                service = get_article_metadata_service(repository_path=repo_path)

                if repo.exists():
                    for md_file in repo.rglob("*.md"):
                        if any(part.startswith(".") for part in md_file.parts):
                            continue

                        block = service.read_file_metadata(md_file)
                        if block and block.resource_type == resource_type:
                            file_paths.add(str(md_file.resolve()))
        else:
            # 用户标签：按 tags 字段过滤
            from src.main.articles.metadata_repository import get_metadata_repository

            db_repo = get_metadata_repository(repo_path)

            # 从数据库获取
            file_paths.update(db_repo.get_files_by_tag(tag_name))

            # 从 Markdown 文件获取
            repo = Path(repo_path)
            service = get_article_metadata_service(repository_path=repo_path)

            if repo.exists():
                for md_file in repo.rglob("*.md"):
                    if any(part.startswith(".") for part in md_file.parts):
                        continue

                    block = service.read_file_metadata(md_file)
                    if block and block.tags:
                        for tag in block.tags:
                            if tag.name == tag_name:
                                file_paths.add(str(md_file.resolve()))
                                break

        # 格式化文件大小
        def format_file_size(bytes_size: int) -> str:
            if bytes_size == 0:
                return "0 B"
            k = 1024
            sizes = ["B", "KB", "MB", "GB"]
            i = 0
            size = float(bytes_size)
            while size >= k and i < len(sizes) - 1:
                size /= k
                i += 1
            return f"{size:.1f} {sizes[i]}"

        # 构建文件信息列表（包含文件名、路径、大小、修改时间等）
        files_info = []
        for file_path in file_paths:
            path = Path(file_path)
            if path.exists():
                stat = path.stat()
                # 获取文件元数据
                block = service.read_file_metadata(file_path)

                file_info = {
                    "id": file_path,
                    "name": path.name,
                    "path": str(path.parent),
                    "full_path": file_path,
                    "size": format_file_size(stat.st_size),
                    "extension": path.suffix.lower(),
                    "modified_time": int(stat.st_mtime),
                    "updatedAt": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                }

                # 添加元数据信息
                if block:
                    file_info["resourceType"] = block.resource_type
                    file_info["paidPrice"] = block.paid_price
                    file_info["tags"] = [t.to_dict() for t in block.tags]
                    file_info["article_id"] = block.article_id

                    # 添加资源标签显示
                    resource_labels = {
                        "private": ("私密资源", "red"),
                        "local": ("本地资源", "cyan"),
                        "public": ("公开资源", "green"),
                        "paid": (f"付费资源 ¥{block.paid_price}" if block.paid_price else "付费资源", "orange"),
                    }
                    label, tone = resource_labels.get(block.resource_type, ("本地资源", "cyan"))
                    file_info["resourceLabel"] = label
                    file_info["resourceTone"] = tone
                else:
                    # 默认值
                    file_info["resourceType"] = "local"
                    file_info["paidPrice"] = None
                    file_info["tags"] = []
                    file_info["article_id"] = None
                    file_info["resourceLabel"] = "本地资源"
                    file_info["resourceTone"] = "cyan"

                # 添加状态标签默认值（未发布）
                file_info["status"] = "unpublished"
                file_info["statusLabel"] = "未发布"
                file_info["statusTone"] = "yellow"
                file_info["extendedStatus"] = None
                file_info["extendedStatusLabel"] = ""
                file_info["extendedStatusTone"] = ""

                files_info.append(file_info)

        return api_success({
            "tag": tag_name,
            "is_system": is_system,
            "files": files_info,
            "count": len(files_info),
        })
