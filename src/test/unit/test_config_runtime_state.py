"""Unit tests for configuration runtime state module."""

import time
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.main.config.runtime_state import (
    CacheStats,
    DatabaseStatus,
    StorageStats,
    SystemRuntimeInfo,
    build_runtime_state_report,
    get_about_section_data,
    get_cache_stats,
    get_database_status,
    get_storage_section_data,
    get_storage_stats,
    get_system_runtime_info,
    get_uptime_seconds,
)


class TestSystemRuntimeInfo:
    """Tests for SystemRuntimeInfo."""

    @patch("src.main.config.runtime_state.platform")
    def test_get_system_runtime_info(self, mock_platform: MagicMock) -> None:
        mock_platform.python_version.return_value = "3.9.6"
        mock_platform.system.return_value = "Linux"
        mock_platform.machine.return_value = "x86_64"
        mock_platform.node.return_value = "test-host"

        info = get_system_runtime_info()

        assert isinstance(info, SystemRuntimeInfo)
        assert info.version == "v0.1.0-Beta"
        assert info.build_date == "2026.03.28"
        assert info.python_version == "3.9.6"
        assert info.platform == "Linux"
        assert info.architecture == "x86_64"
        assert info.hostname == "test-host"

    def test_uptime_human_formats_short_uptime(self) -> None:
        info = SystemRuntimeInfo(
            version="v0.1.0",
            build_date="2026.03.28",
            start_time=datetime.now(timezone.utc),
            uptime_seconds=60,  # 1 minute
            python_version="3.9.0",
            platform="Linux",
            architecture="x86_64",
            hostname="localhost",
        )

        assert "1h" not in info.uptime_human
        assert "1m" in info.uptime_human or "0m" in info.uptime_human

    def test_uptime_human_formats_long_uptime(self) -> None:
        info = SystemRuntimeInfo(
            version="v0.1.0",
            build_date="2026.03.28",
            start_time=datetime.now(timezone.utc),
            uptime_seconds=90061,  # 1 day, 1 hour, 1 minute
            python_version="3.9.0",
            platform="Linux",
            architecture="x86_64",
            hostname="localhost",
        )

        assert "1d" in info.uptime_human
        assert "1h" in info.uptime_human

    def test_to_dict_converts_all_fields(self) -> None:
        info = SystemRuntimeInfo(
            version="v0.1.0",
            build_date="2026.03.28",
            start_time=datetime(2026, 3, 28, 12, 0, 0, tzinfo=timezone.utc),
            uptime_seconds=3600,
            python_version="3.9.0",
            platform="Linux",
            architecture="x86_64",
            hostname="localhost",
        )

        d = info.to_dict()
        assert d["version"] == "v0.1.0"
        assert d["uptimeSeconds"] == 3600
        assert d["uptimeHuman"] == "1h 0m"
        assert "startTime" in d


class TestStorageStats:
    """Tests for StorageStats."""

    def test_get_storage_stats_for_nonexistent_path(self, tmp_path: Path) -> None:
        stats = get_storage_stats(tmp_path / "does_not_exist")

        assert stats.exists is False
        assert stats.path.endswith("does_not_exist")

    def test_get_storage_stats_for_file(self, tmp_path: Path) -> None:
        test_file = tmp_path / "test.txt"
        test_file.write_text("hello world")

        stats = get_storage_stats(test_file)

        assert stats.exists is True
        assert stats.used_bytes == 11
        assert stats.used_mb == pytest.approx(11 / (1024 * 1024), rel=0.01)

    def test_get_storage_stats_for_directory(self, tmp_path: Path) -> None:
        (tmp_path / "file1.txt").write_text("a" * 1000)
        (tmp_path / "file2.txt").write_text("b" * 2000)

        stats = get_storage_stats(tmp_path)

        assert stats.exists is True
        assert stats.file_count == 2
        assert stats.used_bytes == 3000

    def test_storage_stats_to_dict(self) -> None:
        stats = StorageStats(
            path="/test/path",
            exists=True,
            total_bytes=1000,
            used_bytes=500,
            free_bytes=500,
            file_count=10,
        )

        d = stats.to_dict()
        assert d["exists"] is True
        assert d["usedMb"] == pytest.approx(500 / (1024 * 1024), rel=0.01)
        assert d["freeMb"] == pytest.approx(500 / (1024 * 1024), rel=0.01)


