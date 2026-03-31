"""
文章元数据服务
处理文章标签、资源类型等元数据的读写操作

存储策略：
1. Markdown 文件：内嵌标识块 (%%marker_name\n{json}\n%%)
2. 非 Markdown 文件：运行时数据库 ({仓库根路径}/.Hack3rxReleaseTools/runtime.db)

读取流程：
1. 判断文件类型
2. Markdown 文件：从后往前解析标识块
3. 非 Markdown 文件：查运行时数据库
4. 如果数据缺失 -> 用 article_id 查数据库补全

写入流程：
1. 判断文件类型
2. Markdown 文件：更新标识块
3. 非 Markdown 文件：更新运行时数据库
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from loguru import logger

from src.main.config.loader import load_config_payload
from src.main.parser.metadata import (
    DEFAULT_METADATA_MARKER,
    RESOURCE_TYPE_LOCAL,
    MetadataBlock,
    TagRecord,
)
from src.main.articles.metadata_repository import (
    FileMetadataRecord,
    MetadataRepository,
    get_metadata_repository,
)


# Markdown 文件扩展名
MARKDOWN_EXTENSIONS = {".md", ".markdown"}


def is_markdown_file(file_path: Path | str) -> bool:
    """判断是否为 Markdown 文件"""
    path = Path(file_path)
    return path.suffix.lower() in MARKDOWN_EXTENSIONS


@dataclass
class ArticleMetadataConfig:
    """从配置文件读取的元数据配置"""

    marker_enabled: bool = True
    marker_name: str = DEFAULT_METADATA_MARKER
    repository_path: str = ""  # 资源仓库根路径

    @classmethod
    def from_settings(cls, root_path: Path | None = None) -> "ArticleMetadataConfig":
        """从配置文件读取配置"""
        settings = load_config_payload("settings.json", root_path=root_path)
        general = settings.get("general", {})
        storage = settings.get("storage", {})

        marker_enabled = bool(general.get("article_marker_enabled", True))
        marker_name = str(general.get("article_marker_name", DEFAULT_METADATA_MARKER)).strip()
        if not marker_name:
            marker_name = DEFAULT_METADATA_MARKER
        if not marker_enabled:
            marker_name = ""  # 禁用时返回空字符串

        # 仓库路径优先从 resource_repository.json 读取
        repository_path = ""
        try:
            repo_config = load_config_payload("resource_repository.json", root_path=root_path)
            if repo_config:
                repository_path = str(
                    repo_config.get("repository", {}).get("repository_directory", "")
                    or repo_config.get("repository", {}).get("default_open_directory", "")
                )
        except Exception:
            pass

        # 兼容从 settings.json 读取
        if not repository_path:
            repository_path = str(
                storage.get("repository_directory", "")
                or storage.get("default_open_directory", "")
            )

        return cls(
            marker_enabled=marker_enabled,
            marker_name=marker_name,
            repository_path=repository_path,
        )


class ArticleMetadataService:
    """文章元数据服务

    负责读取和写入文件的元数据：
    - Markdown 文件：使用内嵌标识块
    - 非 Markdown 文件：使用运行时数据库
    """

    # 匹配 %%marker_name\n{json}\n%% 的正则表达式
    METADATA_PATTERN = re.compile(
        r"(?ms)^%%(?P<marker>[^\r\n%]+)[ \t]*\r?\n(?P<body>.*?)\r?\n%%[ \t]*"
    )

    def __init__(
        self,
        config: ArticleMetadataConfig | None = None,
        repository_path: str | Path | None = None,
    ) -> None:
        self.config = config or ArticleMetadataConfig.from_settings()
        self._marker_name = self.config.marker_name

        # 优先使用传入的仓库路径
        if repository_path:
            self._repository_path = str(repository_path)
        else:
            self._repository_path = self.config.repository_path

    @property
    def marker_name(self) -> str:
        """获取当前标识名"""
        return self._marker_name

    @property
    def is_enabled(self) -> bool:
        """检查是否启用标识块功能"""
        return self.config.marker_enabled and bool(self._marker_name)

    @property
    def repository_path(self) -> str:
        """获取当前仓库路径"""
        return self._repository_path

    def set_repository_path(self, path: str | Path) -> None:
        """设置仓库路径"""
        self._repository_path = str(path)

    def _get_repository(self) -> MetadataRepository | None:
        """获取元数据仓库实例"""
        if not self._repository_path:
            return None
        return get_metadata_repository(self._repository_path)

    # ============================================================
    # Markdown 文件处理（标识块）
    # ============================================================

    def parse_metadata_block(self, markdown: str) -> MetadataBlock | None:
        """从 Markdown 内容解析元数据块

        Args:
            markdown: Markdown 文件内容

        Returns:
            解析成功的 MetadataBlock，如果不存在或解析失败则返回 None
        """
        if not self.is_enabled:
            return None

        match = self._find_metadata_block(markdown)
        if match is None:
            return None

        raw_body = match.group("body").strip()
        try:
            import json

            payload = json.loads(raw_body)
        except json.JSONDecodeError as exc:
            logger.warning(f"元数据块 JSON 解析失败: {exc}")
            return None

        if not isinstance(payload, dict):
            logger.warning("元数据块 JSON 必须是对象")
            return None

        return MetadataBlock.from_payload(payload, marker_name=self._marker_name)

    def render_metadata_block(self, block: MetadataBlock) -> str:
        """渲染元数据块为字符串

        Args:
            block: 元数据块对象

        Returns:
            格式化的元数据块字符串
        """
        import json

        payload = block.to_payload()
        json_str = json.dumps(payload, indent=2, ensure_ascii=False)
        return f"%%{block.marker_name}\n{json_str}\n%%"

    def strip_metadata_block(self, markdown: str) -> str:
        """移除 Markdown 中的元数据块，返回纯正文

        Args:
            markdown: 原始 Markdown 内容

        Returns:
            移除元数据块后的内容
        """
        if not self.is_enabled:
            return markdown

        match = self._find_metadata_block(markdown)
        if match is None:
            return markdown

        # 移除元数据块及其后的空行
        before = markdown[: match.start()]
        after = markdown[match.end() :]

        # 清理末尾空行
        before = before.rstrip("\r\n")
        after = after.lstrip("\r\n")

        if before and after:
            return f"{before}\n\n{after}"
        return before + after

    def compute_content_md5(self, markdown: str) -> str:
        """计算去除元数据块后的内容 MD5

        Args:
            markdown: 原始 Markdown 内容

        Returns:
            MD5 哈希值
        """
        content = self.strip_metadata_block(markdown)
        return hashlib.md5(content.encode("utf-8")).hexdigest()

    def upsert_metadata_block(
        self,
        markdown: str,
        block: MetadataBlock,
    ) -> str:
        """更新或插入元数据块

        Args:
            markdown: 原始 Markdown 内容
            block: 新的元数据块

        Returns:
            更新后的 Markdown 内容
        """
        if not self.is_enabled:
            return markdown

        # 确保标识名一致
        block.marker_name = self._marker_name

        # 计算正文 MD5
        body_content = self.strip_metadata_block(markdown)
        block.content_md5 = hashlib.md5(body_content.encode("utf-8")).hexdigest()

        # 渲染新的元数据块
        rendered = self.render_metadata_block(block)

        # 检查是否已存在元数据块
        match = self._find_metadata_block(markdown)

        newline = "\r\n" if "\r\n" in markdown else "\n"

        if match is None:
            # 不存在，追加到末尾
            if not body_content.strip():
                return f"{rendered}{newline}"
            return f"{body_content.rstrip()}{newline}{newline}{rendered}{newline}"

        # 存在，替换
        before = markdown[: match.start()]
        after = markdown[match.end() :]

        # 清理
        before = before.rstrip("\r\n")
        after = after.lstrip("\r\n")

        if before and after:
            return f"{before}{newline}{newline}{rendered}{newline}{newline}{after}"
        elif before:
            return f"{before}{newline}{newline}{rendered}{newline}"
        elif after:
            return f"{rendered}{newline}{newline}{after}"
        else:
            return f"{rendered}{newline}"

    # ============================================================
    # 统一读写接口（自动判断文件类型）
    # ============================================================

    def read_file_metadata(self, file_path: Path | str) -> MetadataBlock | None:
        """读取文件的元数据（自动判断文件类型）

        Args:
            file_path: 文件路径

        Returns:
            元数据块，如果不存在则返回 None
        """
        path = Path(file_path)
        if not path.exists():
            return None

        if is_markdown_file(path):
            return self._read_markdown_metadata(path)
        else:
            return self._read_non_markdown_metadata(path)

    def _read_markdown_metadata(self, file_path: Path) -> MetadataBlock | None:
        """读取 Markdown 文件的元数据（标识块）"""
        try:
            markdown = file_path.read_text(encoding="utf-8")
            block = self.parse_metadata_block(markdown)

            if block is None:
                # 标识块不存在，尝试从数据库补全
                return self._try_recover_from_db(file_path)

            # 检查数据完整性，不完整则从数据库补全
            if self._needs_recovery(block):
                recovered = self._try_recover_from_db(file_path)
                if recovered:
                    return recovered

            return block
        except Exception as exc:
            logger.error(f"读取 Markdown 元数据失败: {file_path}, 错误: {exc}")
            return None

    def _read_non_markdown_metadata(self, file_path: Path) -> MetadataBlock | None:
        """读取非 Markdown 文件的元数据（运行时数据库）"""
        repo = self._get_repository()
        if repo is None:
            logger.warning(f"未配置仓库路径，无法读取非 Markdown 文件元数据: {file_path}")
            return None

        record = repo.get_metadata_by_path(file_path)
        if record is None:
            return None

        return record.to_metadata_block(self._marker_name)

    def _needs_recovery(self, block: MetadataBlock) -> bool:
        """检查元数据是否需要从数据库恢复"""
        # 如果 article_id 存在但 content_md5 缺失，可能需要恢复
        return block.article_id is not None and block.content_md5 is None

    def _try_recover_from_db(self, file_path: Path) -> MetadataBlock | None:
        """尝试从数据库恢复元数据"""
        repo = self._get_repository()
        if repo is None:
            return None

        # 先按路径查找
        record = repo.get_metadata_by_path(file_path)
        if record is None:
            return None

        return record.to_metadata_block(self._marker_name)

    def write_file_metadata(
        self,
        file_path: Path | str,
        block: MetadataBlock,
    ) -> bool:
        """写入元数据到文件（自动判断文件类型）

        Args:
            file_path: 文件路径
            block: 元数据块

        Returns:
            是否写入成功
        """
        path = Path(file_path)
        if not path.exists():
            logger.error(f"文件不存在: {file_path}")
            return False

        if is_markdown_file(path):
            return self._write_markdown_metadata(path, block)
        else:
            return self._write_non_markdown_metadata(path, block)

    def _write_markdown_metadata(
        self,
        file_path: Path,
        block: MetadataBlock,
    ) -> bool:
        """写入 Markdown 文件的元数据（标识块）"""
        try:
            markdown = file_path.read_text(encoding="utf-8")
            updated = self.upsert_metadata_block(markdown, block)
            file_path.write_text(updated, encoding="utf-8")

            # 同时写入数据库作为备份
            self._backup_to_db(file_path, block)

            return True
        except Exception as exc:
            logger.error(f"写入 Markdown 元数据失败: {file_path}, 错误: {exc}")
            return False

    def _write_non_markdown_metadata(
        self,
        file_path: Path,
        block: MetadataBlock,
    ) -> bool:
        """写入非 Markdown 文件的元数据（运行时数据库）"""
        repo = self._get_repository()
        if repo is None:
            logger.error(f"未配置仓库路径，无法写入非 Markdown 文件元数据: {file_path}")
            return False

        # 计算文件 MD5
        file_md5 = repo.calculate_file_md5(file_path)

        record = FileMetadataRecord(
            file_path=str(file_path.resolve()),
            file_md5=file_md5,
            article_id=block.article_id,
            tags=block.tags,
            resource_type=block.resource_type,
            paid_price=block.paid_price,
            published_platforms=block.published_platforms,
        )

        return repo.upsert_metadata(record)

    def _backup_to_db(self, file_path: Path, block: MetadataBlock) -> None:
        """将 Markdown 文件的元数据备份到数据库"""
        repo = self._get_repository()
        if repo is None:
            return

        try:
            # 计算文件 MD5（包含标识块的完整文件）
            file_md5 = repo.calculate_file_md5(file_path)

            record = FileMetadataRecord(
                file_path=str(file_path.resolve()),
                file_md5=file_md5,
                article_id=block.article_id,
                tags=block.tags,
                resource_type=block.resource_type,
                paid_price=block.paid_price,
                published_platforms=block.published_platforms,
            )

            repo.upsert_metadata(record)
        except Exception as exc:
            logger.warning(f"备份元数据到数据库失败: {file_path}, 错误: {exc}")

    # ============================================================
    # 高级操作接口
    # ============================================================

    def update_tags(
        self,
        file_path: Path | str,
        tags: list[TagRecord],
    ) -> bool:
        """更新文件的标签

        Args:
            file_path: 文件路径
            tags: 新的标签列表

        Returns:
            是否更新成功
        """
        path = Path(file_path)

        # 检查文件是否存在
        if not path.exists():
            logger.error(f"文件不存在: {file_path}")
            return False

        # 读取现有元数据
        block = self.read_file_metadata(path)

        if block is None:
            # 创建新的元数据块
            block = MetadataBlock(
                marker_name=self._marker_name,
                tags=tags,
                resource_type=RESOURCE_TYPE_LOCAL,
            )
        else:
            # 更新现有元数据
            block.tags = tags

        return self.write_file_metadata(path, block)

    def update_resource_type(
        self,
        file_path: Path | str,
        resource_type: str,
        paid_price: float | None = None,
    ) -> bool:
        """更新文件的资源类型

        Args:
            file_path: 文件路径
            resource_type: 资源类型 (private/local/public/paid)
            paid_price: 付费金额（仅当 resource_type == paid 时有效）

        Returns:
            是否更新成功
        """
        from src.main.parser.metadata import VALID_RESOURCE_TYPES

        if resource_type not in VALID_RESOURCE_TYPES:
            logger.error(f"无效的资源类型: {resource_type}")
            return False

        path = Path(file_path)

        # 检查文件是否存在
        if not path.exists():
            logger.error(f"文件不存在: {file_path}")
            return False

        # 读取现有元数据
        block = self.read_file_metadata(path)

        if block is None:
            # 创建新的元数据块
            block = MetadataBlock(
                marker_name=self._marker_name,
                resource_type=resource_type,
                paid_price=paid_price if resource_type == "paid" else None,
            )
        else:
            # 更新现有元数据
            block.resource_type = resource_type
            block.paid_price = paid_price if resource_type == "paid" else None

        return self.write_file_metadata(path, block)

    def add_tag(
        self,
        file_path: Path | str,
        tag: TagRecord,
    ) -> bool:
        """添加单个标签

        Args:
            file_path: 文件路径
            tag: 要添加的标签

        Returns:
            是否添加成功
        """
        path = Path(file_path)

        # 检查文件是否存在
        if not path.exists():
            logger.error(f"文件不存在: {file_path}")
            return False

        logger.info(f"读取文件元数据: {path}")
        block = self.read_file_metadata(path)
        logger.info(f"读取结果: {block}")

        if block is None:
            logger.info(f"元数据为空，创建新标签列表: {[tag]}")
            return self.update_tags(path, [tag])

        # 检查是否已存在
        existing_names = [t.name for t in block.tags]
        if tag.name in existing_names:
            logger.info(f"标签已存在: {tag.name}")
            return True

        # 添加新标签
        block.tags.append(tag)
        logger.info(f"写入文件元数据，标签数: {len(block.tags)}")
        result = self.write_file_metadata(path, block)
        logger.info(f"写入结果: {result}")
        return result

    def remove_tag(
        self,
        file_path: Path | str,
        tag_name: str,
    ) -> bool:
        """移除标签

        Args:
            file_path: 文件路径
            tag_name: 要移除的标签名

        Returns:
            是否移除成功
        """
        path = Path(file_path)

        # 检查文件是否存在
        if not path.exists():
            logger.error(f"文件不存在: {file_path}")
            return False

        block = self.read_file_metadata(path)

        if block is None:
            return False

        # 过滤掉指定标签
        original_count = len(block.tags)
        block.tags = [t for t in block.tags if t.name != tag_name]

        if len(block.tags) == original_count:
            logger.info(f"标签不存在: {tag_name}")
            return True

        return self.write_file_metadata(path, block)

    def _find_metadata_block(self, markdown: str) -> re.Match | None:
        """查找元数据块匹配

        Args:
            markdown: Markdown 内容

        Returns:
            正则匹配对象，如果未找到则返回 None
        """
        if not self._marker_name:
            return None

        for match in self.METADATA_PATTERN.finditer(markdown):
            marker = match.group("marker").strip()
            if marker == self._marker_name:
                return match

        return None


# 全局服务实例
_article_metadata_service: ArticleMetadataService | None = None


def get_article_metadata_service(
    repository_path: str | Path | None = None,
) -> ArticleMetadataService:
    """获取全局文章元数据服务实例

    Args:
        repository_path: 可选的仓库路径，用于覆盖配置中的路径
    """
    global _article_metadata_service

    if _article_metadata_service is None:
        _article_metadata_service = ArticleMetadataService(repository_path=repository_path)
    elif repository_path:
        # 更新仓库路径
        _article_metadata_service.set_repository_path(repository_path)

    return _article_metadata_service
