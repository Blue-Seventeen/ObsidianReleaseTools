"""Account privacy database integration."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from uuid import uuid4

from src.main.accounts.models import AccountRecord
from src.main.common.crypto import (
    ENCRYPTION_SCHEME,
    KEY_VERSION,
    decrypt_to_json,
    encrypt,
    generate_masked_summary,
    is_encrypted,
)
from src.main.infra.db import SQLiteDatabase
from src.main.config.schema import get_resource_root


class AccountPrivacyRepository:
    """Repository for account data in privacy database."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        if db_path:
            self._db = SQLiteDatabase(db_path)
        else:
            resource_root = get_resource_root()
            self._db = SQLiteDatabase(resource_root / "db" / "privacy.db")

    def save_account(self, account: AccountRecord) -> AccountRecord:
        """Save or update account in privacy database."""
        # Extract account data
        config = account.config or {}
        credentials = account.credentials or {}
        session_summary = account.session_summary or {}

        # Prepare account record for database
        account_data = {
            "account_id": account.account_id,
            "plugin_id": account.plugin_id,
            "platform_id": self._get_platform_id(account.plugin_id),
            "display_name": account.display_name,
            "account_handle": config.get("account_handle", ""),
            "author_name": config.get("author_name", ""),
            "primary_login_method": self._determine_login_method(credentials),
            "is_default": 1 if account.is_default else 0,
            "priority_code": config.get("priority_code", "normal"),
            "status": config.get("status", "offline"),
            "template_id": config.get("template_id"),
            "account_config_json": json.dumps(self._extract_account_config(config)),
            "advanced_json": json.dumps(config.get("advanced", {})),
            "tags_json": json.dumps(config.get("tags", [])),
            "quota_group_id": config.get("quota_group_id"),
            "last_login_at": config.get("last_login_at"),
            "last_sync_at": config.get("last_sync_at"),
            "last_publish_at": config.get("last_publish_at"),
            "created_at": account.created_at,
            "updated_at": account.updated_at,
        }

        # Insert or update account
        self._db.execute(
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
                account_data["account_id"],
                account_data["plugin_id"],
                account_data["platform_id"],
                account_data["display_name"],
                account_data["account_handle"],
                account_data["author_name"],
                account_data["primary_login_method"],
                account_data["is_default"],
                account_data["priority_code"],
                account_data["status"],
                account_data["template_id"],
                account_data["account_config_json"],
                account_data["advanced_json"],
                account_data["tags_json"],
                account_data["quota_group_id"],
                account_data["last_login_at"],
                account_data["last_sync_at"],
                account_data["last_publish_at"],
                account_data["created_at"],
                account_data["updated_at"],
            ),
        )

        # Save credentials if present
        if credentials:
            self._save_credentials(account.account_id, credentials)

        # Save session if present
        if session_summary:
            self._save_session(account.account_id, session_summary, credentials)

        return account

    def get_account(self, plugin_id: str, account_id: str) -> AccountRecord | None:
        """Get account from privacy database."""
        row = self._db.fetch_one(
            "SELECT * FROM accounts WHERE plugin_id = ? AND account_id = ?",
            (plugin_id, account_id)
        )

        if not row:
            return None

        # Reconstruct account record
        config = json.loads(row.get("account_config_json", "{}"))
        advanced = json.loads(row.get("advanced_json", "{}"))
        tags = json.loads(row.get("tags_json", "[]"))

        config.update(advanced)
        config["tags"] = tags
        config["priority_code"] = row.get("priority_code", "normal")
        config["status"] = row.get("status", "offline")
        config["template_id"] = row.get("template_id")
        config["quota_group_id"] = row.get("quota_group_id")
        config["last_login_at"] = row.get("last_login_at")
        config["last_sync_at"] = row.get("last_sync_at")
        config["last_publish_at"] = row.get("last_publish_at")

        return AccountRecord(
            account_id=row["account_id"],
            plugin_id=row["plugin_id"],
            display_name=row["display_name"],
            is_default=bool(row.get("is_default", 0)),
            config=config,
            credentials={},  # Credentials loaded separately
            session_summary={},  # Session loaded separately
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def list_accounts_by_plugin(self, plugin_id: str) -> list[AccountRecord]:
        """List accounts by plugin ID."""
        rows = self._db.fetch_all(
            "SELECT * FROM accounts WHERE plugin_id = ? ORDER BY is_default DESC, display_name",
            (plugin_id,)
        )

        accounts = []
        for row in rows:
            account = self.get_account(row["plugin_id"], row["account_id"])
            if account:
                accounts.append(account)

        return accounts

    def delete_account(self, plugin_id: str, account_id: str) -> bool:
        """Delete account from privacy database."""
        self._db.execute(
            "DELETE FROM accounts WHERE plugin_id = ? AND account_id = ?",
            (plugin_id, account_id)
        )
        return True

    def get_default_account(self, plugin_id: str) -> AccountRecord | None:
        """Get default account for plugin."""
        row = self._db.fetch_one(
            "SELECT * FROM accounts WHERE plugin_id = ? AND is_default = 1 LIMIT 1",
            (plugin_id,)
        )

        if not row:
            # Fallback to first account
            row = self._db.fetch_one(
                "SELECT * FROM accounts WHERE plugin_id = ? LIMIT 1",
                (plugin_id,)
            )

        if not row:
            return None

        return self.get_account(row["plugin_id"], row["account_id"])

    def set_default_account(self, plugin_id: str, account_id: str) -> bool:
        """Set default account for plugin."""
        # Clear existing default
        self._db.execute(
            "UPDATE accounts SET is_default = 0 WHERE plugin_id = ?",
            (plugin_id,)
        )

        # Set new default
        self._db.execute(
            "UPDATE accounts SET is_default = 1 WHERE plugin_id = ? AND account_id = ?",
            (plugin_id, account_id)
        )

        return True

    def _get_platform_id(self, plugin_id: str) -> str:
        """Derive platform ID from plugin ID."""
        if "weixin" in plugin_id.lower():
            return "weixin"
        elif "zhihu" in plugin_id.lower():
            return "zhihu"
        elif "juejin" in plugin_id.lower():
            return "juejin"
        elif "csdn" in plugin_id.lower():
            return "csdn"
        return plugin_id

    def _determine_login_method(self, credentials: dict) -> str:
        """Determine primary login method from credentials."""
        if "password" in credentials:
            return "password"
        elif "api_key" in credentials or "api_secret" in credentials:
            return "api_key"
        elif "access_token" in credentials or "token" in credentials:
            return "token"
        elif "oauth" in credentials:
            return "oauth"
        elif "cookie" in credentials:
            return "cookie"
        return "unknown"

    def _extract_account_config(self, config: dict) -> dict:
        """Extract non-sensitive account configuration."""
        sensitive_keys = {
            "password", "token", "secret", "key", "cookie", "session",
            "access_token", "refresh_token", "oauth", "credentials"
        }

        extracted = {}
        for key, value in config.items():
            if not any(sensitive in key.lower() for sensitive in sensitive_keys):
                extracted[key] = value

        return extracted

    def _save_credentials(self, account_id: str, credentials: dict) -> None:
        """Save credentials to privacy database with AES-256-GCM encryption."""
        # Determine credential type
        credential_type = self._determine_login_method(credentials)

        # Encrypt credentials using AES-256-GCM
        encrypted_payload = encrypt(credentials)
        credential_id = f"{account_id}_cred_{credential_type}"

        # Generate masked summary for display (shows field names only)
        masked_summary = generate_masked_summary(credentials)

        # Get current timestamp
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).isoformat()

        self._db.execute(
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
                credential_type,
                encrypted_payload.to_bytes(),
                ENCRYPTION_SCHEME,
                KEY_VERSION,
                masked_summary,
                1,
                now,
                now,
            ),
        )

    def _save_session(self, account_id: str, session_summary: dict, credentials: dict) -> None:
        """Save session to privacy database with AES-256-GCM encryption."""
        session_id = f"{account_id}_session"

        # Combine session summary with browser state if available
        session_data = dict(session_summary)
        if "browser_state" in credentials:
            session_data["browser_state"] = credentials["browser_state"]

        # Encrypt session data using AES-256-GCM
        encrypted_payload = encrypt(session_data)

        # Get current timestamp
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).isoformat()

        self._db.execute(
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
                "browser",
                encrypted_payload.to_bytes(),
                ENCRYPTION_SCHEME,
                KEY_VERSION,
                json.dumps(session_summary),
                "active",
                now,
                now,
            ),
        )

    def get_credentials(self, account_id: str) -> dict[str, Any]:
        """Get and decrypt credentials for an account.

        Args:
            account_id: Account identifier

        Returns:
            Decrypted credentials dictionary
        """
        rows = self._db.fetch_all(
            """
            SELECT *
            FROM account_credentials
            WHERE account_id = ? AND is_primary = 1
            ORDER BY updated_at ASC, credential_id ASC
            """,
            (account_id,)
        )

        if not rows:
            return {}

        merged_credentials: dict[str, Any] = {}
        for row in rows:
            encrypted_payload = row.get("encrypted_payload")
            encryption_scheme = row.get("encryption_scheme", "plaintext")

            if not encrypted_payload:
                continue

            decrypted: dict[str, Any] = {}

            # Handle legacy plaintext data
            if encryption_scheme == "plaintext":
                try:
                    decrypted = json.loads(encrypted_payload.decode("utf-8"))
                except (json.JSONDecodeError, UnicodeDecodeError):
                    continue
            elif is_encrypted(encryption_scheme):
                try:
                    decrypted = decrypt_to_json(encrypted_payload)
                except Exception:
                    continue

            if isinstance(decrypted, dict):
                merged_credentials.update(decrypted)

        return merged_credentials

    def get_session(self, account_id: str) -> dict[str, Any]:
        """Get and decrypt session data for an account.

        Args:
            account_id: Account identifier

        Returns:
            Decrypted session dictionary
        """
        row = self._db.fetch_one(
            "SELECT * FROM account_sessions WHERE account_id = ?",
            (account_id,)
        )

        if not row:
            return {}

        encrypted_payload = row.get("encrypted_payload")
        encryption_scheme = row.get("encryption_scheme", "plaintext")

        if not encrypted_payload:
            return {}

        # Handle legacy plaintext data
        if encryption_scheme == "plaintext":
            try:
                return json.loads(encrypted_payload.decode('utf-8'))
            except (json.JSONDecodeError, UnicodeDecodeError):
                return {}

        # Decrypt using AES-256-GCM
        if is_encrypted(encryption_scheme):
            try:
                return decrypt_to_json(encrypted_payload)
            except Exception:
                # Decryption failed, return empty
                return {}

        return {}

    def get_account_with_credentials(self, plugin_id: str, account_id: str) -> AccountRecord | None:
        """Get account with decrypted credentials and session.

        Args:
            plugin_id: Plugin identifier
            account_id: Account identifier

        Returns:
            AccountRecord with credentials and session populated
        """
        account = self.get_account(plugin_id, account_id)
        if not account:
            return None

        # Load decrypted credentials
        credentials = self.get_credentials(account_id)

        # Load decrypted session
        session = self.get_session(account_id)

        # Return new record with credentials populated
        from dataclasses import replace
        return replace(
            account,
            credentials=credentials,
            session_summary=session,
        )
