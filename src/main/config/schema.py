from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping


DEFAULT_MARKER_NAME = "Hack3rxReleaseTools"
RESOURCE_DIR_NAME = "res"
LEGACY_RESOURCE_DIR_NAME = "rec"
_KNOWN_FIELDS = {
    "marker_name",
    "vault_path",
    "attachment_path",
    "runtime_path",
    "plugin_scan_path",
    "default_browser_path",
}


def get_project_root(root_path: Path | None = None) -> Path:
    if root_path is not None:
        return Path(root_path).resolve()
    return Path(__file__).resolve().parents[3]


def get_resource_root(root_path: Path | None = None) -> Path:
    root = get_project_root(root_path)
    canonical_root = root / RESOURCE_DIR_NAME
    legacy_root = root / LEGACY_RESOURCE_DIR_NAME

    if canonical_root.exists():
        return canonical_root.resolve(strict=False)
    if legacy_root.exists():
        return legacy_root.resolve(strict=False)
    return canonical_root.resolve(strict=False)


def _rewrite_legacy_resource_path(candidate: Path, *, root_path: Path) -> Path:
    legacy_root = (root_path / LEGACY_RESOURCE_DIR_NAME).resolve(strict=False)
    canonical_root = (root_path / RESOURCE_DIR_NAME).resolve(strict=False)
    resolved_candidate = candidate.resolve(strict=False)

    try:
        relative = resolved_candidate.relative_to(legacy_root)
    except ValueError:
        return resolved_candidate
    return canonical_root / relative


def _clean_string(value: Any, default: str = "") -> str:
    text = str(value or "").strip()
    return text or default


def _normalize_path(raw_value: Any, *, base_path: Path, root_path: Path, fallback: str = "") -> str:
    text = _clean_string(raw_value)
    if not text:
        return fallback

    candidate = Path(text)
    if not candidate.is_absolute():
        candidate = base_path / candidate
    candidate = _rewrite_legacy_resource_path(candidate, root_path=root_path)
    return str(candidate.resolve(strict=False))


@dataclass(frozen=True)
class PlatformConfig:
    marker_name: str = DEFAULT_MARKER_NAME
    vault_path: str = ""
    attachment_path: str = ""
    runtime_path: str = ""
    plugin_scan_path: str = ""
    default_browser_path: str = ""
    extras: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_mapping(
        cls,
        payload: Mapping[str, Any] | None = None,
        *,
        root_path: Path | None = None,
    ) -> "PlatformConfig":
        root = get_project_root(root_path)
        resource_root = get_resource_root(root)
        values = dict(payload or {})

        vault_path = _normalize_path(values.get("vault_path"), base_path=root, root_path=root)
        attachment_base = Path(vault_path) if vault_path else root

        return cls(
            marker_name=_clean_string(values.get("marker_name"), DEFAULT_MARKER_NAME),
            vault_path=vault_path,
            attachment_path=_normalize_path(
                values.get("attachment_path"),
                base_path=attachment_base,
                root_path=root,
            ),
            runtime_path=_normalize_path(
                values.get("runtime_path"),
                base_path=root,
                root_path=root,
                fallback=str((resource_root / "runtime").resolve(strict=False)),
            ),
            plugin_scan_path=_normalize_path(
                values.get("plugin_scan_path"),
                base_path=root,
                root_path=root,
                fallback=str((root / "plugins").resolve(strict=False)),
            ),
            default_browser_path=_normalize_path(
                values.get("default_browser_path"),
                base_path=root,
                root_path=root,
            ),
            extras={key: deepcopy(value) for key, value in values.items() if key not in _KNOWN_FIELDS},
        )

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "marker_name": self.marker_name,
            "vault_path": self.vault_path,
            "attachment_path": self.attachment_path,
            "runtime_path": self.runtime_path,
            "plugin_scan_path": self.plugin_scan_path,
            "default_browser_path": self.default_browser_path,
        }
        payload.update(deepcopy(self.extras))
        return payload
