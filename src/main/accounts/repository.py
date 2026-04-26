from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any, Iterable, Mapping

from src.main.accounts.models import AccountRecord, ActiveAccountPointer
from src.main.config.schema import get_resource_root


def get_default_account_store_path(root_path: Path | None = None) -> Path:
    """Return the legacy JSON account store path.

    New platform services use ``res/db/privacy.db``. This path is kept only for
    read-only import/fallback utilities and explicit legacy tests.
    """

    return get_resource_root(root_path) / "runtime" / "accounts.json"


class AccountRepository:
    def __init__(self, file_path: Path | None = None, *, root_path: Path | None = None) -> None:
        self.file_path = Path(file_path) if file_path is not None else get_default_account_store_path(root_path)

    def _default_payload(self) -> dict[str, Any]:
        return {
            "accounts": {},
            "active_accounts": {},
        }

    def load(self) -> dict[str, Any]:
        if not self.file_path.exists():
            return self._default_payload()

        data = json.loads(self.file_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return self._default_payload()

        payload = self._default_payload()
        payload["accounts"] = {
            str(plugin_id): {
                str(account_id): dict(record or {})
                for account_id, record in dict(accounts or {}).items()
            }
            for plugin_id, accounts in dict(data.get("accounts") or {}).items()
        }
        payload["active_accounts"] = {
            str(plugin_id): dict(pointer or {})
            for plugin_id, pointer in dict(data.get("active_accounts") or {}).items()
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

    def list_by_plugin(self, plugin_id: str) -> list[AccountRecord]:
        data = self.load()
        bucket = dict(data["accounts"].get(plugin_id, {}))
        return [AccountRecord.from_mapping(record) for record in bucket.values()]

    def get(self, plugin_id: str, account_id: str) -> AccountRecord | None:
        data = self.load()
        record = data["accounts"].get(plugin_id, {}).get(account_id)
        if record is None:
            return None
        return AccountRecord.from_mapping(record)

    def upsert(self, record: AccountRecord) -> AccountRecord:
        data = self.load()
        data["accounts"].setdefault(record.plugin_id, {})
        # Use to_dict_for_json() to exclude sensitive credentials
        # Credentials are stored only in encrypted database (privacy.db)
        data["accounts"][record.plugin_id][record.account_id] = record.to_dict_for_json()
        self.save(data)
        return record

    def replace_plugin_accounts(self, plugin_id: str, records: Iterable[AccountRecord]) -> None:
        data = self.load()
        # Use to_dict_for_json() to exclude sensitive credentials
        bucket = {record.account_id: record.to_dict_for_json() for record in records}
        if bucket:
            data["accounts"][plugin_id] = bucket
        else:
            data["accounts"].pop(plugin_id, None)
        self.save(data)

    def get_active(self, plugin_id: str) -> ActiveAccountPointer | None:
        pointer = self.load()["active_accounts"].get(plugin_id)
        if pointer is None:
            return None
        return ActiveAccountPointer.from_mapping(pointer)

    def set_active(self, plugin_id: str, account_id: str, *, activated_at: str | None = None) -> ActiveAccountPointer:
        pointer = ActiveAccountPointer(
            plugin_id=plugin_id,
            account_id=account_id,
            activated_at=activated_at or ActiveAccountPointer(plugin_id=plugin_id, account_id=account_id).activated_at,
        )
        data = self.load()
        data["active_accounts"][plugin_id] = pointer.to_dict()
        self.save(data)
        return pointer

    def clear_active(self, plugin_id: str) -> None:
        data = self.load()
        data["active_accounts"].pop(plugin_id, None)
        self.save(data)

    def dump(self) -> dict[str, Any]:
        return deepcopy(self.load())
