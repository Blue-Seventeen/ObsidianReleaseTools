"""Tests for quota management models."""

import pytest
from datetime import datetime, timezone, timedelta

from src.main.quota.models import (
    QuotaType,
    QuotaStatus,
    SubscriptionStatus,
    ConsumeType,
    AlertType,
    AlertSeverity,
    TransactionAction,
    PaymentStatus,
    QuotaGroup,
    Subscription,
    QuotaUsage,
    QuotaGroupAccountRelation,
    QuotaAlert,
    QuotaTransaction,
    utc_now_iso,
)


class TestQuotaModels:
    """Test quota management models."""

    def test_quota_group_creation(self):
        """Test quota group model creation."""
        group = QuotaGroup(
            group_id="test_quota_group",
            group_name="Test Group",
            group_desc="Test Description",
            quota_type=QuotaType.TIME,
            status=QuotaStatus.ACTIVE,
            daily_limit=10,
            weekly_limit=50,
            monthly_limit=200,
        )

        assert group.group_id == "test_quota_group"
        assert group.group_name == "Test Group"
        assert group.quota_type == QuotaType.TIME
        assert group.status == QuotaStatus.ACTIVE
        assert group.daily_limit == 10
        assert group.weekly_limit == 50
        assert group.monthly_limit == 200

    def test_quota_group_to_dict(self):
        """Test quota group serialization."""
        group = QuotaGroup(
            group_id="test_quota_group",
            group_name="Test Group",
            quota_type=QuotaType.TIME,
        )

        group_dict = group.to_dict()

        assert group_dict["group_id"] == "test_quota_group"
        assert group_dict["group_name"] == "Test Group"
        assert group_dict["quota_type"] == "time"
        assert group_dict["status"] == "active"

    def test_quota_group_from_dict(self):
        """Test quota group deserialization."""
        data = {
            "group_id": "test_quota_group",
            "group_name": "Test Group",
            "quota_type": "time",
            "status": "active",
            "daily_limit": 10,
        }

        group = QuotaGroup.from_dict(data)

        assert group.group_id == "test_quota_group"
        assert group.group_name == "Test Group"
        assert group.quota_type == QuotaType.TIME
        assert group.daily_limit == 10

    def test_subscription_creation(self):
        """Test subscription model creation."""
        subscription = Subscription(
            subscription_id="test_subscription",
            plan_code="time_30",
            subscription_name="30 Day Time Card",
            quota_type=QuotaType.TIME,
            status=SubscriptionStatus.ACTIVE,
            total_quota=30,
            used_quota=5,
        )

        assert subscription.subscription_id == "test_subscription"
        assert subscription.plan_code == "time_30"
        assert subscription.quota_type == QuotaType.TIME
        assert subscription.total_quota == 30
        assert subscription.used_quota == 5

    def test_subscription_to_dict(self):
        """Test subscription serialization."""
        subscription = Subscription(
            subscription_id="test_subscription",
            plan_code="balance_100",
            subscription_name="100 Article Balance",
            quota_type=QuotaType.BALANCE,
            total_quota=100,
            used_quota=20,
        )

        sub_dict = subscription.to_dict()

        assert sub_dict["subscription_id"] == "test_subscription"
        assert sub_dict["quota_type"] == "balance"
        assert sub_dict["total_quota"] == 100
        assert sub_dict["used_quota"] == 20
        assert sub_dict["remaining_quota"] == 80

    def test_quota_usage_creation(self):
        """Test quota usage model creation."""
        usage = QuotaUsage(
            usage_id="test_usage",
            group_id="test_group",
            subscription_id="test_subscription",
            account_id="test_account",
            target_type="publish_task",
            target_id="task_123",
            consume_type=ConsumeType.CONSUME,
            amount=1,
            balance_after=99,
            remark="Test publish",
        )

        assert usage.usage_id == "test_usage"
        assert usage.group_id == "test_group"
        assert usage.consume_type == ConsumeType.CONSUME
        assert usage.amount == 1
        assert usage.balance_after == 99

    def test_quota_group_account_relation(self):
        """Test quota group account relation model."""
        relation = QuotaGroupAccountRelation(
            rel_id="test_rel",
            group_id="test_group",
            account_id="test_account",
            priority_order=1,
            bind_mode="primary",
            is_enabled=True,
        )

        assert relation.rel_id == "test_rel"
        assert relation.group_id == "test_group"
        assert relation.account_id == "test_account"
        assert relation.bind_mode == "primary"
        assert relation.is_enabled is True

    def test_quota_alert(self):
        """Test quota alert model."""
        alert = QuotaAlert(
            alert_id="test_alert",
            group_id="test_group",
            subscription_id="test_subscription",
            alert_type=AlertType.BALANCE_LOW,
            severity=AlertSeverity.WARNING,
            threshold_value=20.0,
            current_value=15.0,
            is_resolved=False,
        )

        assert alert.alert_id == "test_alert"
        assert alert.alert_type == AlertType.BALANCE_LOW
        assert alert.severity == AlertSeverity.WARNING
        assert alert.threshold_value == 20.0
        assert alert.current_value == 15.0
        assert alert.is_resolved is False

    def test_quota_transaction(self):
        """Test quota transaction model."""
        transaction = QuotaTransaction(
            transaction_id="test_transaction",
            group_id="test_group",
            subscription_id="test_subscription",
            action_type=TransactionAction.RECHARGE,
            plan_code="balance_100",
            quantity=100,
            amount=19.9,
            currency="CNY",
            payment_status=PaymentStatus.PAID,
        )

        assert transaction.transaction_id == "test_transaction"
        assert transaction.action_type == TransactionAction.RECHARGE
        assert transaction.quantity == 100
        assert transaction.amount == 19.9
        assert transaction.currency == "CNY"
        assert transaction.payment_status == PaymentStatus.PAID

    def test_quota_types_enum(self):
        """Test quota type enum values."""
        assert QuotaType.TIME.value == "time"
        assert QuotaType.BALANCE.value == "balance"

    def test_quota_status_enum(self):
        """Test quota status enum values."""
        assert QuotaStatus.ACTIVE.value == "active"
        assert QuotaStatus.WARNING.value == "warning"
        assert QuotaStatus.EXPIRING.value == "expiring"
        assert QuotaStatus.DISABLED.value == "disabled"

    def test_utc_now_iso(self):
        """Test UTC timestamp generation."""
        timestamp = utc_now_iso()
        assert isinstance(timestamp, str)
        assert len(timestamp) > 0

        # Verify it's a valid ISO timestamp
        datetime.fromisoformat(timestamp)


if __name__ == "__main__":
    pytest.main([__file__])