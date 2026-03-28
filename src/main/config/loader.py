from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

from src.main.config.schema import PlatformConfig, get_project_root, get_resource_root


def get_default_config_store_path(root_path: Path | None = None) -> Path:
    root = get_project_root(root_path)
    return get_resource_root(root) / "runtime" / "platform_config.json"


def load_default_platform_config(root_path: Path | None = None) -> PlatformConfig:
    return PlatformConfig.from_mapping({}, root_path=root_path)


def normalize_platform_config(
    payload: Mapping[str, Any] | None = None,
    *,
    root_path: Path | None = None,
) -> PlatformConfig:
    return PlatformConfig.from_mapping(payload, root_path=root_path)