class TestDatabaseStatus:
    """Tests for DatabaseStatus."""

    def test_get_database_status_for_nonexistent_db(self, tmp_path: Path) -> None:
        status = get_database_status(tmp_path / "nonexistent.db")

        assert status.exists is False
        assert status.readable is False
        assert status.writable is False

    @patch("src.main.infra.db.SQLiteDatabase")
    def test_get_database_status_for_valid_db(self, mock_db_class: MagicMock, tmp_path: Path) -> None:
        # Create a mock database
        db_path = tmp_path / "test.db"
        db_path.write_bytes(b"fake db content")

        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_cursor.fetchall.return_value = [
            {"name": "table1"},
            {"name": "table2"},
        ]
        mock_conn.execute.return_value = mock_cursor

        mock_db = MagicMock()
        mock_db.connect.return_value.__enter__.return_value = mock_conn
        mock_db.transaction.return_value.__enter__.return_value = mock_conn
        mock_db_class.return_value = mock_db

        status = get_database_status(db_path)

        assert status.exists is True
        assert status.readable is True
        assert status.table_count == 2


class TestCacheStats:
    """Tests for CacheStats."""

    def test_get_cache_stats_for_nonexistent_cache(self, tmp_path: Path) -> None:
        stats = get_cache_stats(tmp_path / "cache", enabled=False)

        assert stats.enabled is False

    def test_get_cache_stats_for_directory(self, tmp_path: Path) -> None:
        cache_dir = tmp_path / "cache"
        cache_dir.mkdir()
        (cache_dir / "item1.cache").write_bytes(b"x" * 1024)
        (cache_dir / "item2.cache").write_bytes(b"y" * 2048)

        stats = get_cache_stats(cache_dir, enabled=True)

        assert stats.enabled is True
        assert stats.entries == 2
        assert stats.size_bytes == 3072
        assert stats.size_mb == pytest.approx(3072 / (1024 * 1024), rel=0.01)


class TestBuildRuntimeStateReport:
    """Tests for runtime state report building."""

    @patch("src.main.config.runtime_state.get_system_runtime_info")
    @patch("src.main.config.runtime_state.get_database_status")
    @patch("src.main.config.runtime_state.get_storage_stats")
    def test_build_runtime_state_report_includes_all_sections(
        self,
        mock_storage: MagicMock,
        mock_db: MagicMock,
        mock_sys: MagicMock,
        tmp_path: Path,
    ) -> None:
        mock_sys.return_value = MagicMock(to_dict=lambda: {"version": "v0.1.0"})
        mock_db.return_value = MagicMock(to_dict=lambda: {"exists": True})
        mock_storage.return_value = MagicMock(to_dict=lambda: {"exists": True})

        report = build_runtime_state_report(
            runtime_path=tmp_path / "runtime",
            privacy_db_path=tmp_path / "privacy.db",
            system_runtime_db_path=tmp_path / "system.db",
        )

        assert "system" in report
        assert "timestamp" in report
        assert "runtimeStorage" in report
        assert "privacyDatabase" in report
        assert "systemRuntimeDatabase" in report


class TestGetAboutSectionData:
    """Tests for about section data."""

    @patch("src.main.config.runtime_state.get_system_runtime_info")
    def test_get_about_section_data(self, mock_sys: MagicMock) -> None:
        mock_info = MagicMock(
            version="v0.1.0",
            build_date="2026.03.28",
            python_version="3.9.0",
            platform="Linux",
            architecture="x86_64",
            hostname="localhost",
            uptime_human="1h",
        )
        mock_info.to_dict.return_value = {
            "version": "v0.1.0",
            "buildDate": "2026.03.28",
        }
        mock_sys.return_value = mock_info

        data = get_about_section_data()

        assert "aboutHero" in data
        assert "aboutStats" in data
        assert "aboutRuntime" in data

        assert data["aboutHero"]["productName"] == "Obsidian Release Tools"
        assert data["aboutStats"]["items"][0]["value"] == "v0.1.0"


class TestGetStorageSectionData:
    """Tests for storage section data."""

    @patch("src.main.config.runtime_state.get_storage_stats")
    def test_get_storage_section_data(self, mock_storage: MagicMock, tmp_path: Path) -> None:
        mock_stats = MagicMock(
            exists=True,
            used_mb=100.5,
        )
        mock_stats.to_dict.return_value = {"exists": True, "usedMb": 100.5}
        mock_storage.return_value = mock_stats

        data = get_storage_section_data(
            runtime_path=tmp_path / "runtime",
            secrets_path=tmp_path / "secrets",
        )

        assert "runtimeStoragePath" in data
        assert "secretStoragePath" in data

        assert data["runtimeStoragePath"]["value"].endswith("runtime")
        assert data["secretStoragePath"]["value"].endswith("secrets")
