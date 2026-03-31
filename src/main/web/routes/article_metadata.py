"""
文章元数据 API 路由
提供文章标签、资源类型等元数据的读写接口

存储策略：
- Markdown 文件：内嵌标识块 (%%marker_name\n{json}\n%%)
- 非 Markdown 文件：运行时数据库 ({仓库根路径}/.Hack3rxReleaseTools/runtime.db)
"""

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
