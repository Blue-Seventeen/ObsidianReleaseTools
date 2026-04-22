"""Quota management models."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
from enum import Enum


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class QuotaType(str, Enum):
    """Quota type enumeration."""
    TIME = "time"
    BALANCE = "balance"


class QuotaStatus(str, Enum):
    """Quota status enumeration."""
    ACTIVE = "active"
    WARNING = "warning"
    EXPIRING = "expiring"
    DISABLED = "disabled"
    EXPIRED = "expired"


class SubscriptionStatus(str, Enum):
    """Subscription status enumeration."""
    ACTIVE = "active"
    WARNING = "warning"
    EXPIRED = "expired"
    DISABLED = "disabled"


class ConsumeType(str, Enum):
    """Consume type enumeration."""
    CONSUME = "consume"
    REFUND = "refund"
    RESET = "reset"
    GRANT = "grant"
    ADJUST = "adjust"


class AlertType(str, Enum):
    """Alert type enumeration."""
    EXPIRY_DAYS_LOW = "expiry_days_low"
    BALANCE_LOW = "balance_low"
    USAGE_HIGH = "usage_high"
    USAGE_NEAR_LIMIT = "usage_near_limit"


class AlertSeverity(str, Enum):
    """Alert severity enumeration."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class TransactionAction(str, Enum):
    """Transaction action type."""
    CREATE_GROUP = "create_group"
    RENEW = "renew"
    RECHARGE = "recharge"
    ADJUST_QUOTA = "adjust_quota"
    GRANT_QUOTA = "grant_quota"


class PaymentStatus(str, Enum):
    """Payment status enumeration."""
    PENDING = "pending"
    PAID = "paid"
    FAILED = "failed"
    MOCK_SUCCESS = "mock_success"


@dataclass
class QuotaGroup:
    """Quota group model."""
    group_id: str
    group_name: str
    group_desc: str = ""
    quota_type: QuotaType = QuotaType.TIME
    subscription_id: str | None = None
    status: QuotaStatus = QuotaStatus.ACTIVE
    quota_limit_enabled: bool = True
    daily_limit: int = 0
    weekly_limit: int = 0
    monthly_limit: int = 0
    validity_mode: str = "fixed_days"
    expires_at: str | None = None
    meta_json: dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "group_id": self.group_id,
            "group_name": self.group_name,
            "group_desc": self.group_desc,
            "quota_type": self.quota_type.value,
            "subscription_id": self.subscription_id,
            "status": self.status.value,
            "quota_limit_enabled": self.quota_limit_enabled,
            "daily_limit": self.daily_limit,
            "weekly_limit": self.weekly_limit,
            "monthly_limit": self.monthly_limit,
            "validity_mode": self.validity_mode,
            "expires_at": self.expires_at,
            "meta_json": dict(self.meta_json),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "QuotaGroup":
        return cls(
            group_id=str(data.get("group_id", "")),
            group_name=str(data.get("group_name", "")),
            group_desc=str(data.get("group_desc", "")),
            quota_type=QuotaType(data.get("quota_type", "time")),
            subscription_id=data.get("subscription_id"),
            status=QuotaStatus(data.get("status", "active")),
            quota_limit_enabled=bool(data.get("quota_limit_enabled", True)),
            daily_limit=int(data.get("daily_limit", 0)),
            weekly_limit=int(data.get("weekly_limit", 0)),
            monthly_limit=int(data.get("monthly_limit", 0)),
            validity_mode=str(data.get("validity_mode", "fixed_days")),
            expires_at=data.get("expires_at"),
            meta_json=dict(data.get("meta_json", {})),
            created_at=str(data.get("created_at", utc_now_iso())),
            updated_at=str(data.get("updated_at", utc_now_iso())),
        )


