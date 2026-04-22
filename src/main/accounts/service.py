from __future__ import annotations

from collections.abc import Mapping
from copy import deepcopy
from dataclasses import replace
from typing import Any

from src.main.accounts.models import AccountRecord, utc_now_iso
from src.main.accounts.repository import AccountRepository
from src.main.accounts.session import build_active_account_summary, extract_session_summary
from src.main.accounts.validator import (
    validate_account_id,
    validate_display_name,
    validate_json_mapping,
    validate_plugin_id,
)
from src.main.config.merger import deep_merge_dicts
from src.main.config.service import ConfigService


class AccountService:
    def __init__(
        self,
        repository: AccountRepository | None = None,
        config_service: ConfigService | None = None,
    ) -> None:
        self.repository = repository or AccountRepository()
        self.config_service = config_service or ConfigService()

    def _list_records_by_plugin(self, plugin_id: str) -> list[AccountRecord]:
        return self.repository.list_by_plugin(validate_plugin_id(plugin_id))

    def _get_record(self, plugin_id: str, account_id: str) -> AccountRecord:
        normalized_plugin_id = validate_plugin_id(plugin_id)
        normalized_account_id = validate_account_id(account_id)
        record = self.repository.get(normalized_plugin_id, normalized_account_id)
        if record is None:
            raise KeyError(f"unknown account: {normalized_plugin_id}/{normalized_account_id}")
        return record

    def _get_default_record(self, plugin_id: str) -> AccountRecord | None:
        records = self._list_records_by_plugin(plugin_id)
        for record in records:
            if record.is_default:
                return record
        return records[0] if records else None

    def _ensure_single_default(
        self,
        records: list[AccountRecord],
        *,
        preferred_account_id: str | None = None,
    ) -> list[AccountRecord]:
        default_ids = [record.account_id for record in records if record.is_default]
        if len(default_ids) == 1:
            return records

        chosen_account_id = preferred_account_id or (default_ids[0] if default_ids else (records[0].account_id if records else None))
        if chosen_account_id is None:
            return records

        normalized_records: list[AccountRecord] = []
        for record in records:
            normalized_records.append(replace(record, is_default=record.account_id == chosen_account_id))
        return normalized_records

    def _sort_records(self, records: list[AccountRecord]) -> list[AccountRecord]:
        return sorted(records, key=lambda record: (not record.is_default, record.display_name or record.account_id))

    def upsert_account(
        self,
        plugin_id: str,
        account_id: str,
        *,
        display_name: str | None = None,
        description: str | None = None,
        is_default: bool | None = None,
        config: Mapping[str, Any] | None = None,
        credentials: Mapping[str, Any] | None = None,
        session_summary: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        normalized_plugin_id = validate_plugin_id(plugin_id)
        normalized_account_id = validate_account_id(account_id)
        normalized_display_name = validate_display_name(display_name)
        normalized_description = validate_display_name(description)  # reuse validation
        normalized_config = validate_json_mapping(config, "config")
        normalized_credentials = validate_json_mapping(credentials, "credentials")
        normalized_session_summary = validate_json_mapping(session_summary, "session_summary")

        existing_records = self._list_records_by_plugin(normalized_plugin_id)
        existing_map = {record.account_id: record for record in existing_records}
        existing = existing_map.get(normalized_account_id)
        now = utc_now_iso()

        if existing is None:
            final_is_default = bool(is_default) if is_default is not None else not existing_records
            record = AccountRecord(
                account_id=normalized_account_id,
                plugin_id=normalized_plugin_id,
                display_name=normalized_display_name,
                description=normalized_description,
                is_default=final_is_default,
                config=normalized_config,
                credentials=normalized_credentials,
                session_summary=normalized_session_summary,
                created_at=now,
                updated_at=now,
            )
        else:
            record = AccountRecord(
                account_id=existing.account_id,
                plugin_id=existing.plugin_id,
                display_name=normalized_display_name or existing.display_name,
                description=normalized_description if normalized_description is not None else existing.description,
                is_default=existing.is_default if is_default is None else bool(is_default),
                config=deep_merge_dicts(existing.config, normalized_config),
                credentials=deep_merge_dicts(existing.credentials, normalized_credentials),
                session_summary=deep_merge_dicts(existing.session_summary, normalized_session_summary)
                if normalized_session_summary
                else deepcopy(existing.session_summary),
                created_at=existing.created_at,
                updated_at=now,
            )

        other_records = [item for item in existing_records if item.account_id != normalized_account_id]
        combined_records = other_records + [record]
        combined_records = self._ensure_single_default(
            combined_records,
            preferred_account_id=record.account_id if record.is_default or not any(item.is_default for item in combined_records) else None,
        )
        self.repository.replace_plugin_accounts(normalized_plugin_id, combined_records)
        return self._get_record(normalized_plugin_id, normalized_account_id).to_dict()

    def get_account(self, plugin_id: str, account_id: str) -> dict[str, Any]:
        return self._get_record(plugin_id, account_id).to_dict()

    def list_accounts_by_plugin(self, plugin_id: str) -> list[dict[str, Any]]:
        normalized_plugin_id = validate_plugin_id(plugin_id)
        active_pointer = self.repository.get_active(normalized_plugin_id)
        records = self._sort_records(self._list_records_by_plugin(normalized_plugin_id))
        results: list[dict[str, Any]] = []
        for record in records:
            payload = record.to_dict()
            payload["active"] = active_pointer is not None and active_pointer.account_id == record.account_id
            results.append(payload)
        return results

    def list_all_accounts(self) -> list[dict[str, Any]]:
        dump = self.repository.dump()
        plugin_ids = sorted(str(plugin_id) for plugin_id in dump.get("accounts", {}).keys())
        results: list[dict[str, Any]] = []
        for plugin_id in plugin_ids:
            results.extend(self.list_accounts_by_plugin(plugin_id))
        return results

    def activate_account(
        self,
        plugin_id: str,
        account_id: str | None = None,
        *,
        plugin: Any | None = None,
        overrides: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        normalized_plugin_id = validate_plugin_id(plugin_id)
        record = self._get_record(normalized_plugin_id, account_id) if account_id else self._get_default_record(normalized_plugin_id)
        if record is None:
            raise KeyError(f"no account found for plugin: {normalized_plugin_id}")

        runtime_config = self.config_service.get_merged_runtime_config(
            normalized_plugin_id,
            account_context=record.to_dict(),
            overrides=overrides,
        )

        validation_result: dict[str, Any] = {}
        plugin_result: dict[str, Any] = {}
        if plugin is not None:
            if hasattr(plugin, "validate_account_context"):
                validation_result = dict(plugin.validate_account_context(runtime_config) or {})
                if validation_result and not validation_result.get("valid", True):
                    raise ValueError(f"plugin rejected account context for {normalized_plugin_id}/{record.account_id}")
            if hasattr(plugin, "activate_account"):
                plugin_result = dict(plugin.activate_account(runtime_config) or {})

        pointer = self.repository.set_active(normalized_plugin_id, record.account_id)
        summary = build_active_account_summary(self._get_record(normalized_plugin_id, record.account_id), pointer)
        if validation_result:
            summary["validation"] = validation_result
        if plugin_result:
            summary["plugin_result"] = plugin_result
        return summary

    def get_active_account_summary(self, plugin_id: str) -> dict[str, Any]:
        normalized_plugin_id = validate_plugin_id(plugin_id)
        pointer = self.repository.get_active(normalized_plugin_id)
        if pointer is None:
            return {"active": False, "plugin_id": normalized_plugin_id}

        record = self.repository.get(normalized_plugin_id, pointer.account_id)
        if record is None:
            self.repository.clear_active(normalized_plugin_id)
            return {"active": False, "plugin_id": normalized_plugin_id}
        return build_active_account_summary(record, pointer)

    def update_session_summary(
        self,
        plugin_id: str,
        account_id: str,
        session_summary: Mapping[str, Any] | None = None,
        *,
        plugin: Any | None = None,
    ) -> dict[str, Any]:
        record = self._get_record(plugin_id, account_id)

        raw_summary: Mapping[str, Any] | None = session_summary
        if raw_summary is None and plugin is not None and hasattr(plugin, "get_session_state"):
            result = plugin.get_session_state()
            raw_summary = extract_session_summary(result if isinstance(result, Mapping) else {})

        normalized_summary = validate_json_mapping(raw_summary, "session_summary")
        updated_record = replace(
            record,
            session_summary=normalized_summary,
            updated_at=utc_now_iso(),
        )
        self.repository.upsert(updated_record)
        return updated_record.to_dict()

    def delete_account(self, plugin_id: str, account_id: str) -> dict[str, Any]:
        normalized_plugin_id = validate_plugin_id(plugin_id)
        normalized_account_id = validate_account_id(account_id)
        records = self._list_records_by_plugin(normalized_plugin_id)
        remaining = [record for record in records if record.account_id != normalized_account_id]
        if len(remaining) == len(records):
            raise KeyError(f"unknown account: {normalized_plugin_id}/{normalized_account_id}")

        remaining = self._ensure_single_default(remaining)
        self.repository.replace_plugin_accounts(normalized_plugin_id, remaining)

        active_pointer = self.repository.get_active(normalized_plugin_id)
        if active_pointer is not None and active_pointer.account_id == normalized_account_id:
            if remaining:
                self.repository.set_active(normalized_plugin_id, remaining[0].account_id)
            else:
                self.repository.clear_active(normalized_plugin_id)

        return {
            "plugin_id": normalized_plugin_id,
            "account_id": normalized_account_id,
            "deleted": True,
            "remaining_accounts": self.list_accounts_by_plugin(normalized_plugin_id),
        }

    def set_default_account(self, plugin_id: str, account_id: str) -> dict[str, Any]:
        normalized_plugin_id = validate_plugin_id(plugin_id)
        normalized_account_id = validate_account_id(account_id)
        records = self._list_records_by_plugin(normalized_plugin_id)
        if not any(record.account_id == normalized_account_id for record in records):
            raise KeyError(f"unknown account: {normalized_plugin_id}/{normalized_account_id}")

        normalized_records = self._ensure_single_default(records, preferred_account_id=normalized_account_id)
        self.repository.replace_plugin_accounts(normalized_plugin_id, normalized_records)
        return self.get_account(normalized_plugin_id, normalized_account_id)
