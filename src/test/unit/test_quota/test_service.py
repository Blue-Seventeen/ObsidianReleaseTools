"""Tests for quota service."""

import pytest

from src.main.quota.models import QuotaType, QuotaStatus, SubscriptionStatus


class TestQuotaService:
    """Test quota service operations."""

    def test_create_quota_group_time_card(self, quota_service):
        """Test creating a time card quota group."""
        group = quota_service.create_quota_group(
            group_name="Test Time Group",
            group_desc="Test time card description",
            quota_type=QuotaType.TIME,
            daily_limit=10,
            weekly_limit=50,
            monthly_limit=200,
            expires_after_days=30,
        )

        assert group.group_id.startswith("quota_")
        assert group.group_name == "Test Time Group"
        assert group.quota_type == QuotaType.TIME
        assert group.daily_limit == 10
        assert group.expires_at is not None

    def test_create_quota_group_balance_card(self, quota_service):
        """Test creating a balance card quota group."""
        group = quota_service.create_quota_group(
            group_name="Test Balance Group",
            group_desc="Test balance card description",
            quota_type=QuotaType.BALANCE,
            daily_limit=0,  # No limit for balance cards
        )

        assert group.quota_type == QuotaType.BALANCE
        assert group.daily_limit == 0
        assert group.expires_at is None

    def test_create_subscription(self, quota_service):
        """Test creating a subscription."""
        subscription = quota_service.create_subscription(
            plan_code="time_30",
            subscription_name="30 Day Time Card",
            quota_type=QuotaType.TIME,
            total_quota=30,
            valid_days=30,
        )

        assert subscription.subscription_id.startswith("sub_")
        assert subscription.plan_code == "time_30"
        assert subscription.quota_type == QuotaType.TIME
        assert subscription.total_quota == 30
        assert subscription.used_quota == 0
        assert subscription.expires_at is not None

    def test_create_balance_subscription(self, quota_service):
        """Test creating a balance subscription."""
        subscription = quota_service.create_subscription(
            plan_code="balance_100",
            subscription_name="100 Article Balance",
            quota_type=QuotaType.BALANCE,
            total_quota=100,
        )

        assert subscription.quota_type == QuotaType.BALANCE
        assert subscription.total_quota == 100
        assert subscription.expires_at is None  # Balance cards don't expire

    def test_get_overview_statistics(self, quota_service):
        """Test getting overview statistics."""
        # Create some test data
        group1 = quota_service.create_quota_group(
            "Time Group 1",
            "Time card group",
            QuotaType.TIME,
            expires_after_days=30,
        )

        group2 = quota_service.create_quota_group(
            "Balance Group 1",
            "Balance card group",
            QuotaType.BALANCE,
        )

        subscription1 = quota_service.create_subscription(
            "time_30",
            "30 Day Card",
            QuotaType.TIME,
            30,
            valid_days=30,
        )

        subscription2 = quota_service.create_subscription(
            "balance_100",
            "100 Article Card",
            QuotaType.BALANCE,
            100,
        )

        # Get statistics
        stats = quota_service.get_overview_statistics()

        assert stats["total_groups"] == 2
        assert stats["time_groups"] == 1
        assert stats["balance_groups"] == 1
        assert stats["active_subscriptions"] == 2

    def test_consume_quota_balance_card(self, quota_service):
        """Test consuming quota for balance card."""
        # Create a balance subscription
        subscription = quota_service.create_subscription(
            "balance_100",
            "100 Article Card",
            QuotaType.BALANCE,
            total_quota=100,
        )

        # Create a quota group with the subscription
        group = quota_service.create_quota_group(
            "Test Balance Group",
            "Test balance group",
            QuotaType.BALANCE,
            subscription_id=subscription.subscription_id,
        )

        # Consume quota
        usage = quota_service.consume_quota(
            group_id=group.group_id,
            account_id="test_account",
            target_type="publish_task",
            target_id="task_123",
            amount=1,
            remark="Test publish",
        )

        assert usage.amount == 1
        assert usage.consume_type.value == "consume"

        # Verify subscription was updated
        updated_subscription = quota_service._repository.get_subscription(subscription.subscription_id)
        assert updated_subscription.used_quota == 1

    def test_consume_quota_insufficient_balance(self, quota_service):
        """Test consuming quota with insufficient balance."""
        # Create a balance subscription with small quota
        subscription = quota_service.create_subscription(
            "balance_5",
            "5 Article Card",
            QuotaType.BALANCE,
            total_quota=5,
        )

        # Create a quota group with the subscription
        group = quota_service.create_quota_group(
            "Test Small Balance Group",
            "Test small balance group",
            QuotaType.BALANCE,
            subscription_id=subscription.subscription_id,
        )

        # Try to consume more than available
        with pytest.raises(ValueError, match="Insufficient balance"):
            quota_service.consume_quota(
                group_id=group.group_id,
                account_id="test_account",
                target_type="publish_task",
                target_id="task_123",
                amount=10,
            )

    def test_renew_subscription(self, quota_service):
        """Test renewing a time subscription."""
        # Create a time subscription
        subscription = quota_service.create_subscription(
            "time_30",
            "30 Day Card",
            QuotaType.TIME,
            total_quota=30,
            valid_days=30,
        )

        # Create a quota group with the subscription
        group = quota_service.create_quota_group(
            "Test Time Group",
            "Test time group",
            QuotaType.TIME,
            subscription_id=subscription.subscription_id,
            expires_after_days=30,
        )

        original_expiry = group.expires_at

        # Renew the subscription
        transaction = quota_service.renew_subscription(
            group_id=group.group_id,
            option_id="time_30",
            days=30,
            amount=99.9,
        )

        assert transaction.action_type.value == "renew"
        assert transaction.quantity == 30
        assert transaction.amount == 99.9

        # Verify group expiration was extended
        updated_group = quota_service._repository.get_quota_group(group.group_id)
        assert updated_group.expires_at != original_expiry

    def test_recharge_subscription(self, quota_service):
        """Test recharging a balance subscription."""
        # Create a balance subscription
        subscription = quota_service.create_subscription(
            "balance_50",
            "50 Article Card",
            QuotaType.BALANCE,
            total_quota=50,
        )

        # Create a quota group with the subscription
        group = quota_service.create_quota_group(
            "Test Balance Group",
            "Test balance group",
            QuotaType.BALANCE,
            subscription_id=subscription.subscription_id,
        )

        original_total = subscription.total_quota

        # Recharge the subscription
        transaction = quota_service.recharge_subscription(
            group_id=group.group_id,
            option_id="balance_50",
            articles=50,
            amount=19.9,
        )

        assert transaction.action_type.value == "recharge"
        assert transaction.quantity == 50
        assert transaction.amount == 19.9

        # Verify subscription quota was increased
        updated_subscription = quota_service._repository.get_subscription(subscription.subscription_id)
        assert updated_subscription.total_quota == original_total + 50

    def test_add_account_to_group(self, quota_service):
        """Test adding account to quota group."""
        group = quota_service.create_quota_group(
            "Test Group",
            "Test group",
            QuotaType.TIME,
        )

        relation = quota_service.add_account_to_group(
            group_id=group.group_id,
            account_id="test_account_123",
            priority_order=1,
            bind_mode="primary",
        )

        assert relation.group_id == group.group_id
        assert relation.account_id == "test_account_123"
        assert relation.bind_mode == "primary"
        assert relation.is_enabled is True

    def test_get_group_accounts(self, quota_service):
        """Test getting accounts in a quota group."""
        group = quota_service.create_quota_group(
            "Test Group",
            "Test group",
            QuotaType.TIME,
        )

        # Add multiple accounts
        quota_service.add_account_to_group(group.group_id, "account_1")
        quota_service.add_account_to_group(group.group_id, "account_2")
        quota_service.add_account_to_group(group.group_id, "account_3")

        # Get accounts
        accounts = quota_service.get_group_accounts(group.group_id)

        assert len(accounts) == 3
        account_ids = [acc["account_id"] for acc in accounts]
        assert "account_1" in account_ids
        assert "account_2" in account_ids
        assert "account_3" in account_ids

    def test_remove_account_from_group(self, quota_service):
        """Test removing account from quota group."""
        group = quota_service.create_quota_group(
            "Test Group",
            "Test group",
            QuotaType.TIME,
        )

        # Add account
        quota_service.add_account_to_group(group.group_id, "test_account")

        # Remove account
        result = quota_service.remove_account_from_group(group.group_id, "test_account")

        assert result is True

        # Verify account was removed
        accounts = quota_service.get_group_accounts(group.group_id)
        assert len(accounts) == 0

    def test_get_usage_history(self, quota_service):
        """Test getting quota usage history."""
        # Create a balance subscription first
        subscription = quota_service.create_subscription(
            "balance_100",
            "100 Article Card",
            QuotaType.BALANCE,
            total_quota=100,
        )

        group = quota_service.create_quota_group(
            "Test Group",
            "Test group",
            QuotaType.BALANCE,
            subscription_id=subscription.subscription_id,
        )

        # Create some usage records
        for i in range(5):
            quota_service.consume_quota(
                group_id=group.group_id,
                account_id="test_account",
                target_type="publish_task",
                target_id=f"task_{i}",
                amount=1,
                remark=f"Test publish {i}",
            )

        # Get usage history
        history = quota_service.get_usage_history(group_id=group.group_id, limit=10)

        assert len(history) == 5
        assert all("usage_id" in item for item in history)
        assert all("amount" in item for item in history)


if __name__ == "__main__":
    pytest.main([__file__])