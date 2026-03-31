"""
文件系统工具模块
提供文件和目录操作功能
"""

from __future__ import annotations

import hashlib
import os
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Union

from loguru import logger

from src.main.fs.models import FileInfo


class FileSystemUtils:
    """文件系统工具类"""

    def __init__(self) -> None:
        self._file_cache: dict[str, FileInfo] = {}
        self._hash_cache: dict[str, str] = {}
        self._lock = threading.Lock()

        # 支持的文件扩展名
        self._supported_extensions = {
            ".md", ".txt", ".rst", ".pdf", ".doc", ".docx",
            ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg",
            ".mp3", ".mp4", ".avi", ".mov", ".wmv",
            ".zip", ".rar", ".7z", ".tar", ".gz",
            ".py", ".js", ".html", ".css", ".json", ".xml", ".yaml", ".yml",
        }

        logger.info("初始化文件系统工具")

    def get_file_info(self, file_path: Union[str, Path]) -> FileInfo | None:
        """
        获取文件或目录的详细信息

        Args:
            file_path: 文件路径

        Returns:
            FileInfo: 文件信息对象，如果文件不存在则返回None
        """
        try:
            file_path = Path(file_path).resolve()

            if not file_path.exists():
                return None

            # 检查缓存
            cache_key = str(file_path)
            with self._lock:
                if cache_key in self._file_cache:
                    cached_info = self._file_cache[cache_key]
                    try:
                        current_mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
                        if cached_info.modified_time >= current_mtime:
                            return cached_info
                    except (OSError, IOError):
                        pass

            # 获取文件统计信息
            stat = file_path.stat()
            is_dir = file_path.is_dir()

            file_info = FileInfo(
                name=file_path.name,
                path=str(file_path.parent),
                full_path=str(file_path),
                size=stat.st_size if not is_dir else 0,
                file_type="directory" if is_dir else "file",
                extension=file_path.suffix.lower() if not is_dir else "",
                created_time=datetime.fromtimestamp(stat.st_ctime),
                modified_time=datetime.fromtimestamp(stat.st_mtime),
                is_hidden=self._is_hidden_file(file_path),
                is_system=self._is_system_file(file_path),
            )

            # 计算子文件数量（仅对目录）
            if is_dir:
                try:
                    file_info.children_count = len([
                        f for f in file_path.iterdir()
                        if not self._is_hidden_file(f) and not self._is_system_file(f)
                    ])
                except (PermissionError, OSError):
                    file_info.children_count = 0

            # 计算文件哈希值（仅对小文件）
            if not is_dir and stat.st_size <= 10 * 1024 * 1024:  # 10MB
                file_info.md5_hash = self._calculate_file_hash(file_path)

            # 缓存文件信息
            with self._lock:
                self._file_cache[cache_key] = file_info

            return file_info

        except Exception as e:
            logger.error(f"获取文件信息失败: {file_path}, 错误: {e}")
            return None

    def list_directory(
        self,
        dir_path: str | Path,
        recursive: bool = False,
        include_hidden: bool = False,
        filter_pattern: str | None = None,
    ) -> list[FileInfo]:
        """
        列出目录内容

        Args:
            dir_path: 目录路径
            recursive: 是否递归列出子目录
            include_hidden: 是否包含隐藏文件
            filter_pattern: 文件过滤模式（如 *.md）

        Returns:
            List[FileInfo]: 文件信息列表
        """
        try:
            dir_path = Path(dir_path).resolve()

            if not dir_path.exists() or not dir_path.is_dir():
                return []

            file_list = []

            if recursive:
                file_list = self._list_directory_recursive(
                    dir_path, include_hidden, filter_pattern
                )
            else:
                for item in dir_path.iterdir():
                    if not include_hidden and self._is_hidden_file(item):
                        continue
                    if self._is_system_file(item):
                        continue

                    file_info = self.get_file_info(item)
                    if file_info:
                        file_list.append(file_info)

            return file_list

        except Exception as e:
            logger.error(f"列出目录失败: {dir_path}, 错误: {e}")
            return []

    def _list_directory_recursive(
        self,
        dir_path: Path,
        include_hidden: bool,
        filter_pattern: str | None,
    ) -> list[FileInfo]:
        """递归列出目录内容"""
        import fnmatch

        file_list = []

        try:
            for item in dir_path.iterdir():
                if not include_hidden and self._is_hidden_file(item):
                    continue
                if self._is_system_file(item):
                    continue

                if filter_pattern and not fnmatch.fnmatch(item.name, filter_pattern):
                    if item.is_dir():
                        # 即使目录名不匹配，也要递归处理子目录
                        sub_files = self._list_directory_recursive(
                            item, include_hidden, filter_pattern
                        )
                        file_list.extend(sub_files)
                    continue

                file_info = self.get_file_info(item)
                if file_info:
                    file_list.append(file_info)

                    if item.is_dir():
                        sub_files = self._list_directory_recursive(
                            item, include_hidden, filter_pattern
                        )
                        file_list.extend(sub_files)

        except (PermissionError, OSError) as e:
            logger.warning(f"无法访问目录: {dir_path}, 错误: {e}")

        return file_list

    def get_directory_tree(
        self,
        root_path: str | Path,
        max_depth: int = 3,
        include_files: bool = True,
    ) -> dict[str, Any]:
        """
        获取目录树结构

        Args:
            root_path: 根目录路径
            max_depth: 最大深度，-1表示无限制
            include_files: 是否包含文件

        Returns:
            Dict: 目录树结构
        """
        try:
            root_path = Path(root_path).resolve()

            if not root_path.exists() or not root_path.is_dir():
                return {"root": None, "children": []}

            root_info = self.get_file_info(root_path)
            if not root_info:
                return {"root": None, "children": []}

            tree = {
                "root": root_info.to_dict(),
                "children": self._build_tree_recursive(root_path, 0, max_depth, include_files),
            }

            return tree

        except Exception as e:
            logger.error(f"构建目录树失败: {root_path}, 错误: {e}")
            return {"root": None, "children": []}

    def _build_tree_recursive(
        self,
        path: Path,
        current_depth: int,
        max_depth: int,
        include_files: bool,
    ) -> list[dict[str, Any]]:
        """递归构建目录树"""
        if max_depth >= 0 and current_depth >= max_depth:
            return []

        children = []

        try:
            for item in path.iterdir():
                if self._is_hidden_file(item) or self._is_system_file(item):
                    continue

                info = self.get_file_info(item)
                if not info:
                    continue

                if item.is_dir():
                    node = {
                        "name": info.name,
                        "path": info.path,
                        "full_path": info.full_path,
                        "file_type": info.file_type,
                        "children_count": info.children_count,
                        "children": self._build_tree_recursive(
                            item, current_depth + 1, max_depth, include_files
                        ),
                    }
                    children.append(node)
                elif include_files and item.is_file():
                    node = {
                        "name": info.name,
                        "path": info.path,
                        "full_path": info.full_path,
                        "file_type": info.file_type,
                        "size": info.size,
                        "extension": info.extension,
                        "modified_time": info.modified_time.isoformat() if info.modified_time else None,
                    }
                    children.append(node)

        except (PermissionError, OSError) as e:
            logger.warning(f"无法访问目录: {path}, 错误: {e}")

        return children

    def _is_hidden_file(self, path: Path) -> bool:
        """判断是否为隐藏文件"""
        try:
            if os.name == "nt":
                import ctypes
                attrs = ctypes.windll.kernel32.GetFileAttributesW(str(path))
                return attrs != -1 and (attrs & 2) != 0  # FILE_ATTRIBUTE_HIDDEN
            else:
                return path.name.startswith(".")
        except Exception:
            return False

    def _is_system_file(self, path: Path) -> bool:
        """判断是否为系统文件"""
        system_files = {
            "desktop.ini",
            "thumbs.db",
            ".DS_Store",
            "RECYCLER",
            "System Volume Information",
        }
        return path.name in system_files or path.name.startswith("~$")

    def _calculate_file_hash(self, file_path: Path) -> str:
        """计算文件MD5哈希值"""
        try:
            hash_md5 = hashlib.md5()
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(8192), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except (OSError, IOError):
            return ""

    def clear_cache(self) -> None:
        """清除缓存"""
        with self._lock:
            self._file_cache.clear()
            self._hash_cache.clear()
        logger.info("文件系统缓存已清除")

    def get_cache_stats(self) -> dict[str, int]:
        """获取缓存统计信息"""
        with self._lock:
            return {
                "file_cache_size": len(self._file_cache),
                "hash_cache_size": len(self._hash_cache),
            }


# 全局文件系统工具实例
_file_system_utils: FileSystemUtils | None = None


def get_file_system_utils() -> FileSystemUtils:
    """获取全局文件系统工具实例（单例模式）"""
    global _file_system_utils
    if _file_system_utils is None:
        _file_system_utils = FileSystemUtils()
    return _file_system_utils
