"""Accounts migration from legacy JSON to privacy database."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import json
import hashlib

from src.main.accounts.repository import AccountRepository
from src.main.config.schema import get_resource_root
from src.main.infra.db import SQLiteDatabase
from src.main.migration.base import (
    BaseMigrator,
    MigrationResult,
    MigrationContext,
)


@dataclass
class AccountMigrationStats:
    """Statistics for account migration."""
    total_accounts: int = 0
    migrated_accounts: int = 0
    failed_accounts: int = 0
    plugins_processed: int = 0
    accounts_by_plugin: dict[str, int] = field(default_factory=dict)
    default_account_normalizations: list[dict[str, Any]] = field(default_factory=list)
    unhandled_fields: set[str] = field(default_factory=set)
    credential_classifications: dict[str, Any] = field(default_factory=dict)


@dataclass
class ActiveAccountPointer:
    """Legacy active account pointer."""
    plugin_id: str
    account_id: str
    activated_at: str

    @classmethod
    def from_mapping(cls, payload: dict[str, Any]) -> "ActiveAccountPointer":
        return cls(
            plugin_id=str(payload.get("plugin_id", "")),
            account_id=str(payload.get("account_id", "")),
            activated_at=str(payload.get("activated_at", datetime.now(timezone.utc).isoformat()))
        )


class AccountsMigrator(BaseMigrator):
    """Migrate accounts from legacy JSON to privacy database."""

    def __init__(self, context: MigrationContext, dry_run: bool = False) -> None:
        super().__init__(context, dry_run)
        self.stats = AccountMigrationStats()
        self.legacy_repo = AccountRepository(root_path=self.context.root_path)

    def get_name(self) -> str:
        return "AccountsMigrator"

    def migrate(self) -> MigrationResult:
        """Execute accounts migration."""
        try:
            # Load legacy data
            legacy_data = self.legacy_repo.load()

            # Process accounts
            accounts = legacy_data.get("accounts", {})
            active_accounts = legacy_data.get("active_accounts", {})

            self.stats.total_accounts = sum(
                len(plugin_accounts) for plugin_accounts in accounts.values()
            )

            # Collect all unhandled fields
            unhandled_fields = set()

            # Process each plugin's accounts
            for plugin_id, plugin_accounts in accounts.items():
                self.stats.plugins_processed += 1
                self.stats.accounts_by_plugin[plugin_id] = len(plugin_accounts)

                for account_id, account_data in plugin_accounts.items():
                    result = self._migrate_account(
                        plugin_id,
                        account_id,
                        account_data,
                        active_accounts
                    )

                    if result.success:
                        self.stats.migrated_accounts += 1
                        unhandled_fields.update(result.details.get("unhandled_fields", []))
                    else:
                        self.stats.failed_accounts += 1

            self.stats.unhandled_fields = list(unhandled_fields)

            if not self.dry_run and self.context.privacy_db:
                # Verify migration
                self._verify_migration()

            return MigrationResult(
                success=self.stats.failed_accounts == 0,
                message=f"Migrated {self.stats.migrated_accounts}/{self.stats.total_accounts} accounts",
                details=self.stats.__dict__
            )

        except Exception as e:
            return MigrationResult(
                success=False,
                message=f"Accounts migration failed: {str(e)}",
                error=str(e),
                details=self.stats.__dict__
            )

    def _migrate_account(
        self,
        plugin_id: str,
        account_id: str,
        account_data: dict[str, Any],
        active_accounts: dict[str, dict[str, Any]]
    ) -> MigrationResult:
        """Migrate a single account to privacy database."""
        try:
            if not self.context.privacy_db:
                return MigrationResult(
                    success=False,
                    message="Privacy database not initialized",
                    details={"account_id": account_id}
                )

            # Extract account fields
            config = account_data.get("config", {})
            credentials = account_data.get("credentials", {})
            session_summary = account_data.get("session_summary", {})

            # Check if this is the active account
            is_default = 0
            active_ptr = active_accounts.get(plugin_id)
            if active_ptr:
                active_account = ActiveAccountPointer.from_mapping(active_ptr)
                if active_account.account_id == account_id:
                    is_default = 1
                    self.stats.default_account_normalizations.append({
                        "plugin_id": plugin_id,
                        "account_id": account_id,
                        "reason": "legacy active pointer",
                        "is_default": True
                    })

            # Prepare account data for privacy database
            account_record = {
                "account_id": account_id,
                "plugin_id": plugin_id,
                "platform_id": self._get_platform_id(plugin_id, account_data),
                "display_name": account_data.get("display_name", account_id),
                "account_handle": config.get("account_handle") or self._find_account_handle(config),
                "author_name": config.get("author_name"),
                "primary_login_method": self._determine_primary_login_method(credentials),
                "is_default": is_default,
                "priority_code": config.get("priority_code", "normal"),
                "status": config.get("status", "offline"),
                "template_id": config.get("template_id"),
                "account_config_json": json.dumps(self._extract_account_config(config)),
                "advanced_json": json.dumps(account_data.get("advanced", {})),
                "tags_json": json.dumps(config.get("tags", [])),
                "quota_group_id": config.get("quota_group_id"),
                "last_login_at": config.get("last_login_at"),
                "last_sync_at": config.get("last_sync_at"),
                "last_publish_at": config.get("last_publish_at"),
                "created_at": account_data.get("created_at", datetime.now(timezone.utc).isoformat()),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }

            # Classify credentials
            credential_info = self._classify_credentials(credentials)
            self.stats.credential_classifications[f"{plugin_id}:{account_id}"] = credential_info

            # Insert account record
            if not self.dry_run:
                self.context.privacy_db.execute(
                    """
                    INSERT OR REPLACE INTO accounts
                    (account_id, plugin_id, platform_id, display_name, account_handle,
                     author_name, primary_login_method, is_default, priority_code,
                     status, template_id, account_config_json, advanced_json, tags_json,
                     quota_group_id, last_login_at, last_sync_at, last_publish_at,
                     created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        account_record["account_id"],
                        account_record["plugin_id"],
                        account_record["platform_id"],
                        account_record["display_name"],
                        account_record["account_handle"],
                        account_record["author_name"],
                        account_record["primary_login_method"],
                        account_record["is_default"],
                        account_record["priority_code"],
                        account_record["status"],
                        account_record["template_id"],
                        account_record["account_config_json"],
                        account_record["advanced_json"],
                        account_record["tags_json"],
                        account_record["quota_group_id"],
                        account_record["last_login_at"],
                        account_record["last_sync_at"],
                        account_record["last_publish_at"],
                        account_record["created_at"],
                        account_record["updated_at"]
                    )
                )

                # Insert login methods
                self._insert_login_methods(account_id, credentials, config)

                # Insert credentials
                self._insert_credentials(account_id, credentials)

                # Insert session
                if session_summary:
                    self._insert_session(account_id, session_summary, credentials)

            # Track unhandled fields
            unhandled_fields = self._find_unhandled_fields(account_data)

            return MigrationResult(
                success=True,
                message=f"Account {account_id} migrated successfully",
                details={
                    "account_id": account_id,
                    "plugin_id": plugin_id,
                    "is_default": bool(is_default),
                    "unhandled_fields": unhandled_fields
                }
            )

        except Exception as e:
            return MigrationResult(
                success=False,
                message=f"Account {account_id} migration failed: {str(e)}",
                error=str(e),
                details={"account_id": account_id}
            )

    def _get_platform_id(self, plugin_id: str, account_data: dict[str, Any]) -> str:
        """Extract platform ID from plugin_id or account data."""
        # Try to derive from plugin_id (e.g., "mp.weixin.qq.com" -> "weixin")
        if "weixin" in plugin_id.lower():
            return "weixin"
        elif "zhihu" in plugin_id.lower():
            return "zhihu"
        elif "juejin" in plugin_id.lower():
            return "juejin"
        elif "cnblogs" in plugin_id.lower():
            return "cnblogs"

        # Fallback to plugin_id itself
        return plugin_id

    def _find_account_handle(self, config: dict[str, Any]) -> str | None:
        """Try to find account handle from various possible fields."""
        possible_keys = ["account_handle", "username", "handle", "screen_name", "user_id"]
        for key in possible_keys:
            if key in config:
                return str(config[key])
        return None

    def _determine_primary_login_method(self, credentials: dict[str, Any]) -> str:
        """Determine primary login method from credentials."""
        if "password" in credentials:
            return "password"
        elif "access_token" in credentials or "token" in credentials:
            return "token"
        elif "oauth" in credentials:
            return "oauth"
        elif "cookie" in credentials:
            return "cookie"
        return "unknown"

    def _extract_account_config(self, config: dict[str, Any]) -> dict[str, Any]:
        """Extract non-sensitive account config fields."""
        sensitive_keys = {
            "password", "token", "secret", "key", "cookie", "session",
            "access_token", "refresh_token", "oauth", "credentials"
        }

        extracted = {}
        for key, value in config.items():
            if not any(sensitive in key.lower() for sensitive in sensitive_keys):
                extracted[key] = value

        return extracted

    def _classify_credentials(self, credentials: dict[str, Any]) -> dict[str, Any]:
        """Classify credentials by type."""
        classification = {
            "has_password": "password" in credentials,
            "has_token": any(key in credentials for key in ["token", "access_token", "refresh_token"]),
            "has_oauth": "oauth" in credentials,
            "has_cookie": "cookie" in credentials or "cookies" in credentials,
            "has_browser_state": "browser_state" in credentials,
            "classification": "unknown"
        }

        # Determine primary classification
        if classification["has_password"]:
            classification["classification"] = "password"
        elif classification["has_oauth"]:
            classification["classification"] = "oauth"
        elif classification["has_token"]:
            classification["classification"] = "token"
        elif classification["has_cookie"]:
            classification["classification"] = "cookie"

        return classification

    def _find_unhandled_fields(self, account_data: dict[str, Any]) -> list[str]:
        """Find fields that weren't handled during migration."""
        known_fields = {
            "account_id", "plugin_id", "display_name", "config", "credentials",
            "session_summary", "advanced", "created_at", "updated_at",
            "is_default", "tags"
        }

        unhandled = []
        for key in account_data.keys():
            if key not in known_fields:
                unhandled.append(key)

        return unhandled

    def _insert_login_methods(self, account_id: str, credentials: dict[str, Any], config: dict[str, Any]) -> None:
        """Insert login methods for an account."""
        login_methods = []

        if "password" in credentials:
            login_methods.append(("password", 1))

        if "oauth" in credentials or any(key in credentials for key in ["access_token", "refresh_token"]):
            login_methods.append(("oauth", 0))

        if "cookie" in credentials or "cookies" in credentials:
            login_methods.append(("cookie", 0))

        for method, is_enabled in login_methods:
            self.context.privacy_db.execute(
                """
                INSERT OR REPLACE INTO account_login_methods
                (account_id, login_method, is_enabled, sort_order, config_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    account_id,
                    method,
                    is_enabled,
                    0,
                    json.dumps({}),
                    datetime.now(timezone.utc).isoformat(),
                    datetime.now(timezone.utc).isoformat()
                )
            )

    def _insert_credentials(self, account_id: str, credentials: dict[str, Any]) -> None:
        """Insert credentials for an account."""
        # Note: In production, credentials should be encrypted
        # For now, we'll store them as-is with a note to encrypt later
        credential_id = f"{account_id}_cred_1"

        self.context.privacy_db.execute(
            """
            INSERT OR REPLACE INTO account_credentials
            (credential_id, account_id, credential_type, encrypted_payload,
             encryption_scheme, key_version, masked_summary, is_primary,
             created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                credential_id,
                account_id,
                "raw",
                json.dumps(credentials).encode('utf-8'),
                "plaintext",
                1,
                "MIGRATED_UNENCRYPTED",  # Flag for future encryption
                1,
                datetime.now(timezone.utc).isoformat(),
                datetime.now(timezone.utc).isoformat()
            )
        )

    def _insert_session(self, account_id: str, session_summary: dict[str, Any], credentials: dict[str, Any]) -> None:
        """Insert session for an account."""
        session_id = f"{account_id}_session_1"

        # Combine session_summary with browser_state from credentials
        session_data = dict(session_summary)
        if "browser_state" in credentials:
            session_data["browser_state"] = credentials["browser_state"]

        self.context.privacy_db.execute(
            """
            INSERT OR REPLACE INTO account_sessions
            (session_id, account_id, session_type, encrypted_payload,
             encryption_scheme, key_version, summary_json, status,
             created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                account_id,
                "legacy",
                json.dumps(session_data).encode('utf-8'),
                "plaintext",
                1,
                json.dumps(session_summary),
                "active",
                datetime.now(timezone.utc).isoformat(),
                datetime.now(timezone.utc).isoformat()
            )
        )

    def _verify_migration(self) -> None:
        """Verify that accounts were migrated successfully."""
        if not self.context.privacy_db:
            return

        migrated_count = self.context.privacy_db.fetch_one(
            "SELECT COUNT(*) as count FROM accounts"
        )["count"]

        if migrated_count != self.stats.migrated_accounts:
            raise ValueError(
                f"Migration verification failed: expected {self.stats.migrated_accounts} accounts, "
                f"found {migrated_count} in database"
            )

    def rollback(self) -> MigrationResult:
        """Rollback accounts migration."""
        try:
            if not self.context.privacy_db:
                return MigrationResult(
                    success=False,
                    message="Privacy database not initialized",
                    details={}
                )

            # Delete all migrated accounts
            if not self.dry_run:
                self.context.privacy_db.execute("DELETE FROM accounts")
                self.context.privacy_db.execute("DELETE FROM account_login_methods")
                self.context.privacy_db.execute("DELETE FROM account_credentials")
                self.context.privacy_db.execute("DELETE FROM account_sessions")

            return MigrationResult(
                success=True,
                message=f"Rolled back {self.stats.migrated_accounts} accounts",
                details={"rolled_back_count": self.stats.migrated_accounts}
            )

        except Exception as e:
            return MigrationResult(
                success=False,
                message=f"Accounts rollback failed: {str(e)}",
                error=str(e)
            )


__all__ = [
    "AccountMigrationStats",
    "ActiveAccountPointer",
    "AccountsMigrator",
]
