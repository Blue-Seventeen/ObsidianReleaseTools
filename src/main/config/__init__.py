"""System settings module."""

from src.main.config.audit import AuditAction, AuditCategory, BackupManager, ConfigAuditor
from src.main.config.metadata import (
    build_ui_schema,
    get_field_metadata,
    get_file_metadata,
    get_navigation_config,
    get_section_metadata,
    list_field_metadata,
    list_file_metadata,
    list_section_metadata,
    validate_field_value,
)
from src.main.config.repository import ConfigRepository
from src.main.config.runtime_state import (
    build_runtime_state_report,
    get_about_section_data,
    get_storage_section_data,
    get_storage_stats,
    get_system_runtime_info,
)
from src.main.config.schema import DEFAULT_MARKER_NAME, PlatformConfig
from src.main.config.service import ConfigService

__all__ = [
    # Core
    "ConfigRepository",
    "ConfigService",
    "DEFAULT_MARKER_NAME",
    "PlatformConfig",
    # Metadata
    "build_ui_schema",
    "get_field_metadata",
    "get_file_metadata",
    "get_navigation_config",
    "get_section_metadata",
    "list_field_metadata",
    "list_file_metadata",
    "list_section_metadata",
    "validate_field_value",
    # Runtime state
    "build_runtime_state_report",
    "get_about_section_data",
    "get_storage_section_data",
    "get_storage_stats",
    "get_system_runtime_info",
    # Audit & Backup
    "AuditAction",
    "AuditCategory",
    "BackupManager",
    "ConfigAuditor",
]
