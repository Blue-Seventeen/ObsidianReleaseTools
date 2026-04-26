"""Enhanced account service with privacy database integration."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from src.main.accounts.models import AccountRecord
from src.main.accounts.privacy_repository import AccountPrivacyRepository, PrivacyAccountRepository
from src.main.accounts.repository import AccountRepository
from src.main.accounts.service import AccountService as BaseAccountService
from src.main.config.service import ConfigService


class EnhancedAccountService(BaseAccountService):
    """Enhanced account service with privacy database support."""

    def __init__(
        self,
        repository: AccountRepository | None = None,
        config_service: ConfigService | None = None,
        privacy_repository: AccountPrivacyRepository | None = None,
        use_privacy_db: bool = True,
    ) -> None:
        if use_privacy_db and privacy_repository is None:
            privacy_repository = AccountPrivacyRepository()
        if use_privacy_db and repository is None and privacy_repository is not None:
            repository = PrivacyAccountRepository(privacy_repository=privacy_repository)
        super().__init__(repository, config_service)
        self.privacy_repository = privacy_repository or AccountPrivacyRepository()
        self.use_privacy_db = use_privacy_db

    def _get_default_record(self, plugin_id: str) -> AccountRecord | None:
        """Load default account with credentials when privacy.db is active."""

        if self.use_privacy_db:
            try:
                record = self.privacy_repository.get_default_account(plugin_id)
                if record:
                    hydrated = self.privacy_repository.get_account_with_credentials(record.plugin_id, record.account_id)
                    if hydrated:
                        return hydrated
            except Exception:
                pass
        return super()._get_default_record(plugin_id)

    def upsert_account(
        self,
        plugin_id: str,
        account_id: str,
        *,
        display_name: str | None = None,
        description: str | None = None,
        is_default: bool | None = None,
        config: Any | None = None,
        credentials: Any | None = None,
        session_summary: Any | None = None,
    ) -> dict[str, Any]:
        """Upsert account to both legacy and privacy database.

        Note: Credentials are stored ONLY in encrypted database (privacy.db),
        NOT in the JSON file for security reasons.
        """
        # First, upsert to legacy repository (JSON file without credentials)
        result = super().upsert_account(
            plugin_id,
            account_id,
            display_name=display_name,
            description=description,
            is_default=is_default,
            config=config,
            credentials=credentials,  # Will be excluded by to_dict_for_json()
            session_summary=session_summary,
        )

        # Save to privacy database with full credentials (encrypted)
        if self.use_privacy_db:
            try:
                # Get the record from JSON (without credentials)
                record = self._get_record(plugin_id, account_id)

                # Create a new record with credentials for database storage
                # (credentials are passed directly, not from JSON)
                if credentials or session_summary:
                    record = replace(
                        record,
                        credentials=dict(credentials) if credentials else record.credentials,
                        session_summary=dict(session_summary) if session_summary else record.session_summary,
                    )

                self.privacy_repository.save_account(record)
            except Exception as e:
                # Log error but don't fail the operation
                import logging
                logging.getLogger(__name__).warning(f"Failed to save to privacy database: {e}")

        # Return with credentials from database (if available)
        if self.use_privacy_db:
            try:
                return self.get_account(plugin_id, account_id)
            except Exception:
                pass

        return result

    def get_account(self, plugin_id: str, account_id: str) -> dict[str, Any]:
        """Get account from privacy database if available, fallback to legacy.

        Note: Credentials are loaded from encrypted database only,
        they are NOT stored in the JSON file for security.
        """
        if self.use_privacy_db:
            try:
                # Use get_account_with_credentials to load encrypted credentials
                record = self.privacy_repository.get_account_with_credentials(plugin_id, account_id)
                if record:
                    return self._merge_privacy_record(record).to_dict()
            except Exception:
                pass  # Fallback to legacy

        # Fallback to legacy repository (credentials will be empty from JSON)
        return super().get_account(plugin_id, account_id)

    def list_accounts_by_plugin(self, plugin_id: str) -> list[dict[str, Any]]:
        """List accounts from privacy database if available, fallback to legacy.

        Note: This returns accounts WITHOUT credentials for listing purposes.
        Use get_account() to load full credentials when needed.
        """
        if self.use_privacy_db:
            try:
                records = self.privacy_repository.list_accounts_by_plugin(plugin_id)
                if records:
                    active_pointer = self.repository.get_active(plugin_id)
                    results: list[dict[str, Any]] = []
                    for record in records:
                        merged_record = self._merge_privacy_record(record)
                        payload = merged_record.to_dict()
                        payload["active"] = (
                            active_pointer is not None
                            and active_pointer.account_id == merged_record.account_id
                        )
                        results.append(payload)
                    return results
            except Exception:
                pass  # Fallback to legacy

        # Fallback to legacy repository
        return super().list_accounts_by_plugin(plugin_id)

    def _merge_privacy_record(self, record: AccountRecord) -> AccountRecord:
        """Combine privacy DB data with legacy JSON-only fields such as description."""
        legacy_record = self.repository.get(record.plugin_id, record.account_id)
        if legacy_record is None:
            return record

        merged_config = dict(legacy_record.config)
        merged_config.update(record.config)

        merged_session_summary = dict(legacy_record.session_summary)
        merged_session_summary.update(record.session_summary)

        return replace(
            record,
            description=legacy_record.description or record.description,
            config=merged_config,
            session_summary=merged_session_summary,
            created_at=legacy_record.created_at or record.created_at,
            updated_at=record.updated_at or legacy_record.updated_at,
        )

    def delete_account(self, plugin_id: str, account_id: str) -> dict[str, Any]:
        """Delete account from both legacy and privacy database."""
        # First, delete from legacy repository
        result = super().delete_account(plugin_id, account_id)

        # Also delete from privacy database if enabled
        if self.use_privacy_db:
            try:
                self.privacy_repository.delete_account(plugin_id, account_id)
            except Exception as e:
                print(f"Warning: Failed to delete from privacy database: {e}")

        return result

    def set_default_account(self, plugin_id: str, account_id: str) -> dict[str, Any]:
        """Set default account in both legacy and privacy database."""
        # First, set in legacy repository
        result = super().set_default_account(plugin_id, account_id)

        # Also set in privacy database if enabled
        if self.use_privacy_db:
            try:
                self.privacy_repository.set_default_account(plugin_id, account_id)
            except Exception as e:
                print(f"Warning: Failed to set default in privacy database: {e}")

        return result

    def get_accounts_with_quota_info(self, plugin_id: str | None = None) -> list[dict[str, Any]]:
        """Get accounts with quota group information."""
        if plugin_id:
            accounts = self.list_accounts_by_plugin(plugin_id)
        else:
            accounts = self.list_all_accounts()

        # Enhance with quota information
        for account in accounts:
            config = account.get("config", {})
            quota_group_id = config.get("quota_group_id")

            if quota_group_id:
                try:
                    from src.main.quota.service import QuotaService
                    quota_service = QuotaService()
                    quota_group = quota_service.get_quota_group(quota_group_id)
                    account["quota_group"] = quota_group
                except Exception:
                    account["quota_group"] = None

        return accounts

    def assign_account_to_quota_group(
        self,
        plugin_id: str,
        account_id: str,
        quota_group_id: str,
    ) -> dict[str, Any]:
        """Assign account to a quota group."""
        # Get current account record
        record = self._get_record(plugin_id, account_id)

        # Update config with quota group
        config = dict(record.config)
        config["quota_group_id"] = quota_group_id

        # Update account
        return self.upsert_account(
            plugin_id,
            account_id,
            config=config,
        )

    def remove_account_from_quota_group(
        self,
        plugin_id: str,
        account_id: str,
    ) -> dict[str, Any]:
        """Remove account from quota group."""
        # Get current account record
        record = self._get_record(plugin_id, account_id)

        # Update config to remove quota group
        config = dict(record.config)
        config["quota_group_id"] = None

        # Update account
        return self.upsert_account(
            plugin_id,
            account_id,
            config=config,
        )

    def get_account_statistics(self, plugin_id: str | None = None) -> dict[str, Any]:
        """Get account statistics."""
        if plugin_id:
            accounts = self.list_accounts_by_plugin(plugin_id)
        else:
            accounts = self.list_all_accounts()

        # Calculate statistics
        total_accounts = len(accounts)
        online_accounts = sum(1 for acc in accounts if acc.get("config", {}).get("status") == "online")
        offline_accounts = sum(1 for acc in accounts if acc.get("config", {}).get("status") == "offline")
        error_accounts = sum(1 for acc in accounts if acc.get("config", {}).get("status") == "error")

        # Count by priority
        priority_counts = {}
        for acc in accounts:
            priority = acc.get("config", {}).get("priority_code", "normal")
            priority_counts[priority] = priority_counts.get(priority, 0) + 1

        # Count by quota group
        quota_group_counts = {}
        for acc in accounts:
            quota_group_id = acc.get("config", {}).get("quota_group_id")
            if quota_group_id:
                quota_group_counts[quota_group_id] = quota_group_counts.get(quota_group_id, 0) + 1

        return {
            "total_accounts": total_accounts,
            "online_accounts": online_accounts,
            "offline_accounts": offline_accounts,
            "error_accounts": error_accounts,
            "priority_counts": priority_counts,
            "quota_group_counts": quota_group_counts,
        }