@dataclass
class Subscription:
    """Subscription model."""
    subscription_id: str
    plan_code: str
    subscription_name: str
    quota_type: QuotaType
    status: SubscriptionStatus = SubscriptionStatus.ACTIVE
    total_quota: int = 0
    used_quota: int = 0
    daily_quota: int = 0  # 每日可发布篇数
    expires_at: str | None = None
    reset_cycle: str = "none"
    reset_at: str | None = None
    is_valid: bool = True
    invalidated_at: str | None = None
    meta_json: dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "subscription_id": self.subscription_id,
            "plan_code": self.plan_code,
            "subscription_name": self.subscription_name,
            "quota_type": self.quota_type.value,
            "status": self.status.value,
            "total_quota": self.total_quota,
            "used_quota": self.used_quota,
            "daily_quota": self.daily_quota,
            "remaining_quota": self.total_quota - self.used_quota,
            "expires_at": self.expires_at,
            "reset_cycle": self.reset_cycle,
            "reset_at": self.reset_at,
            "is_valid": self.is_valid,
            "invalidated_at": self.invalidated_at,
            "meta_json": dict(self.meta_json),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Subscription":
        return cls(
            subscription_id=str(data.get("subscription_id", "")),
            plan_code=str(data.get("plan_code", "")),
            subscription_name=str(data.get("subscription_name", "")),
            quota_type=QuotaType(data.get("quota_type", "time")),
            status=SubscriptionStatus(data.get("status", "active")),
            total_quota=int(data.get("total_quota", 0)),
            used_quota=int(data.get("used_quota", 0)),
            daily_quota=int(data.get("daily_quota", 0)),
            expires_at=data.get("expires_at"),
            reset_cycle=str(data.get("reset_cycle", "none")),
            reset_at=data.get("reset_at"),
            is_valid=bool(data.get("is_valid", True)),
            invalidated_at=data.get("invalidated_at"),
            meta_json=dict(data.get("meta_json", {})),
            created_at=str(data.get("created_at", utc_now_iso())),
            updated_at=str(data.get("updated_at", utc_now_iso())),
        )


@dataclass
class QuotaUsage:
    """Quota usage record model."""
    usage_id: str
    group_id: str
    subscription_id: str | None = None
    account_id: str | None = None
    target_type: str = "publish_task"
    target_id: str = ""
    consume_type: ConsumeType = ConsumeType.CONSUME
    amount: int = 0
    balance_after: int = 0
    remark: str = ""
    occurred_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "usage_id": self.usage_id,
            "group_id": self.group_id,
            "subscription_id": self.subscription_id,
            "account_id": self.account_id,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "consume_type": self.consume_type.value,
            "amount": self.amount,
            "balance_after": self.balance_after,
            "remark": self.remark,
            "occurred_at": self.occurred_at,
        }


@dataclass
class QuotaGroupAccountRelation:
    """Quota group and account relation model."""
    rel_id: str
    group_id: str
    account_id: str
    priority_order: int = 0
    bind_mode: str = "primary"
    is_enabled: bool = True
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "rel_id": self.rel_id,
            "group_id": self.group_id,
            "account_id": self.account_id,
            "priority_order": self.priority_order,
            "bind_mode": self.bind_mode,
            "is_enabled": self.is_enabled,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


@dataclass
class QuotaAlert:
    """Quota alert model."""
    alert_id: str
    group_id: str
    subscription_id: str | None = None
    alert_type: AlertType = AlertType.BALANCE_LOW
    severity: AlertSeverity = AlertSeverity.WARNING
    threshold_value: float = 0.0
    current_value: float = 0.0
    is_resolved: bool = False
    resolved_at: str | None = None
    created_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "alert_id": self.alert_id,
            "group_id": self.group_id,
            "subscription_id": self.subscription_id,
            "alert_type": self.alert_type.value,
            "severity": self.severity.value,
            "threshold_value": self.threshold_value,
            "current_value": self.current_value,
            "is_resolved": self.is_resolved,
            "resolved_at": self.resolved_at,
            "created_at": self.created_at,
        }


@dataclass
class QuotaTransaction:
    """Quota transaction model."""
    transaction_id: str
    group_id: str | None = None
    subscription_id: str | None = None
    action_type: TransactionAction = TransactionAction.CREATE_GROUP
    plan_code: str = ""
    quantity: int = 0
    amount: float = 0.0
    currency: str = "CNY"
    payment_status: PaymentStatus = PaymentStatus.MOCK_SUCCESS
    payload_json: dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        return {
            "transaction_id": self.transaction_id,
            "group_id": self.group_id,
            "subscription_id": self.subscription_id,
            "action_type": self.action_type.value,
            "plan_code": self.plan_code,
            "quantity": self.quantity,
            "amount": self.amount,
            "currency": self.currency,
            "payment_status": self.payment_status.value,
            "payload_json": dict(self.payload_json),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }
