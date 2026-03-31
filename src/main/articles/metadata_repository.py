"""
元数据仓库 - 非 Markdown 文件的数据库存储

运行时数据库位置：{仓库根路径}/.Hack3rxReleaseTools/runtime.db
数据库跟着仓库走，每个资源仓库有独立的运行时数据库。
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from loguru import logger

from src.main.parser.metadata import (
    MetadataBlock,
    TagRecord,
    PublishedPlatformRecord,
)


@dataclass
class FileMetadataRecord:
    """非 Markdown 文件的元数据记录"""

    file_path: str  # 文件绝对路径
    file_md5: str  # 文件内容 MD5（用于检测文件变化）
    article_id: str | None = None
    tags: list[TagRecord] | None = None
    resource_type: str = "local"
    paid_price: float | None = None
    published_platforms: list[PublishedPlatformRecord] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "file_path": self.file_path,
            "file_md5": self.file_md5,
            "article_id": self.article_id,
            "tags": [t.to_dict() for t in (self.tags or [])],
            "resource_type": self.resource_type,
            "paid_price": self.paid_price,
            "published_platforms": [p.to_dict() for p in (self.published_platforms or [])],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "FileMetadataRecord":
        tags_data = data.get("tags", [])
        tags = [TagRecord.from_dict(t) for t in tags_data] if tags_data else None

        platforms_data = data.get("published_platforms", [])
        platforms = (
            [PublishedPlatformRecord.from_dict(p) for p in platforms_data]
            if platforms_data
            else None
        )

        return cls(
            file_path=str(data.get("file_path", "")),
            file_md5=str(data.get("file_md5", "")),
            article_id=data.get("article_id"),
            tags=tags,
            resource_type=str(data.get("resource_type", "local")),
            paid_price=data.get("paid_price"),
            published_platforms=platforms,
        )

    def to_metadata_block(self, marker_name: str = "Hack3rxReleaseTools") -> MetadataBlock:
        """转换为 MetadataBlock 格式"""
        return MetadataBlock(
            marker_name=marker_name,
            article_id=self.article_id,
            content_md5=self.file_md5,
            tags=self.tags or [],
            resource_type=self.resource_type,
            paid_price=self.paid_price,
            published_platforms=self.published_platforms or [],
        )


class MetadataRepository:
    """元数据仓库 - 管理非 Markdown 文件的元数据存储"""

    # 数据库版本，用于迁移
    DB_VERSION = 1

    def __init__(self, repository_path: str | Path) -> None:
        """
        初始化元数据仓库

        Args:
            repository_path: 资源仓库根路径
        """
        self.repository_path = Path(repository_path)
        self.db_dir = self.repository_path / ".Hack3rxReleaseTools"
        self.db_path = self.db_dir / "runtime.db"
        self._conn: sqlite3.Connection | None = None

    @property
    def conn(self) -> sqlite3.Connection:
        """获取数据库连接（延迟初始化）"""
        if self._conn is None:
            self._ensure_db()
            self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
            self._conn.row_factory = sqlite3.Row
        return self._conn

    def _ensure_db(self) -> None:
        """确保数据库目录和文件存在"""
        self.db_dir.mkdir(parents=True, exist_ok=True)

        if not self.db_path.exists():
            # 创建新数据库
            conn = sqlite3.connect(str(self.db_path))
            self._create_tables(conn)
            conn.close()
            logger.info(f"创建运行时数据库: {self.db_path}")

    def _create_tables(self, conn: sqlite3.Connection) -> None:
        """创建数据库表"""
        cursor = conn.cursor()

        # 文件元数据表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS file_metadata (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_path TEXT NOT NULL UNIQUE,
                file_md5 TEXT NOT NULL,
                article_id TEXT,
                tags_json TEXT,
                resource_type TEXT DEFAULT 'local',
                paid_price REAL,
                published_platforms_json TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 创建索引
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_file_path ON file_metadata(file_path)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_file_md5 ON file_metadata(file_md5)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_article_id ON file_metadata(article_id)
        """)

        # 版本表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS db_version (
                version INTEGER PRIMARY KEY
            )
        """)
        cursor.execute("""
            INSERT OR IGNORE INTO db_version (version) VALUES (?)
        """, (self.DB_VERSION,))

        conn.commit()

    def close(self) -> None:
        """关闭数据库连接"""
        if self._conn:
            self._conn.close()
            self._conn = None

    def calculate_file_md5(self, file_path: Path | str) -> str:
        """计算文件的 MD5 哈希值"""
        path = Path(file_path)
        if not path.exists():
            return ""

        hash_md5 = hashlib.md5()
        try:
            with open(path, "rb") as f:
                for chunk in iter(lambda: f.read(8192), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception as exc:
            logger.error(f"计算文件 MD5 失败: {file_path}, 错误: {exc}")
            return ""

    def get_metadata_by_path(self, file_path: str | Path) -> FileMetadataRecord | None:
        """根据文件路径获取元数据"""
        path_str = str(Path(file_path).resolve())
        cursor = self.conn.cursor()

        cursor.execute("""
            SELECT file_path, file_md5, article_id, tags_json,
                   resource_type, paid_price, published_platforms_json
            FROM file_metadata
            WHERE file_path = ?
        """, (path_str,))

        row = cursor.fetchone()
        if row is None:
            return None

        return self._row_to_record(row)

    def get_metadata_by_md5(self, file_md5: str) -> FileMetadataRecord | None:
        """根据文件 MD5 获取元数据（用于文件移动后查找）"""
        cursor = self.conn.cursor()

        cursor.execute("""
            SELECT file_path, file_md5, article_id, tags_json,
                   resource_type, paid_price, published_platforms_json
            FROM file_metadata
            WHERE file_md5 = ?
            LIMIT 1
        """, (file_md5,))

        row = cursor.fetchone()
        if row is None:
            return None

        return self._row_to_record(row)

    def get_metadata_by_article_id(self, article_id: str) -> FileMetadataRecord | None:
        """根据 article_id 获取元数据"""
        cursor = self.conn.cursor()

        cursor.execute("""
            SELECT file_path, file_md5, article_id, tags_json,
                   resource_type, paid_price, published_platforms_json
            FROM file_metadata
            WHERE article_id = ?
            LIMIT 1
        """, (article_id,))

        row = cursor.fetchone()
        if row is None:
            return None

        return self._row_to_record(row)

    def upsert_metadata(self, record: FileMetadataRecord) -> bool:
        """插入或更新元数据"""
        cursor = self.conn.cursor()

        tags_json = json.dumps(
            [t.to_dict() for t in (record.tags or [])],
            ensure_ascii=False
        )
        platforms_json = json.dumps(
            [p.to_dict() for p in (record.published_platforms or [])],
            ensure_ascii=False
        )

        try:
            cursor.execute("""
                INSERT INTO file_metadata
                    (file_path, file_md5, article_id, tags_json,
                     resource_type, paid_price, published_platforms_json, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(file_path) DO UPDATE SET
                    file_md5 = excluded.file_md5,
                    article_id = excluded.article_id,
                    tags_json = excluded.tags_json,
                    resource_type = excluded.resource_type,
                    paid_price = excluded.paid_price,
                    published_platforms_json = excluded.published_platforms_json,
                    updated_at = CURRENT_TIMESTAMP
            """, (
                record.file_path,
                record.file_md5,
                record.article_id,
                tags_json,
                record.resource_type,
                record.paid_price,
                platforms_json,
            ))

            self.conn.commit()
            return True
        except Exception as exc:
            logger.error(f"保存元数据失败: {record.file_path}, 错误: {exc}")
            return False

    def delete_metadata(self, file_path: str | Path) -> bool:
        """删除元数据记录"""
        path_str = str(Path(file_path).resolve())
        cursor = self.conn.cursor()

        try:
            cursor.execute("""
                DELETE FROM file_metadata WHERE file_path = ?
            """, (path_str,))
            self.conn.commit()
            return cursor.rowcount > 0
        except Exception as exc:
            logger.error(f"删除元数据失败: {file_path}, 错误: {exc}")
            return False

    def update_file_path(self, old_path: str, new_path: str) -> bool:
        """更新文件路径（文件移动时使用）"""
        cursor = self.conn.cursor()

        try:
            cursor.execute("""
                UPDATE file_metadata
                SET file_path = ?, updated_at = CURRENT_TIMESTAMP
                WHERE file_path = ?
            """, (new_path, old_path))
            self.conn.commit()
            return cursor.rowcount > 0
        except Exception as exc:
            logger.error(f"更新文件路径失败: {old_path} -> {new_path}, 错误: {exc}")
            return False

    def get_files_by_tag(self, tag_name: str) -> list[str]:
        """根据标签名称获取文件路径列表

        Args:
            tag_name: 标签名称

        Returns:
            包含该标签的文件路径列表
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT file_path, tags_json FROM file_metadata
            WHERE tags_json IS NOT NULL
        """)

        result = []
        for row in cursor.fetchall():
            try:
                tags_data = json.loads(row["tags_json"])
                for tag in tags_data:
                    name = tag.get("name") if isinstance(tag, dict) else str(tag)
                    if name == tag_name:
                        result.append(row["file_path"])
                        break
            except (json.JSONDecodeError, TypeError):
                pass

        return result

    def get_files_by_resource_type(self, resource_type: str) -> list[str]:
        """根据资源类型获取文件路径列表

        Args:
            resource_type: 资源类型 (private/local/public/paid)

        Returns:
            指定资源类型的文件路径列表
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT file_path FROM file_metadata
            WHERE resource_type = ?
        """, (resource_type,))

        return [row["file_path"] for row in cursor.fetchall()]

    def get_all_tags(self) -> list[dict]:
        """获取所有标签及其使用次数

        Returns:
            标签列表，格式: [{"name": "Python", "tone": "purple", "count": 5}, ...]
        """
        from collections import Counter

        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT tags_json FROM file_metadata
            WHERE tags_json IS NOT NULL
        """)

        tag_counter: Counter = Counter()
        tag_tones: dict[str, str] = {}

        for row in cursor.fetchall():
            try:
                tags_data = json.loads(row["tags_json"])
                for tag in tags_data:
                    name = tag.get("name") if isinstance(tag, dict) else str(tag)
                    tone = tag.get("tone", "purple") if isinstance(tag, dict) else "purple"
                    if name:
                        tag_counter[name] += 1
                        if tone:
                            tag_tones[name] = tone
            except (json.JSONDecodeError, TypeError):
                pass

        result = []
        for name, count in tag_counter.most_common():
            result.append({
                "name": name,
                "tone": tag_tones.get(name, "purple"),
                "count": count,
            })

        return result

    def get_resource_type_stats(self) -> dict[str, int]:
        """获取各资源类型的文件数量统计

        Returns:
            资源类型统计，格式: {"private": 3, "local": 50, "public": 10, "paid": 5}
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT resource_type, COUNT(*) as count
            FROM file_metadata
            GROUP BY resource_type
        """)

        return {row["resource_type"]: row["count"] for row in cursor.fetchall()}

    def _row_to_record(self, row: sqlite3.Row) -> FileMetadataRecord:
        """将数据库行转换为 FileMetadataRecord"""
        tags = None
        if row["tags_json"]:
            try:
                tags_data = json.loads(row["tags_json"])
                tags = [TagRecord.from_dict(t) for t in tags_data]
            except json.JSONDecodeError:
                pass

        platforms = None
        if row["published_platforms_json"]:
            try:
                platforms_data = json.loads(row["published_platforms_json"])
                platforms = [PublishedPlatformRecord.from_dict(p) for p in platforms_data]
            except json.JSONDecodeError:
                pass

        return FileMetadataRecord(
            file_path=row["file_path"],
            file_md5=row["file_md5"],
            article_id=row["article_id"],
            tags=tags,
            resource_type=row["resource_type"] or "local",
            paid_price=row["paid_price"],
            published_platforms=platforms,
        )


# ============================================================
# 仓库管理器 - 支持多个仓库的元数据仓库
# ============================================================

_metadata_repositories: dict[str, MetadataRepository] = {}


def get_metadata_repository(repository_path: str | Path) -> MetadataRepository:
    """
    获取指定仓库的元数据仓库实例

    Args:
        repository_path: 资源仓库根路径

    Returns:
        MetadataRepository 实例
    """
    path_key = str(Path(repository_path).resolve())

    if path_key not in _metadata_repositories:
        _metadata_repositories[path_key] = MetadataRepository(path_key)

    return _metadata_repositories[path_key]


def close_all_repositories() -> None:
    """关闭所有元数据仓库连接"""
    global _metadata_repositories

    for repo in _metadata_repositories.values():
        repo.close()

    _metadata_repositories = {}
