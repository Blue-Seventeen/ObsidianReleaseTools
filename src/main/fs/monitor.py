"""
文件系统监控模块
使用 watchdog 库实现对指定文件夹的实时监控
支持文件创建、修改、删除、移动等事件的监听和处理
"""

from __future__ import annotations

import threading
import time
from collections import deque
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Union, Optional

from loguru import logger
from watchdog.events import FileSystemEvent as WatchdogEvent
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from src.main.fs.models import EventType, FileSystemEvent, FileInfo
from src.main.fs.utils import FileSystemUtils, get_file_system_utils


class FileEventHandler(FileSystemEventHandler):
    """
    自定义文件系统事件处理器
    继承自 watchdog 的 FileSystemEventHandler
    """

    def __init__(
        self,
        monitor_path: str,
        callback: Optional[Callable[[FileSystemEvent], None]] = None,
        file_utils: Optional[FileSystemUtils] = None,
    ) -> None:
        super().__init__()
        self.monitor_path = Path(monitor_path)
        self.callback = callback
        self.file_utils = file_utils or get_file_system_utils()
        self.event_count = 0

        logger.debug(f"初始化文件事件处理器，监控路径: {monitor_path}")

    def on_created(self, event: WatchdogEvent) -> None:
        """文件或目录创建事件"""
        try:
            self.event_count += 1
            event_data = self._create_event_data(event, EventType.CREATED)

            logger.debug(f"创建事件: {event_data.file_path}")

            if self.callback:
                self.callback(event_data)

        except Exception as e:
            logger.error(f"处理创建事件失败: {e}")

    def on_modified(self, event: WatchdogEvent) -> None:
        """文件或目录修改事件"""
        try:
            # 忽略目录修改事件
            if event.is_directory:
                return

            self.event_count += 1
            event_data = self._create_event_data(event, EventType.MODIFIED)

            logger.debug(f"修改事件: {event_data.file_path}")

            if self.callback:
                self.callback(event_data)

        except Exception as e:
            logger.error(f"处理修改事件失败: {e}")

    def on_deleted(self, event: WatchdogEvent) -> None:
        """文件或目录删除事件"""
        try:
            self.event_count += 1
            event_data = self._create_event_data(event, EventType.DELETED)

            logger.debug(f"删除事件: {event_data.file_path}")

            if self.callback:
                self.callback(event_data)

        except Exception as e:
            logger.error(f"处理删除事件失败: {e}")

    def on_moved(self, event: WatchdogEvent) -> None:
        """文件或目录移动事件"""
        try:
            self.event_count += 1
            event_data = self._create_event_data(event, EventType.MOVED)

            logger.debug(f"移动事件: {event.src_path} -> {event.dest_path}")

            if self.callback:
                self.callback(event_data)

        except Exception as e:
            logger.error(f"处理移动事件失败: {e}")

    def _create_event_data(
        self, event: WatchdogEvent, event_type: EventType
    ) -> FileSystemEvent:
        """创建标准化的事件数据对象"""
        import os

        event_data = FileSystemEvent(
            event_id=f"{event_type.value}_{int(time.time() * 1000)}_{self.event_count}",
            event_type=event_type.value,
            is_directory=event.is_directory,
            file_type="directory" if event.is_directory else "file",
        )

        if event_type == EventType.MOVED:
            event_data.src_path = event.src_path
            event_data.dest_path = event.dest_path
            event_data.file_path = event.dest_path
            event_data.file_name = Path(event.dest_path).name
        else:
            event_data.file_path = event.src_path
            event_data.file_name = Path(event.src_path).name

        # 获取文件扩展名
        if not event.is_directory:
            event_data.extension = Path(event_data.file_path).suffix.lower()

        # 获取文件信息（如果文件存在）
        try:
            if os.path.exists(event_data.file_path):
                stat = os.stat(event_data.file_path)
                event_data.file_size = stat.st_size
                event_data.modified_time = datetime.fromtimestamp(stat.st_mtime)
                event_data.created_time = datetime.fromtimestamp(stat.st_ctime)
        except (OSError, IOError) as e:
            logger.warning(f"无法获取文件信息: {event_data.file_path}, 错误: {e}")

        return event_data


