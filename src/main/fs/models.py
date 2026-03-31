"""
文件系统数据模型
定义文件事件类型、文件信息等数据结构
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class EventType(Enum):
    """文件系统事件类型枚举"""
    CREATED = "created"
    MODIFIED = "modified"
    DELETED = "deleted"
    MOVED = "moved"


@dataclass
class FileSystemEvent:
    """文件系统事件数据结构"""
    event_id: str = ""
    event_type: str = ""
    file_path: str = ""
    file_name: str = ""
    file_size: int = 0
    file_type: str = "file"  # file or directory
    extension: str = ""
    modified_time: datetime = field(default_factory=datetime.now)
    created_time: datetime = field(default_factory=datetime.now)
    is_directory: bool = False
    src_path: str = ""  # 用于移动事件
    dest_path: str = ""  # 用于移动事件
    md5_hash: str = ""
    additional_info: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """转换为字典"""
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "file_path": self.file_path,
            "file_name": self.file_name,
            "file_size": self.file_size,
            "file_type": self.file_type,
            "extension": self.extension,
            "modified_time": self.modified_time.isoformat() if self.modified_time else None,
            "created_time": self.created_time.isoformat() if self.created_time else None,
            "is_directory": self.is_directory,
            "src_path": self.src_path,
            "dest_path": self.dest_path,
            "md5_hash": self.md5_hash,
            "additional_info": self.additional_info,
        }


@dataclass
class FileInfo:
    """文件信息数据结构"""
    name: str = ""
    path: str = ""
    full_path: str = ""
    size: int = 0
    file_type: str = "file"  # file or directory
    extension: str = ""
    created_time: datetime = field(default_factory=datetime.now)
    modified_time: datetime = field(default_factory=datetime.now)
    is_hidden: bool = False
    is_system: bool = False
    children_count: int = 0  # 仅对目录有效
    children: list["FileInfo"] = field(default_factory=list)
    md5_hash: str = ""

    def to_dict(self) -> dict[str, Any]:
        """转换为字典"""
        return {
            "name": self.name,
            "path": self.path,
            "full_path": self.full_path,
            "size": self.size,
            "file_type": self.file_type,
            "extension": self.extension,
            "created_time": self.created_time.isoformat() if self.created_time else None,
            "modified_time": self.modified_time.isoformat() if self.modified_time else None,
            "is_hidden": self.is_hidden,
            "is_system": self.is_system,
            "children_count": self.children_count,
            "md5_hash": self.md5_hash,
        }
