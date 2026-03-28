from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any, Mapping

from src.main.config.loader import get_default_config_store_path


class ConfigRepository:
    def __init__(self, file_path: Path | None = None, *, root_path: Path | None = None) -> None:
        self.file_path = Path(file_path) if file_path is not None else get_default_config_store_path(root_path)

    def _default_payload(self) -> dict[str, Any]:
        return {
            "global_config": {},
            "plugin_configs": {},
        }

    def load(self) -> dict[str, Any]:
        if not self.file_path.exists():
            return self._default_payload()

        data = json.loads(self.file_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return self._default_payload()

        payload = self._default_payload()
        payload["global_config"] = dict(data.get("global_config") or {})
        payload["plugin_configs"] = {
            str(plugin_id): dict(config or {})
            for plugin_id, config in dict(data.get("plugin_configs") or {}).items()
        }
        return payload

    def save(self, payload: Mapping[str, Any]) -> None:
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        temp_file = self.file_path.with_suffix(f"{self.file_path.suffix}.tmp")
        temp_file.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        temp_file.replace(self.file_path)

    def read_global_config(self) -> dict[str, Any]:
        return deepcopy(self.load()["global_config"])

    def write_global_config(self, payload: Mapping[str, Any]) -> None:
        data = self.load()
        data["global_config"] = dict(payload or {})
        self.save(data)

    def read_plugin_config(self, plugin_id: str) -> dict[str, Any]:
        return deepcopy(self.load()["plugin_configs"].get(plugin_id, {}))

    def write_plugin_config(self, plugin_id: str, payload: Mapping[str, Any]) -> None:
        data = self.load()
        data["plugin_configs"][plugin_id] = dict(payload or {})
        self.save(data)

    def list_plugin_configs(self) -> dict[str, dict[str, Any]]:
        return deepcopy(self.load()["plugin_configs"])