class FileSystemMonitor:
    """
    文件系统监控器
    管理多个监控任务，提供统一的监控接口
    """

    def __init__(self, max_events: int = 1000) -> None:
        self.observers: dict[str, Observer] = {}
        self.monitors: dict[str, dict[str, Any]] = {}
        self.event_handlers: dict[str, FileEventHandler] = {}
        self.event_callbacks: list[Callable[[FileSystemEvent], None]] = []
        self.is_running = False

        # 事件队列（用于轮询）
        self._event_queue: deque[FileSystemEvent] = deque(maxlen=max_events)
        self._event_lock = threading.Lock()

        # 文件系统工具
        self._file_utils = get_file_system_utils()

        logger.info("初始化文件系统监控器")

    def add_event_callback(self, callback: Callable[[FileSystemEvent], None]) -> None:
        """添加事件回调函数"""
        self.event_callbacks.append(callback)
        logger.debug(f"添加事件回调函数: {callback.__name__ if hasattr(callback, '__name__') else 'anonymous'}")

    def start_monitoring(
        self,
        monitor_path: str,
        recursive: bool = True,
        monitor_id: Optional[str] = None,
    ) -> str:
        """
        开始监控指定路径

        Args:
            monitor_path: 要监控的路径
            recursive: 是否递归监控子目录
            monitor_id: 监控器ID，如果不提供则自动生成

        Returns:
            str: 监控器ID

        Raises:
            ValueError: 路径不存在或已被监控
            RuntimeError: 监控器启动失败
        """
        monitor_path = str(Path(monitor_path).resolve())

        # 验证路径
        if not Path(monitor_path).exists():
            raise ValueError(f"监控路径不存在: {monitor_path}")

        if not Path(monitor_path).is_dir():
            raise ValueError(f"监控路径必须是目录: {monitor_path}")

        # 检查是否已存在监控
        for mid, info in self.monitors.items():
            if info["path"] == monitor_path and info["status"] == "running":
                logger.warning(f"路径已在监控中: {monitor_path}, 监控器ID: {mid}")
                return mid

        # 生成监控器ID
        if not monitor_id:
            monitor_id = f"monitor_{int(time.time() * 1000)}"

        try:
            # 创建事件处理器
            def event_callback(event_data: FileSystemEvent) -> None:
                # 添加到事件队列
                with self._event_lock:
                    self._event_queue.append(event_data)

                # 调用所有注册的回调函数
                for callback in self.event_callbacks:
                    try:
                        callback(event_data)
                    except Exception as e:
                        logger.error(f"事件回调函数执行失败: {e}")

            event_handler = FileEventHandler(monitor_path, event_callback, self._file_utils)

            # 创建观察者
            observer = Observer()
            observer.schedule(event_handler, monitor_path, recursive=recursive)

            # 启动观察者
            observer.start()

            # 记录监控信息
            self.observers[monitor_id] = observer
            self.event_handlers[monitor_id] = event_handler
            self.monitors[monitor_id] = {
                "path": monitor_path,
                "recursive": recursive,
                "start_time": datetime.now(),
                "event_count": 0,
                "status": "running",
            }

            self.is_running = True

            logger.info(f"开始监控路径: {monitor_path}, 监控器ID: {monitor_id}")
            return monitor_id

        except Exception as e:
            logger.error(f"启动监控失败: {monitor_path}, 错误: {e}")
            raise RuntimeError(f"启动监控失败: {e}")

    def stop_monitoring(self, monitor_id: str) -> bool:
        """
        停止指定监控器

        Args:
            monitor_id: 监控器ID

        Returns:
            bool: 是否成功停止
        """
        if monitor_id not in self.observers:
            logger.warning(f"监控器不存在: {monitor_id}")
            return False

        try:
            observer = self.observers[monitor_id]
            observer.stop()
            observer.join(timeout=5)

            # 清理资源
            del self.observers[monitor_id]

            if monitor_id in self.event_handlers:
                del self.event_handlers[monitor_id]

            if monitor_id in self.monitors:
                self.monitors[monitor_id]["status"] = "stopped"

            logger.info(f"成功停止监控器: {monitor_id}")
            return True

        except Exception as e:
            logger.error(f"停止监控器失败: {monitor_id}, 错误: {e}")
            return False

    def stop_all_monitoring(self) -> None:
        """停止所有监控器"""
        for monitor_id in list(self.observers.keys()):
            self.stop_monitoring(monitor_id)

        self.is_running = False
        logger.info("停止所有监控器")

    def get_monitor_status(self, monitor_id: Optional[str] = None) -> dict[str, Any]:
        """
        获取监控器状态

        Args:
            monitor_id: 监控器ID，如果为None则返回所有监控器状态

        Returns:
            Dict: 监控器状态信息
        """
        if monitor_id:
            if monitor_id not in self.monitors:
                return {}

            monitor_info = self.monitors[monitor_id].copy()
            monitor_info["monitor_id"] = monitor_id

            if monitor_id in self.event_handlers:
                handler = self.event_handlers[monitor_id]
                monitor_info["event_count"] = handler.event_count

            return monitor_info
        else:
            all_status = {}
            for mid, info in self.monitors.items():
                status_info = info.copy()
                status_info["monitor_id"] = mid

                if mid in self.event_handlers:
                    handler = self.event_handlers[mid]
                    status_info["event_count"] = handler.event_count

                all_status[mid] = status_info

            return {
                "is_monitoring": self.is_running,
                "total_monitors": len(self.monitors),
                "monitors": all_status,
            }

    def get_monitored_paths(self) -> list[str]:
        """获取所有监控路径"""
        return [info["path"] for info in self.monitors.values()]

    def is_path_monitored(self, path: str) -> bool:
        """检查路径是否正在被监控"""
        return path in self.get_monitored_paths()

    def poll_events(
        self,
        last_event_id: Optional[str] = None,
        event_types: Optional[list[str]] = None,
        path_prefix: Optional[str] = None,
        limit: int = 100,
    ) -> tuple[list[dict[str, Any]], bool]:
        """
        轮询文件系统事件

        Args:
            last_event_id: 上次轮询的最后一个事件ID
            event_types: 事件类型过滤
            path_prefix: 路径前缀过滤
            limit: 最大返回事件数

        Returns:
            Tuple[List[Dict], bool]: (事件列表, 是否还有更多事件)
        """
        events = []
        found_last = last_event_id is None

        with self._event_lock:
            for event in self._event_queue:
                # 检查是否在上次轮询之后
                if not found_last:
                    if event.event_id == last_event_id:
                        found_last = True
                    continue

                # 过滤事件类型
                if event_types and event.event_type not in event_types:
                    continue

                # 过滤路径前缀
                if path_prefix and not event.file_path.startswith(path_prefix):
                    continue

                events.append(event.to_dict())

                if len(events) >= limit:
                    break

        has_more = len(events) < len(self._event_queue)
        return events, has_more

    def get_directory_tree(
        self,
        path: str,
        recursive: bool = False,
        max_depth: int = 3,
    ) -> dict[str, Any]:
        """获取目录树"""
        return self._file_utils.get_directory_tree(path, max_depth=max_depth, include_files=True)

    def list_directory(
        self,
        path: str,
        pattern: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        """列出目录文件"""
        files = self._file_utils.list_directory(path, recursive=False, filter_pattern=pattern)
        return [f.to_dict() for f in files]

    def clear_event_queue(self) -> None:
        """清空事件队列"""
        with self._event_lock:
            self._event_queue.clear()
        logger.info("事件队列已清空")


# 全局监控器实例
_file_system_monitor: FileSystemMonitor | None = None


def get_file_system_monitor() -> FileSystemMonitor:
    """获取全局文件系统监控器实例（单例模式）"""
    global _file_system_monitor
    if _file_system_monitor is None:
        _file_system_monitor = FileSystemMonitor()
    return _file_system_monitor
