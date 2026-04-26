"""Quota service for business logic."""

from __future__ import annotations

from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

from src.main.config.schema import get_resource_root
from src.main.infra.migration import initialize_privacy_db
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
from src.main.quota.repository import QuotaRepository


class QuotaService:
    """Service for quota management operations."""

    def __init__(self, root_path: str | Path | None = None) -> None:
        if root_path is None:
            self._root_path = get_resource_root()
        else:
            candidate = Path(root_path)
            self._root_path = candidate if candidate.name == "res" else get_resource_root(candidate)
        self._db_path = self._root_path / "db" / "privacy.db"

        # Ensure database schema exists
        self._db = initialize_privacy_db(self._db_path)
        self._repository = QuotaRepository(self._db_path)

    def create_quota_group(
        self,
        group_name: str,
        group_desc: str,
        quota_type: QuotaType,
        subscription_id: str | None = None,
        daily_limit: int = 0,
        weekly_limit: int = 0,
        monthly_limit: int = 0,
        expires_after_days: int | None = None,
        meta_json: dict[str, Any] | None = None,
    ) -> QuotaGroup:
        """Create a new quota group."""
        group_id = f"quota_{uuid4().hex[:12]}"
        now = utc_now_iso()

        # Calculate expiration if days provided
        expires_at = None
        if expires_after_days:
            expiry_date = datetime.now(timezone.utc) + timedelta(days=expires_after_days)
            expires_at = expiry_date.isoformat()

        group = QuotaGroup(
            group_id=group_id,
            group_name=group_name,
            group_desc=group_desc,
            quota_type=quota_type,
            subscription_id=subscription_id,
            status=QuotaStatus.ACTIVE,
            quota_limit_enabled=True,
            daily_limit=daily_limit,
            weekly_limit=weekly_limit,
            monthly_limit=monthly_limit,
            expires_at=expires_at,
            meta_json=meta_json or {},
            created_at=now,
            updated_at=now,
        )

        return self._repository.create_quota_group(group)

    def get_quota_group(self, group_id: str) -> dict[str, Any]:
        """Get quota group details with usage summary."""
        group = self._repository.get_quota_group(group_id)
        if not group:
            raise ValueError(f"Quota group not found: {group_id}")

        group_dict = group.to_dict()

        # Add subscription name if available
        if group.subscription_id:
            subscription = self._repository.get_subscription(group.subscription_id)
            if subscription:
                group_dict["subscription_name"] = subscription.subscription_name

        # Add usage summary
        usage_summary = self._repository.get_usage_summary(group_id)
        group_dict["usage_summary"] = usage_summary

        # Add associated accounts
        accounts = self._repository.list_group_accounts(group_id)
        group_dict["accounts"] = [acc.to_dict() for acc in accounts]

        # Calculate progress percentage
        if group.quota_type == QuotaType.BALANCE:
            # For balance cards, calculate based on subscription
            if group.subscription_id:
                subscription = self._repository.get_subscription(group.subscription_id)
                if subscription:
                    total = subscription.total_quota
                    used = subscription.used_quota
                    if total > 0:
                        group_dict["progress_percent"] = int((used / total) * 100)
                        group_dict["progress_text"] = f"已用 {group_dict['progress_percent']}%"
                    else:
                        group_dict["progress_percent"] = 0
                        group_dict["progress_text"] = "已用 0%"
        else:
            # For time cards, calculate based on expiration
            if group.expires_at:
                try:
                    expiry_date = datetime.fromisoformat(group.expires_at)
                    remaining_days = (expiry_date - datetime.now(timezone.utc)).days
                    total_days = 30  # Default to 30 days for calculation
                    if total_days > 0:
                        group_dict["progress_percent"] = int(((total_days - remaining_days) / total_days) * 100)
                        group_dict["progress_text"] = f"已用 {group_dict['progress_percent']}%"
                        group_dict["remaining_days"] = max(0, remaining_days)
                except ValueError:
                    pass

        return group_dict

    def list_quota_groups(
        self,
        status: QuotaStatus | None = None,
        quota_type: QuotaType | None = None,
    ) -> list[dict[str, Any]]:
        """List quota groups with enhanced information."""
        groups = self._repository.list_quota_groups(status)

        result = []
        for group in groups:
            group_dict = group.to_dict()

            # Add subscription name if available
            if group.subscription_id:
                subscription = self._repository.get_subscription(group.subscription_id)
                if subscription:
                    group_dict["subscription_name"] = subscription.subscription_name

            # Add usage summary
            usage_summary = self._repository.get_usage_summary(group.group_id)
            group_dict["usage_summary"] = usage_summary

            # Add associated accounts
            accounts = self._repository.list_group_accounts(group.group_id)
            group_dict["accounts"] = [acc.to_dict() for acc in accounts]

            # Calculate display values
            group_dict = self._enhance_group_display(group_dict)

            result.append(group_dict)

        # Filter by quota type if specified
        if quota_type:
            result = [g for g in result if g.get("quota_type") == quota_type.value]

        return result

    def _get_today_group_published_count(self, group_id: str) -> int:
        """Get today's published count for a specific group.

        Args:
            group_id: Group identifier.

        Returns:
            Count of articles published today using this group.
        """
        today = datetime.now(timezone.utc).date()
        today_start = datetime.combine(today, datetime.min.time()).replace(tzinfo=timezone.utc)
        today_end = today_start + timedelta(days=1)

        try:
            rows = self._repository._db.fetch_all(
                """
                SELECT COALESCE(SUM(delta), 0) as total
                FROM quota_usage_ledgers
                WHERE group_id = ?
                  AND usage_type = 'consume'
                  AND occurred_at >= ?
                  AND occurred_at < ?
                """,
                (group_id, today_start.isoformat(), today_end.isoformat())
            )
            if rows:
                return rows[0].get("total", 0) or 0
        except Exception:
            pass

        return 0

    def _enhance_group_display(self, group_dict: dict[str, Any]) -> dict[str, Any]:
        """Enhance group dict with display-friendly values.

        剩余额度计算规则：
        - 时长卡：优先使用分组过期时间，否则使用关联订阅的剩余天数
        - 余额卡：优先使用分组限额，否则使用关联订阅的剩余额度

        使用进度计算规则：
        - 时长卡/余额卡：优先使用分组限额计算进度，否则使用订阅的每日限额
        """
        quota_type = group_dict.get("quota_type", "time")
        is_time = quota_type == "time"

        # 设置基础显示属性
        group_dict["quota_type_label"] = "时长卡" if is_time else "余额卡"
        group_dict["icon"] = "clock" if is_time else "document"
        group_dict["tone"] = "cyan" if is_time else "green"

        # 获取关联订阅
        subscription = None
        if group_dict.get("subscription_id"):
            subscription = self._repository.get_subscription(group_dict["subscription_id"])

        if is_time:
            # === 时长卡 ===
            # 剩余额度：优先使用分组过期时间
            if group_dict.get("expires_at"):
                try:
                    expiry_date = datetime.fromisoformat(group_dict["expires_at"])
                    remaining_days = max(0, (expiry_date - datetime.now(timezone.utc)).days)
                    if remaining_days > 0:
                        group_dict["remaining_value"] = f"{remaining_days} 天"
                        group_dict["remaining_hint"] = f"{expiry_date.strftime('%Y-%m-%d')} 到期"
                    else:
                        group_dict["remaining_value"] = "已过期"
                        group_dict["remaining_hint"] = "配额已过期"
                except ValueError:
                    group_dict["remaining_value"] = "--"
                    group_dict["remaining_hint"] = "无法解析到期时间"
            elif subscription and subscription.expires_at:
                # 使用订阅的剩余天数
                try:
                    expiry_date = datetime.fromisoformat(subscription.expires_at)
                    remaining_days = max(0, (expiry_date - datetime.now(timezone.utc)).days)
                    if remaining_days > 0:
                        group_dict["remaining_value"] = f"{remaining_days} 天"
                        expiry_date_str = expiry_date.strftime('%Y-%m-%d')
                        group_dict["remaining_hint"] = f"{expiry_date_str} 到期"
                    else:
                        group_dict["remaining_value"] = "已过期"
                        group_dict["remaining_hint"] = "订阅已过期"
                except ValueError:
                    group_dict["remaining_value"] = "--"
                    group_dict["remaining_hint"] = "无法解析订阅到期时间"
            else:
                group_dict["remaining_value"] = "--"
                group_dict["remaining_hint"] = "无过期信息"

            # 使用进度：优先使用分组限额
            daily_limit = group_dict.get("daily_limit", 0)
            if daily_limit > 0:
                # 使用分组限额计算进度
                today_published = self._get_today_group_published_count(group_dict.get("group_id", ""))
                progress = min(100, int((today_published / daily_limit) * 100)) if daily_limit > 0 else 0
                group_dict["progress_percent"] = progress
                group_dict["progress_text"] = f"已用 {progress}%"
            elif subscription:
                # 使用订阅的每日限额计算进度
                today_published = self._get_today_published_count([subscription.subscription_id])
                sub_daily_limit = subscription.daily_quota if subscription.daily_quota > 0 else 0
                progress = min(100, int((today_published / sub_daily_limit) * 100)) if sub_daily_limit > 0 else 0
                group_dict["progress_percent"] = progress
                group_dict["progress_text"] = f"已用 {progress}%"
            else:
                group_dict["progress_percent"] = 0
                group_dict["progress_text"] = "已用 0%"

        else:
            # === 余额卡 ===
            # 剩余额度：优先使用分组限额
            daily_limit = group_dict.get("daily_limit", 0)
            if daily_limit > 0:
                group_dict["remaining_value"] = f"{daily_limit} 篇"
                group_dict["remaining_hint"] = f"每日限额 {daily_limit} 篇"
            elif subscription:
                # 使用订阅的剩余额度
                remaining = subscription.total_quota - subscription.used_quota
                group_dict["remaining_value"] = f"{remaining} 篇"
                group_dict["remaining_hint"] = f"剩余 {remaining} 篇"
                group_dict["total_quota"] = subscription.total_quota
                group_dict["used_quota"] = subscription.used_quota
            else:
                group_dict["remaining_value"] = "-- 篇"
                group_dict["remaining_hint"] = "无额度信息"

            # 使用进度：优先使用分组限额
            if daily_limit > 0:
                # 使用分组限额计算进度
                today_published = self._get_today_group_published_count(group_dict.get("group_id", ""))
                progress = min(100, int((today_published / daily_limit) * 100)) if daily_limit > 0 else 0
                group_dict["progress_percent"] = progress
                group_dict["progress_text"] = f"已用 {progress}%"
            elif subscription:
                # 使用订阅的每日限额计算进度
                today_published = self._get_today_published_count([subscription.subscription_id])
                sub_daily_limit = subscription.daily_quota if subscription.daily_quota > 0 else 0
                progress = min(100, int((today_published / sub_daily_limit) * 100)) if sub_daily_limit > 0 else 0
                group_dict["progress_percent"] = progress
                group_dict["progress_text"] = f"已用 {progress}%"
            else:
                group_dict["progress_percent"] = 0
                group_dict["progress_text"] = "已用 0%"

        # Determine status tone
        status = group_dict.get("status", "active")
        if status == "active":
            group_dict["status_tone"] = "green"
        elif status == "warning":
            group_dict["status_tone"] = "yellow"
        elif status == "expiring":
            group_dict["status_tone"] = "yellow"
        else:
            group_dict["status_tone"] = "gray"

        return group_dict

    def create_subscription(
        self,
        plan_code: str,
        subscription_name: str,
        quota_type: QuotaType,
        total_quota: int,
        daily_quota: int = 0,
        valid_days: int | None = None,
        meta_json: dict[str, Any] | None = None,
    ) -> Subscription:
        """Create a new subscription."""
        subscription_id = f"sub_{uuid4().hex[:12]}"
        now = utc_now_iso()

        # Calculate expiration
        expires_at = None
        if valid_days and quota_type == QuotaType.TIME:
            expiry_date = datetime.now(timezone.utc) + timedelta(days=valid_days)
            expires_at = expiry_date.isoformat()

        subscription = Subscription(
            subscription_id=subscription_id,
            plan_code=plan_code,
            subscription_name=subscription_name,
            quota_type=quota_type,
            status=SubscriptionStatus.ACTIVE,
            total_quota=total_quota,
            used_quota=0,
            daily_quota=daily_quota,
            expires_at=expires_at,
            meta_json=meta_json or {},
            created_at=now,
            updated_at=now,
        )

        return self._repository.create_subscription(subscription)

    def get_subscription(self, subscription_id: str) -> dict[str, Any]:
        """Get subscription details."""
        subscription = self._repository.get_subscription(subscription_id)
        if not subscription:
            raise ValueError(f"Subscription not found: {subscription_id}")
        return subscription.to_dict()

    def list_subscriptions(self, status: SubscriptionStatus | None = None) -> list[dict[str, Any]]:
        """List subscriptions with enhanced information."""
        subscriptions = self._repository.list_subscriptions(status)

        result = []
        for subscription in subscriptions:
            sub_dict = subscription.to_dict()

            # Add display enhancements
            if subscription.quota_type == QuotaType.TIME:
                sub_dict["type_label"] = "时长卡"
                sub_dict["tone"] = "cyan"

                # 时长卡显示剩余天数
                if subscription.expires_at:
                    try:
                        expiry_date = datetime.fromisoformat(subscription.expires_at)
                        remaining_days = max(0, (expiry_date - datetime.now(timezone.utc)).days)
                        sub_dict["remaining_value"] = remaining_days
                        sub_dict["remaining_label"] = "剩余天数"
                    except ValueError:
                        sub_dict["remaining_value"] = 0
                        sub_dict["remaining_label"] = "剩余天数"
                else:
                    sub_dict["remaining_value"] = "--"
                    sub_dict["remaining_label"] = "剩余天数"

                # 时长卡每日限额：总篇数 / 30天
                daily_limit = subscription.daily_quota if subscription.daily_quota > 0 else 0
                sub_dict["daily_limit"] = daily_limit

                # 获取今日已发布篇数
                today_used = self._get_today_published_count([subscription.subscription_id])
                sub_dict["today_used"] = today_used

                # 时长卡今日进度
                if daily_limit > 0:
                    today_percent = min(100, int((today_used / daily_limit) * 100))
                    sub_dict["progress_percent"] = today_percent
                    sub_dict["progress_left_text"] = f"{today_percent}% 已用"
                    sub_dict["progress_right_text"] = f"{daily_limit - today_used} 篇剩余"
                else:
                    sub_dict["progress_percent"] = 0
                    sub_dict["progress_left_text"] = "0% 已用"
                    sub_dict["progress_right_text"] = "无限"
            else:
                sub_dict["type_label"] = "余额卡"
                sub_dict["tone"] = "green"
                remaining = subscription.total_quota - subscription.used_quota
                sub_dict["remaining_value"] = remaining
                sub_dict["remaining_label"] = "剩余篇数"

                # 余额卡进度：基于已用篇数计算
                if subscription.total_quota > 0:
                    progress = int((subscription.used_quota / subscription.total_quota) * 100)
                    sub_dict["progress_percent"] = progress
                    sub_dict["progress_left_text"] = f"{progress}% 已用"
                    sub_dict["progress_right_text"] = f"{remaining} 篇剩余"
                else:
                    sub_dict["progress_percent"] = 0
                    sub_dict["progress_left_text"] = "0% 已用"
                    sub_dict["progress_right_text"] = "无限"

            result.append(sub_dict)

        return result

    def consume_quota(
        self,
        group_id: str,
        account_id: str,
        target_type: str,
        target_id: str,
        amount: int = 1,
        remark: str = "",
    ) -> QuotaUsage:
        """Consume quota for a publish operation."""
        group = self._repository.get_quota_group(group_id)
        if not group:
            raise ValueError(f"Quota group not found: {group_id}")

        # Check if quota is available
        if group.quota_limit_enabled:
            if group.daily_limit > 0:
                # Check daily consumption
                daily_consumed = self._get_period_consumption(group_id, "daily")
                if daily_consumed + amount > group.daily_limit:
                    raise ValueError(f"Daily quota limit exceeded: {daily_consumed + amount}/{group.daily_limit}")

        # Get subscription if available
        subscription = None
        if group.subscription_id:
            subscription = self._repository.get_subscription(group.subscription_id)
            if subscription and subscription.quota_type == QuotaType.BALANCE:
                available = subscription.total_quota - subscription.used_quota
                if available < amount:
                    raise ValueError(f"Insufficient balance: {available}/{subscription.total_quota}")

        # Record usage
        usage_id = f"usage_{uuid4().hex[:12]}"
        now = utc_now_iso()

        usage = QuotaUsage(
            usage_id=usage_id,
            group_id=group_id,
            subscription_id=group.subscription_id,
            account_id=account_id,
            target_type=target_type,
            target_id=target_id,
            consume_type=ConsumeType.CONSUME,
            amount=amount,
            balance_after=0,  # Will be calculated
            remark=remark,
            occurred_at=now,
        )

        # Update subscription if balance card
        if subscription and subscription.quota_type == QuotaType.BALANCE:
            subscription.used_quota += amount
            self._repository.update_subscription(subscription)
            usage.balance_after = subscription.total_quota - subscription.used_quota

        self._repository.record_quota_usage(usage)

        # Check for alerts
        self._check_and_create_alerts(group_id)

        return usage

    def _get_period_consumption(self, group_id: str, period: str) -> int:
        """Get consumption for a specific period."""
        # This is a simplified implementation
        # In reality, you'd filter by date range
        try:
            usage_summary = self._repository.get_usage_summary(group_id)
            return usage_summary.get("net_consumption", 0)
        except Exception:
            return 0

    def _check_and_create_alerts(self, group_id: str) -> None:
        """Check quota usage and create alerts if necessary."""
        group = self._repository.get_quota_group(group_id)
        if not group:
            return

        # Check expiration for time cards
        if group.quota_type == QuotaType.TIME and group.expires_at:
            try:
                expiry_date = datetime.fromisoformat(group.expires_at)
                remaining_days = (expiry_date - datetime.now(timezone.utc)).days

                if remaining_days <= 7:
                    alert_id = f"alert_{uuid4().hex[:12]}"
                    alert = QuotaAlert(
                        alert_id=alert_id,
                        group_id=group_id,
                        subscription_id=group.subscription_id,
                        alert_type=AlertType.EXPIRY_DAYS_LOW,
                        severity=AlertSeverity.WARNING,
                        threshold_value=7.0,
                        current_value=float(remaining_days),
                        is_resolved=False,
                    )
                    self._repository.create_alert(alert)
            except ValueError:
                pass

        # Check balance for balance cards
        if group.subscription_id:
            subscription = self._repository.get_subscription(group.subscription_id)
            if subscription and subscription.quota_type == QuotaType.BALANCE:
                remaining = subscription.total_quota - subscription.used_quota
                threshold = int(subscription.total_quota * 0.2)  # 20% threshold

                if remaining <= threshold:
                    alert_id = f"alert_{uuid4().hex[:12]}"
                    alert = QuotaAlert(
                        alert_id=alert_id,
                        group_id=group_id,
                        subscription_id=group.subscription_id,
                        alert_type=AlertType.BALANCE_LOW,
                        severity=AlertSeverity.WARNING,
                        threshold_value=float(threshold),
                        current_value=float(remaining),
                        is_resolved=False,
                    )
                    self._repository.create_alert(alert)

    def add_account_to_group(
        self,
        group_id: str,
        account_id: str,
        priority_order: int = 0,
        bind_mode: str = "primary",
    ) -> QuotaGroupAccountRelation:
        """Add account to quota group."""
        return self._repository.add_account_to_group(
            group_id,
            account_id,
            priority_order,
            bind_mode,
            is_enabled=True,
        )

    def remove_account_from_group(self, group_id: str, account_id: str) -> bool:
        """Remove account from quota group."""
        return self._repository.remove_account_from_group(group_id, account_id)

    def get_group_accounts(self, group_id: str) -> list[dict[str, Any]]:
        """Get accounts associated with a quota group."""
        relations = self._repository.list_group_accounts(group_id)
        return [rel.to_dict() for rel in relations]

    def get_usage_history(
        self,
        group_id: str | None = None,
        account_id: str | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Get quota usage history."""
        usage_records = self._repository.list_quota_usage(group_id, account_id, limit)
        return [usage.to_dict() for usage in usage_records]

    def renew_subscription(
        self,
        group_id: str,
        option_id: str,
        days: int,
        amount: float,
    ) -> QuotaTransaction:
        """Renew a subscription (time card)."""
        group = self._repository.get_quota_group(group_id)
        if not group:
            raise ValueError(f"Quota group not found: {group_id}")

        transaction_id = f"txn_{uuid4().hex[:12]}"
        now = utc_now_iso()

        transaction = QuotaTransaction(
            transaction_id=transaction_id,
            group_id=group_id,
            subscription_id=group.subscription_id,
            action_type=TransactionAction.RENEW,
            plan_code=option_id,
            quantity=days,
            amount=amount,
            currency="CNY",
            payment_status=PaymentStatus.MOCK_SUCCESS,
            payload_json={"days": days, "option_id": option_id},
            created_at=now,
            updated_at=now,
        )

        # Update expiration
        if group.expires_at:
            try:
                current_expiry = datetime.fromisoformat(group.expires_at)
                new_expiry = max(current_expiry, datetime.now(timezone.utc)) + timedelta(days=days)
                group.expires_at = new_expiry.isoformat()
                self._repository.update_quota_group(group)
            except ValueError:
                # If current expiry is invalid, set from now
                new_expiry = datetime.now(timezone.utc) + timedelta(days=days)
                group.expires_at = new_expiry.isoformat()
                self._repository.update_quota_group(group)

        self._repository.create_transaction(transaction)
        return transaction

    def recharge_subscription(
        self,
        group_id: str,
        option_id: str,
        articles: int,
        amount: float,
    ) -> QuotaTransaction:
        """Recharge a subscription (balance card)."""
        group = self._repository.get_quota_group(group_id)
        if not group:
            raise ValueError(f"Quota group not found: {group_id}")

        if not group.subscription_id:
            raise ValueError(f"Group has no subscription: {group_id}")

        subscription = self._repository.get_subscription(group.subscription_id)
        if not subscription:
            raise ValueError(f"Subscription not found: {group.subscription_id}")

        transaction_id = f"txn_{uuid4().hex[:12]}"
        now = utc_now_iso()

        transaction = QuotaTransaction(
            transaction_id=transaction_id,
            group_id=group_id,
            subscription_id=group.subscription_id,
            action_type=TransactionAction.RECHARGE,
            plan_code=option_id,
            quantity=articles,
            amount=amount,
            currency="CNY",
            payment_status=PaymentStatus.MOCK_SUCCESS,
            payload_json={"articles": articles, "option_id": option_id},
            created_at=now,
            updated_at=now,
        )

        # Update subscription quota
        subscription.total_quota += articles
        self._repository.update_subscription(subscription)

        self._repository.create_transaction(transaction)
        return transaction

    def _get_today_published_count(self, subscription_ids: list[str]) -> int:
        """Get today's published count for given subscriptions.

        Args:
            subscription_ids: List of subscription IDs to query.

        Returns:
            Total count of articles published today.
        """
        if not subscription_ids:
            return 0

        # Get today's date range in UTC
        today = datetime.now(timezone.utc).date()
        today_start = datetime.combine(today, datetime.min.time()).replace(tzinfo=timezone.utc)
        today_end = today_start + timedelta(days=1)

        # Query today's consumption records
        total_count = 0
        for sub_id in subscription_ids:
            try:
                rows = self._repository._db.fetch_all(
                    """
                    SELECT COALESCE(SUM(delta), 0) as total
                    FROM quota_usage_ledgers
                    WHERE subscription_id = ?
                      AND usage_type = 'consume'
                      AND occurred_at >= ?
                      AND occurred_at < ?
                    """,
                    (sub_id, today_start.isoformat(), today_end.isoformat())
                )
                if rows:
                    total_count += rows[0].get("total", 0) or 0
            except Exception:
                pass

        return total_count

    def get_overview_statistics(self) -> dict[str, Any]:
        """Get overview statistics for quota management.

        Only counts valid subscriptions (is_valid=True).
        """
        groups = self._repository.list_quota_groups()
        # Only get valid subscriptions for display
        subscriptions = self._repository.list_subscriptions(valid_only=True)

        # Separate by type and count valid ones
        time_groups = sum(1 for g in groups if g.quota_type == QuotaType.TIME)
        balance_groups = sum(1 for g in groups if g.quota_type == QuotaType.BALANCE)

        # Time card statistics
        time_subs = [s for s in subscriptions if s.quota_type == QuotaType.TIME and s.is_valid]
        total_time_days = 0
        max_time_remaining = 0  # 最长剩余天数
        total_time_articles = 0  # 时长卡总篇数
        total_time_used = 0  # 时长卡已用篇数

        for sub in time_subs:
            if sub.expires_at:
                try:
                    expiry_date = datetime.fromisoformat(sub.expires_at)
                    remaining_days = (expiry_date - datetime.now(timezone.utc)).days
                    remaining_days = max(0, remaining_days)
                    total_time_days += remaining_days
                    # 更新最长剩余天数
                    if remaining_days > max_time_remaining:
                        max_time_remaining = remaining_days
                except ValueError:
                    pass
            # 累计篇数
            total_time_articles += sub.total_quota
            total_time_used += sub.used_quota

        time_card_count = len(time_subs)
        avg_time_remaining = total_time_days // time_card_count if time_card_count > 0 else 0

        # 计算时长卡每日可发布篇数总和
        # 每张卡每日限额 = 总篇数 / 30天
        total_daily_limit = 0
        for sub in time_subs:
            daily_limit = sub.daily_quota if sub.daily_quota > 0 else 0
            total_daily_limit += daily_limit

        # 获取今日已发布篇数（时长卡）
        today_published = self._get_today_published_count([s.subscription_id for s in time_subs])

        # Balance card statistics
        balance_subs = [s for s in subscriptions if s.quota_type == QuotaType.BALANCE and s.is_valid]
        total_balance_articles = 0
        total_balance_used = 0

        for sub in balance_subs:
            remaining = sub.total_quota - sub.used_quota
            total_balance_articles += remaining
            total_balance_used += sub.used_quota

        balance_card_count = len(balance_subs)
        avg_balance_remaining = total_balance_articles // balance_card_count if balance_card_count > 0 else 0

        # Calculate used percentage for balance cards
        total_balance = total_balance_articles + total_balance_used
        balance_used_percent = int((total_balance_used / total_balance) * 100) if total_balance > 0 else 0

        # Calculate time card daily usage percentage
        if total_daily_limit > 0:
            time_used_percent = min(100, int((today_published / total_daily_limit) * 100))
        else:
            time_used_percent = 0

        # Count alerts
        alert_count = 0

        return {
            "total_groups": len(groups),
            "time_groups": time_groups,
            "balance_groups": balance_groups,
            # Time card stats
            "time_card_count": time_card_count,
            "total_time_days": total_time_days,
            "max_time_remaining": max_time_remaining,  # 最长剩余天数
            "avg_time_remaining": avg_time_remaining,
            "total_time_articles": total_time_articles,  # 时长卡总篇数
            "total_time_used": total_time_used,  # 时长卡已用篇数
            "total_daily_limit": total_daily_limit,  # 每日可发布篇数总和
            "today_published": today_published,  # 今日已发布篇数
            "time_used_percent": min(100, time_used_percent),  # 今日使用百分比
            # Balance card stats
            "balance_card_count": balance_card_count,
            "total_balance_articles": total_balance_articles,
            "total_balance_used": total_balance_used,
            "total_balance": total_balance,
            "balance_used_percent": balance_used_percent,
            "avg_balance_remaining": avg_balance_remaining,
            # General
            "alert_count": alert_count,
            "active_subscriptions": sum(1 for s in subscriptions if s.status == SubscriptionStatus.ACTIVE),
        }

    def check_and_invalidate_subscriptions(self) -> int:
        """Check all balance subscriptions and invalidate those with exhausted balance.

        When a balance card is exhausted, it is immediately marked as invalid.
        The record is preserved in database but won't show in frontend.

        Returns the number of subscriptions invalidated.
        """
        invalidated_count = 0
        now = datetime.now(timezone.utc)

        # Get all balance subscriptions that are still valid
        all_subs = self._repository.list_subscriptions()

        for sub in all_subs:
            if sub.quota_type != QuotaType.BALANCE:
                continue
            if not sub.is_valid:
                continue

            # Check if balance is exhausted
            remaining = sub.total_quota - sub.used_quota
            if remaining <= 0:
                # Balance exhausted, mark as invalid immediately
                sub.is_valid = False
                sub.invalidated_at = utc_now_iso()
                sub.status = SubscriptionStatus.DISABLED
                sub.updated_at = utc_now_iso()
                self._repository.update_subscription(sub)
                invalidated_count += 1

        return invalidated_count

    def get_subscription_details(self, subscription_id: str) -> dict[str, Any]:
        """Get detailed subscription information including usage stats.

        Args:
            subscription_id: Subscription identifier

        Returns:
            Complete subscription details with:
            - Basic info (editable name)
            - Associated quota groups with usage stats
            - Usage records (articles, platforms, accounts, URLs)
        """
        subscription = self._repository.get_subscription(subscription_id)
        if not subscription:
            raise ValueError(f"Subscription not found: {subscription_id}")

        # Get associated quota groups
        groups = self._repository.list_quota_groups()
        associated_groups = [
            g for g in groups
            if g.subscription_id == subscription_id
        ]

        # Format groups with usage stats
        group_stats = []
        for group in associated_groups:
            usage_summary = self._repository.get_usage_summary(group.group_id)
            accounts = self._repository.list_group_accounts(group.group_id)

            group_stats.append({
                "id": group.group_id,
                "name": group.group_name,
                "description": group.group_desc,
                "quotaType": group.quota_type.value,
                "status": group.status.value,
                "accountsCount": len(accounts),
                "usedQuota": usage_summary.get("net_consumption", 0),
                "remainingQuota": subscription.total_quota - subscription.used_quota,
            })

        # Get usage records
        usage_records = self._repository.list_quota_usage_by_subscription(subscription_id, limit=50)

        return {
            "basicInfo": {
                "id": subscription.subscription_id,
                "name": subscription.subscription_name,
                "planCode": subscription.plan_code,
                "quotaType": subscription.quota_type.value,
                "totalQuota": subscription.total_quota,
                "usedQuota": subscription.used_quota,
                "remainingQuota": subscription.total_quota - subscription.used_quota,
                "isValid": subscription.is_valid,
                "createdAt": subscription.created_at,
                "expiresAt": subscription.expires_at,
            },
            "groupStats": group_stats,
            "usageRecords": usage_records,
        }

    def update_subscription_name(self, subscription_id: str, new_name: str) -> dict[str, Any]:
        """Update subscription name.

        Args:
            subscription_id: Subscription identifier
            new_name: New subscription name

        Returns:
            Updated subscription info.
        """
        subscription = self._repository.get_subscription(subscription_id)
        if not subscription:
            raise ValueError(f"Subscription not found: {subscription_id}")

        subscription.subscription_name = new_name
        subscription.updated_at = utc_now_iso()
        self._repository.update_subscription(subscription)

        return subscription.to_dict()
