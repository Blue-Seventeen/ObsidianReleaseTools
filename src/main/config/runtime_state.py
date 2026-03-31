"""System runtime state information.

This module provides:
- System runtime information (version, build date, uptime)
- Database status
- Cache status
- Storage usage statistics
"""

from __future__ import annotations

import os
import platform
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


# Build-time constants (could be replaced by build script)
_BUILD_DATE = "2026.03.28"
_VERSION = "v0.1.0-Beta"


@dataclass
class StorageStats:
    """Storage usage statistics for a path."""

    path: str
    exists: bool
    total_bytes: int | None = None
    used_bytes: int | None = None
    free_bytes: int | None = None
    file_count: int | None = None
    last_modified: datetime | None = None

    @property
    def used_mb(self) -> float | None:
        return self.used_bytes / (1024 * 1024) if self.used_bytes is not None else None

    @property
    def free_mb(self) -> float | None:
        return self.free_bytes / (1024 * 1024) if self.free_bytes is not None else None

    @property
    def total_mb(self) -> float | None:
        return self.total_bytes / (1024 * 1024) if self.total_bytes is not None else None

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": str(self.path),
            "exists": self.exists,
            "totalBytes": self.total_bytes,
            "usedBytes": self.used_bytes,
            "freeBytes": self.free_bytes,
            "fileCount": self.file_count,
            "usedMb": self.used_mb,
            "freeMb": self.free_mb,
            "totalMb": self.total_mb,
            "lastModified": self.last_modified.isoformat() if self.last_modified else None,
        }


@dataclass
class DatabaseStatus:
    """Status of a database file."""

    path: str
    exists: bool
    readable: bool
    writable: bool
    size_bytes: int | None = None
    table_count: int | None = None
    last_modified: datetime | None = None

    @property
    def size_kb(self) -> float | None:
        return self.size_bytes / 1024 if self.size_bytes is not None else None

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": str(self.path),
            "exists": self.exists,
            "readable": self.readable,
            "writable": self.writable,
            "sizeBytes": self.size_bytes,
            "sizeKb": self.size_kb,
            "tableCount": self.table_count,
            "lastModified": self.last_modified.isoformat() if self.last_modified else None,
        }


@dataclass
class CacheStats:
    """Cache statistics."""

    enabled: bool
    entries: int | None = None
    size_bytes: int | None = None
    hit_rate: float | None = None
    last_clear: datetime | None = None

    @property
    def size_mb(self) -> float | None:
        return self.size_bytes / (1024 * 1024) if self.size_bytes is not None else None

    def to_dict(self) -> dict[str, Any]:
        return {
            "enabled": self.enabled,
            "entries": self.entries,
            "sizeBytes": self.size_bytes,
            "sizeMb": self.size_mb,
            "hitRate": self.hit_rate,
            "lastClear": self.last_clear.isoformat() if self.last_clear else None,
        }


@dataclass
class SystemRuntimeInfo:
    """Complete system runtime information."""

    version: str
    build_date: str
    start_time: datetime
    uptime_seconds: float
    python_version: str
    platform: str
    architecture: str
    hostname: str

    @property
    def uptime_human(self) -> str:
        """Return uptime in human-readable format."""
        seconds = int(self.uptime_seconds)
        days = seconds // 86400
        hours = (seconds % 86400) // 3600
        minutes = (seconds % 3600) // 60

        if days > 0:
            return f"{days}d {hours}h {minutes}m"
        if hours > 0:
            return f"{hours}h {minutes}m"
        return f"{minutes}m"

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "buildDate": self.build_date,
            "startTime": self.start_time.isoformat(),
            "uptimeSeconds": self.uptime_seconds,
            "uptimeHuman": self.uptime_human,
            "pythonVersion": self.python_version,
            "platform": self.platform,
            "architecture": self.architecture,
            "hostname": self.hostname,
        }


# Store process start time
_process_start_time = datetime.now(timezone.utc)


def get_process_start_time() -> datetime:
    """Get the process start time."""
    return _process_start_time


def get_uptime_seconds() -> float:
    """Get process uptime in seconds."""
    return (datetime.now(timezone.utc) - _process_start_time).total_seconds()


def get_system_runtime_info() -> SystemRuntimeInfo:
    """Get complete system runtime information."""
    return SystemRuntimeInfo(
        version=_VERSION,
        build_date=_BUILD_DATE,
        start_time=_process_start_time,
        uptime_seconds=get_uptime_seconds(),
        python_version=platform.python_version(),
        platform=platform.system(),
        architecture=platform.machine(),
        hostname=platform.node(),
    )


def get_storage_stats(path: str | Path) -> StorageStats:
    """Get storage statistics for a given path."""
    path_obj = Path(path)

    if not path_obj.exists():
        return StorageStats(path=str(path_obj), exists=False)

    try:
        stat = path_obj.stat()

        # For directories, count files and calculate total size
        file_count = 0
        total_size = 0

        if path_obj.is_dir():
            for item in path_obj.rglob("*"):
                if item.is_file():
                    file_count += 1
                    try:
                        total_size += item.stat().st_size
                    except (OSError, PermissionError):
                        pass
        else:
            # For files, just get the size
            file_count = 1
            total_size = stat.st_size

        # Get disk usage for the mount point
        try:
            disk_usage = os.statvfs(path_obj) if hasattr(os, 'statvfs') else None
            if disk_usage:
                total_bytes = disk_usage.f_frsize * disk_usage.f_blocks
                free_bytes = disk_usage.f_frsize * disk_usage.f_bavail
            else:
                total_bytes = None
                free_bytes = None
        except (OSError, AttributeError):
            total_bytes = None
            free_bytes = None

        return StorageStats(
            path=str(path_obj.resolve()),
            exists=True,
            total_bytes=total_bytes,
            used_bytes=total_size,
            free_bytes=free_bytes,
            file_count=file_count,
            last_modified=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc),
        )
    except (OSError, PermissionError):
        return StorageStats(path=str(path_obj.resolve()), exists=True)


