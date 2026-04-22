"""Quota repository for database operations."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from src.main.infra.db import SQLiteDatabase
from src.main.quota.models import (
    QuotaGroup,
    Subscription,
    QuotaUsage,
    QuotaGroupAccountRelation,
    QuotaAlert,
    QuotaTransaction,
    QuotaType,
    QuotaStatus,
    SubscriptionStatus,
    ConsumeType,
    AlertType,
    AlertSeverity,
    TransactionAction,
    PaymentStatus,
    utc_now_iso,
)


class QuotaRepository:
    """Repository for quota management using privacy database."""

    def __init__(self, db_path: str | Path) -> None:
        self._db = SQLiteDatabase(db_path)

    def create_quota_group(self, group: QuotaGroup) -> QuotaGroup:
        """Create a new quota group."""
        self._db.execute(
            """
            INSERT INTO quota_groups (
                group_id, name, description, subscription_id, quota_type,
                quota_limit_enabled, daily_limit, weekly_limit, monthly_limit,
                warning_threshold_percent, allocation_strategy,
                valid_from, valid_to, status, meta_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                group.group_id,
                group.group_name,
                group.group_desc,
                group.subscription_id,
                group.quota_type.value,
                1 if group.quota_limit_enabled else 0,
                group.daily_limit,
                group.weekly_limit,
                group.monthly_limit,
                80,  # default warning threshold
                "manual",
                group.created_at,
                group.expires_at,
                group.status.value,
                json.dumps(group.meta_json),
                group.created_at,
                group.updated_at,
            ),
        )
        return group

    def get_quota_group(self, group_id: str) -> QuotaGroup | None:
        """Get quota group by ID."""
        row = self._db.fetch_one(
            "SELECT * FROM quota_groups WHERE group_id = ?",
            (group_id,)
        )
        if not row:
            return None

        return QuotaGroup(
            group_id=row["group_id"],
            group_name=row["name"],
            group_desc=row.get("description", ""),
            quota_type=QuotaType(row.get("quota_type", "time")),
            subscription_id=row.get("subscription_id"),
            status=QuotaStatus(row.get("status", "active")),
            quota_limit_enabled=bool(row.get("quota_limit_enabled", 1)),
            daily_limit=row.get("daily_limit", 0),
            weekly_limit=row.get("weekly_limit", 0),
            monthly_limit=row.get("monthly_limit", 0),
            validity_mode="fixed_days",
            expires_at=row.get("valid_to"),
            meta_json=json.loads(row.get("meta_json", "{}")),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def list_quota_groups(self, status: QuotaStatus | None = None) -> list[QuotaGroup]:
        """List all quota groups, optionally filtered by status."""
        if status:
            rows = self._db.fetch_all(
                "SELECT * FROM quota_groups WHERE status = ? ORDER BY created_at DESC",
                (status.value,)
            )
        else:
            rows = self._db.fetch_all(
                "SELECT * FROM quota_groups ORDER BY created_at DESC"
            )

        return [
            QuotaGroup(
                group_id=row["group_id"],
                group_name=row["name"],
                group_desc=row.get("description", ""),
                quota_type=QuotaType(row.get("quota_type", "time")),
                subscription_id=row.get("subscription_id"),
                status=QuotaStatus(row.get("status", "active")),
                quota_limit_enabled=bool(row.get("quota_limit_enabled", 1)),
                daily_limit=row.get("daily_limit", 0),
                weekly_limit=row.get("weekly_limit", 0),
                monthly_limit=row.get("monthly_limit", 0),
                validity_mode="fixed_days",
                expires_at=row.get("valid_to"),
                meta_json=json.loads(row.get("meta_json", "{}")),
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )
            for row in rows
        ]

    def update_quota_group(self, group: QuotaGroup) -> QuotaGroup:
        """Update quota group."""
        self._db.execute(
            """
            UPDATE quota_groups SET
                name = ?, description = ?, subscription_id = ?,
                quota_limit_enabled = ?, daily_limit = ?, weekly_limit = ?,
                monthly_limit = ?, status = ?, valid_to = ?,
                meta_json = ?, updated_at = ?
            WHERE group_id = ?
            """,
            (
                group.group_name,
                group.group_desc,
                group.subscription_id,
                1 if group.quota_limit_enabled else 0,
                group.daily_limit,
                group.weekly_limit,
                group.monthly_limit,
                group.status.value,
                group.expires_at,
                json.dumps(group.meta_json),
                group.updated_at,
                group.group_id,
            ),
        )
        return group

    def delete_quota_group(self, group_id: str) -> bool:
        """Delete quota group."""
        self._db.execute("DELETE FROM quota_groups WHERE group_id = ?", (group_id,))
        return True

    def update_group_subscription(self, group_id: str, subscription_id: str, quota_type: str | None = None) -> bool:
        """Update the subscription for a quota group.

        Args:
            group_id: Group identifier
            subscription_id: New subscription ID
            quota_type: Optional quota type to update (should match subscription type)
        """
        now = utc_now_iso()
        if quota_type:
            self._db.execute(
                "UPDATE quota_groups SET subscription_id = ?, quota_type = ?, updated_at = ? WHERE group_id = ?",
                (subscription_id, quota_type, now, group_id)
            )
        else:
            self._db.execute(
                "UPDATE quota_groups SET subscription_id = ?, updated_at = ? WHERE group_id = ?",
                (subscription_id, now, group_id)
            )
        return True

    def create_subscription(self, subscription: Subscription) -> Subscription:
        """Create a new subscription."""
        self._db.execute(
            """
            INSERT INTO subscriptions (
                subscription_id, subscription_name, plan_code, provider, provider_order_id,
                owner_type, owner_id, quota_type, total_quota, used_quota,
                remaining_quota, daily_quota, period_unit, started_at, expires_at,
                auto_renew, status, is_valid, invalidated_at, meta_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                subscription.subscription_id,
                subscription.subscription_name,
                subscription.plan_code,
                "system",
                "",
                "team",
                "",
                subscription.quota_type.value,
                subscription.total_quota,
                subscription.used_quota,
                subscription.total_quota - subscription.used_quota,
                subscription.daily_quota,
                "day" if subscription.quota_type == QuotaType.TIME else "article",
                subscription.created_at,
                subscription.expires_at,
                0,
                subscription.status.value,
                1 if subscription.is_valid else 0,
                subscription.invalidated_at,
                json.dumps(subscription.meta_json),
                subscription.created_at,
                subscription.updated_at,
            ),
        )
        return subscription

    def get_subscription(self, subscription_id: str) -> Subscription | None:
        """Get subscription by ID."""
        row = self._db.fetch_one(
            "SELECT * FROM subscriptions WHERE subscription_id = ?",
            (subscription_id,)
        )
        if not row:
            return None

        return Subscription(
            subscription_id=row["subscription_id"],
            plan_code=row["plan_code"],
            subscription_name=row.get("subscription_name", row["subscription_id"]),
            quota_type=QuotaType(row["quota_type"]),
            status=SubscriptionStatus(row.get("status", "active")),
            total_quota=row.get("total_quota", 0),
            used_quota=row.get("used_quota", 0),
            daily_quota=row.get("daily_quota", 0),
            expires_at=row.get("expires_at"),
            reset_cycle="none",
            reset_at=None,
            is_valid=bool(row.get("is_valid", 1)),
            invalidated_at=row.get("invalidated_at"),
            meta_json=json.loads(row.get("meta_json", "{}")),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def list_subscriptions(self, status: SubscriptionStatus | None = None, valid_only: bool = False) -> list[Subscription]:
        """List all subscriptions.

        Args:
            status: Filter by subscription status
            valid_only: If True, only return valid subscriptions (is_valid = 1)
        """
        conditions = []
        params = []

        if status:
            conditions.append("status = ?")
            params.append(status.value)

        if valid_only:
            conditions.append("is_valid = 1")

        where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
        sql = f"SELECT * FROM subscriptions{where_clause} ORDER BY created_at DESC"

        rows = self._db.fetch_all(sql, tuple(params) if params else ())

        return [
            Subscription(
                subscription_id=row["subscription_id"],
                plan_code=row["plan_code"],
                subscription_name=row.get("subscription_name", row["subscription_id"]),
                quota_type=QuotaType(row["quota_type"]),
                status=SubscriptionStatus(row.get("status", "active")),
                total_quota=row.get("total_quota", 0),
                used_quota=row.get("used_quota", 0),
                daily_quota=row.get("daily_quota", 0),
                expires_at=row.get("expires_at"),
                reset_cycle="none",
                reset_at=None,
                is_valid=bool(row.get("is_valid", 1)),
                invalidated_at=row.get("invalidated_at"),
                meta_json=json.loads(row.get("meta_json", "{}")),
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )
            for row in rows
        ]

    def update_subscription(self, subscription: Subscription) -> Subscription:
        """Update subscription."""
        self._db.execute(
            """
            UPDATE subscriptions SET
                subscription_name = ?, plan_code = ?, total_quota = ?, used_quota = ?,
                remaining_quota = ?, daily_quota = ?, expires_at = ?, status = ?,
                is_valid = ?, invalidated_at = ?,
                meta_json = ?, updated_at = ?
            WHERE subscription_id = ?
            """,
            (
                subscription.subscription_name,
                subscription.plan_code,
                subscription.total_quota,
                subscription.used_quota,
                subscription.total_quota - subscription.used_quota,
                subscription.daily_quota,
                subscription.expires_at,
                subscription.status.value,
                1 if subscription.is_valid else 0,
                subscription.invalidated_at,
                json.dumps(subscription.meta_json),
                subscription.updated_at,
                subscription.subscription_id,
            ),
        )
        return subscription

    def add_account_to_group(
        self,
        group_id: str,
        account_id: str,
        priority_order: int = 0,
        bind_mode: str = "primary",
        is_enabled: bool = True,
    ) -> QuotaGroupAccountRelation:
        """Add account to quota group."""
        rel_id = f"rel_{uuid4().hex[:12]}"
        now = utc_now_iso()

        self._db.execute(
            """
            INSERT INTO quota_group_accounts
            (group_id, account_id, role_code, is_primary, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (group_id, account_id, bind_mode, 1 if is_enabled else 0, now)
        )

        return QuotaGroupAccountRelation(
            rel_id=rel_id,
            group_id=group_id,
            account_id=account_id,
            priority_order=priority_order,
            bind_mode=bind_mode,
            is_enabled=is_enabled,
            created_at=now,
            updated_at=now,
        )

    def list_group_accounts(self, group_id: str) -> list[QuotaGroupAccountRelation]:
        """List accounts in a quota group."""
        rows = self._db.fetch_all(
            "SELECT * FROM quota_group_accounts WHERE group_id = ?",
            (group_id,)
        )

        return [
            QuotaGroupAccountRelation(
                rel_id=row["id"],
                group_id=row["group_id"],
                account_id=row["account_id"],
                priority_order=0,
                bind_mode=row["role_code"],
                is_enabled=bool(row.get("is_primary", 1)),
                created_at=row["created_at"],
                updated_at=utc_now_iso(),
            )
            for row in rows
        ]

    def remove_account_from_group(self, group_id: str, account_id: str) -> bool:
        """Remove account from quota group."""
        self._db.execute(
            "DELETE FROM quota_group_accounts WHERE group_id = ? AND account_id = ?",
            (group_id, account_id)
        )
        return True

    def record_quota_usage(self, usage: QuotaUsage) -> QuotaUsage:
        """Record quota usage."""
        self._db.execute(
            """
            INSERT INTO quota_usage_ledgers
            (ledger_id, subscription_id, group_id, account_id,
             repo_fingerprint, task_id, record_id, usage_type, delta, balance_after,
             occurred_at, detail_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                usage.usage_id,
                usage.subscription_id,
                usage.group_id,
                usage.account_id,
                "test_repo_fingerprint",  # TODO: get from context
                usage.target_id,
                "",
                usage.consume_type.value,
                usage.amount,
                usage.balance_after,
                usage.occurred_at,
                json.dumps({"remark": usage.remark}),
            ),
        )
        return usage

    def list_quota_usage(
        self,
        group_id: str | None = None,
        account_id: str | None = None,
        limit: int = 100,
    ) -> list[QuotaUsage]:
        """List quota usage records."""
        if group_id and account_id:
            rows = self._db.fetch_all(
                """
                SELECT * FROM quota_usage_ledgers
                WHERE group_id = ? AND account_id = ?
                ORDER BY occurred_at DESC LIMIT ?
                """,
                (group_id, account_id, limit)
            )
        elif group_id:
            rows = self._db.fetch_all(
                """
                SELECT * FROM quota_usage_ledgers
                WHERE group_id = ?
                ORDER BY occurred_at DESC LIMIT ?
                """,
                (group_id, limit)
            )
        else:
            rows = self._db.fetch_all(
                """
                SELECT * FROM quota_usage_ledgers
                ORDER BY occurred_at DESC LIMIT ?
                """,
                (limit,)
            )

        return [
            QuotaUsage(
                usage_id=row["ledger_id"],
                group_id=row["group_id"],
                subscription_id=row.get("subscription_id"),
                account_id=row.get("account_id"),
                target_type="publish_task",
                target_id=row.get("task_id", ""),
                consume_type=ConsumeType(row["usage_type"]),
                amount=row["delta"],
                balance_after=row["balance_after"],
                remark=json.loads(row.get("detail_json", "{}")).get("remark", ""),
                occurred_at=row["occurred_at"],
            )
            for row in rows
        ]

    def get_usage_summary(self, group_id: str) -> dict[str, Any]:
        """Get usage summary for a quota group."""
        # Get total consumption for the group
        result = self._db.fetch_one(
            """
            SELECT
                COALESCE(SUM(CASE WHEN usage_type = 'consume' THEN delta ELSE 0 END), 0) as consumed,
                COALESCE(SUM(CASE WHEN usage_type = 'refund' THEN delta ELSE 0 END), 0) as refunded,
                COUNT(*) as total_records
            FROM quota_usage_ledgers
            WHERE group_id = ?
            """,
            (group_id,)
        )

        return {
            "total_consumed": result["consumed"] if result else 0,
            "total_refunded": result["refunded"] if result else 0,
            "net_consumption": (result["consumed"] - result["refunded"]) if result else 0,
            "total_records": result["total_records"] if result else 0,
        }

    def list_quota_usage_by_subscription(self, subscription_id: str, limit: int = 50) -> list[dict[str, Any]]:
        """List usage records for a specific subscription.

        Args:
            subscription_id: Subscription identifier
            limit: Maximum number of records to return

        Returns:
            List of usage records with detailed information.
        """
        rows = self._db.fetch_all(
            """
            SELECT * FROM quota_usage_ledgers
            WHERE subscription_id = ? AND usage_type = 'consume'
            ORDER BY occurred_at DESC LIMIT ?
            """,
            (subscription_id, limit)
        )

        records = []
        for row in rows:
            detail = json.loads(row.get("detail_json", "{}"))
            records.append({
                "id": row["ledger_id"],
                "groupId": row.get("group_id"),
                "accountId": row.get("account_id"),
                "taskId": row.get("task_id"),
                "amount": row["delta"],
                "occurredAt": row["occurred_at"],
                # Additional fields from detail_json
                "articleTitle": detail.get("article_title", "未知文章"),
                "platform": detail.get("platform", "未知平台"),
                "accountName": detail.get("account_name", "未知账号"),
                "targetUrl": detail.get("target_url", ""),
            })

        return records

    def create_alert(self, alert: QuotaAlert) -> QuotaAlert:
        """Create a quota alert."""
        self._db.execute(
            """
            INSERT INTO quota_usage_ledgers
            (ledger_id, subscription_id, group_id, account_id, repo_fingerprint, usage_type, delta, balance_after, occurred_at, detail_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                alert.alert_id,
                alert.subscription_id,
                alert.group_id,
                None,
                "test_repo_fingerprint",  # TODO: get from context
                "alert",
                0,
                0,
                alert.created_at,
                json.dumps({
                    "alert_type": alert.alert_type.value,
                    "severity": alert.severity.value,
                    "threshold": alert.threshold_value,
                    "current": alert.current_value,
                }),
            ),
        )
        return alert

    def list_alerts(self, group_id: str | None = None, resolved: bool | None = None) -> list[QuotaAlert]:
        """List quota alerts."""
        # This is a simplified implementation
        # In reality, alerts would be stored in a dedicated table
        return []

    def create_transaction(self, transaction: QuotaTransaction) -> QuotaTransaction:
        """Create a quota transaction."""
        self._db.execute(
            """
            INSERT INTO quota_usage_ledgers
            (ledger_id, subscription_id, group_id, account_id, repo_fingerprint, usage_type, delta, balance_after, occurred_at, detail_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                transaction.transaction_id,
                transaction.subscription_id,
                transaction.group_id,
                None,
                "test_repo_fingerprint",  # TODO: get from context
                f"transaction_{transaction.action_type.value}",
                transaction.quantity,
                0,
                transaction.created_at,
                json.dumps({
                    "action_type": transaction.action_type.value,
                    "plan_code": transaction.plan_code,
                    "amount": transaction.amount,
                    "payment_status": transaction.payment_status.value,
                }),
            ),
        )
        return transaction

    def list_transactions(self, group_id: str | None = None) -> list[QuotaTransaction]:
        """List quota transactions."""
        # This is a simplified implementation
        return []