def get_database_status(db_path: str | Path) -> DatabaseStatus:
    """Get status of a database file."""
    from src.main.infra.db import SQLiteDatabase

    path_obj = Path(db_path)

    if not path_obj.exists():
        return DatabaseStatus(
            path=str(path_obj),
            exists=False,
            readable=False,
            writable=False,
        )

    try:
        stat = path_obj.stat()

        # Try to open and query the database
        readable = False
        writable = False
        table_count = None

        try:
            db = SQLiteDatabase(path_obj)
            with db.connect() as conn:
                cursor = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
                )
                tables = cursor.fetchall()
                table_count = len(tables)
            readable = True

            # Test write by starting a transaction
            try:
                with db.transaction() as conn:
                    conn.execute("BEGIN")
                writable = True
            except Exception:
                writable = False
        except Exception:
            pass

        return DatabaseStatus(
            path=str(path_obj.resolve()),
            exists=True,
            readable=readable,
            writable=writable,
            size_bytes=stat.st_size,
            table_count=table_count,
            last_modified=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc),
        )
    except (OSError, PermissionError):
        return DatabaseStatus(
            path=str(path_obj.resolve()),
            exists=True,
            readable=False,
            writable=False,
        )


def get_cache_stats(cache_dir: str | Path, enabled: bool = True) -> CacheStats:
    """Get cache statistics for a cache directory."""
    path_obj = Path(cache_dir)

    if not path_obj.exists() or not enabled:
        return CacheStats(enabled=enabled)

    try:
        file_count = 0
        total_size = 0
        last_clear = None

        for item in path_obj.rglob("*"):
            if item.is_file():
                file_count += 1
                try:
                    stat = item.stat()
                    total_size += stat.st_size
                    if last_clear is None or stat.st_mtime < last_clear.timestamp():
                        last_clear = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)
                except (OSError, PermissionError):
                    pass

        return CacheStats(
            enabled=enabled,
            entries=file_count,
            size_bytes=total_size,
            hit_rate=None,  # Requires cache implementation
            last_clear=last_clear,
        )
    except (OSError, PermissionError):
        return CacheStats(enabled=enabled)


def build_runtime_state_report(
    *,
    runtime_path: str | Path | None = None,
    privacy_db_path: str | Path | None = None,
    system_runtime_db_path: str | Path | None = None,
    cache_path: str | Path | None = None,
) -> dict[str, Any]:
    """Build complete runtime state report.

    Args:
        runtime_path: Path to runtime data directory
        privacy_db_path: Path to privacy database
        system_runtime_db_path: Path to system runtime database
        cache_path: Path to cache directory

    Returns:
        Dict containing all runtime state information
    """
    report: dict[str, Any] = {
        "system": get_system_runtime_info().to_dict(),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    # Storage stats
    if runtime_path:
        report["runtimeStorage"] = get_storage_stats(runtime_path).to_dict()

    # Database status
    if privacy_db_path:
        report["privacyDatabase"] = get_database_status(privacy_db_path).to_dict()

    if system_runtime_db_path:
        report["systemRuntimeDatabase"] = get_database_status(system_runtime_db_path).to_dict()

    # Cache stats
    if cache_path:
        report["cache"] = get_cache_stats(cache_path).to_dict()

    return report


def get_about_section_data(
    *,
    runtime_path: str | Path | None = None,
    privacy_db_path: str | Path | None = None,
    system_runtime_db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Get data for the "About" section of settings page.

    This matches the structure expected by the frontend's aboutHero component.
    """
    system_info = get_system_runtime_info()

    return {
        "aboutHero": {
            "logoText": "Op",
            "productName": "Obsidian Release Tools",
            "description": "跨平台内容发布管理系统",
            "statusLabel": "运行正常",
            "statusTone": "green",
        },
        "aboutStats": {
            "items": [
                {"value": system_info.version, "label": "当前版本"},
                {"value": system_info.build_date, "label": "构建日期"},
            ]
        },
        "aboutRuntime": {
            "items": [
                {"label": "Python", "value": f"v{system_info.python_version}"},
                {"label": "系统", "value": f"{system_info.platform} {system_info.architecture}"},
                {"label": "主机名", "value": system_info.hostname},
                {"label": "运行时长", "value": system_info.uptime_human},
            ]
        },
    }


def get_storage_section_data(
    *,
    runtime_path: str | Path,
    secrets_path: str | Path,
    cache_path: str | Path | None = None,
) -> dict[str, Any]:
    """Get data for storage-related settings items."""
    runtime_stats = get_storage_stats(runtime_path)
    secrets_stats = get_storage_stats(secrets_path)

    data: dict[str, Any] = {
        "runtimeStoragePath": {
            "value": str(runtime_path),
            "exists": runtime_stats.exists,
            "stats": [
                {"key": "usedSpace", "label": "已用空间", "value": f"{runtime_stats.used_mb:.1f} MB"}
                if runtime_stats.used_mb is not None
                else {"key": "usedSpace", "label": "已用空间", "value": "N/A"},
            ],
        },
        "secretStoragePath": {
            "value": str(secrets_path),
            "exists": secrets_stats.exists,
            "tags": [
                {"label": "AES-256 加密", "tone": "green"},
            ],
        },
    }

    if cache_path:
        cache_stats = get_cache_stats(cache_path)
        data["cacheStats"] = {
            "enabled": cache_stats.enabled,
            "entries": cache_stats.entries,
            "sizeMb": cache_stats.size_mb,
        }

    return data

