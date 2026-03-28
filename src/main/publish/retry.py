from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class RetryDecision:
    """Outcome of a retryability check."""

    retryable: bool
    reason: str


@dataclass(frozen=True)
class RetryPolicy:
    """Minimal retry policy placeholder for WS05 orchestration."""

    max_attempts: int = 1
    retryable_codes: frozenset[str] = field(default_factory=frozenset)

    def can_retry(self, *, attempt: int, code: str | None = None) -> RetryDecision:
        normalized_code = str(code or "").strip().upper()
        if attempt >= self.max_attempts:
            return RetryDecision(False, "attempt_limit_reached")
        if not self.retryable_codes:
            return RetryDecision(False, "retry_disabled")
        if normalized_code and normalized_code not in self.retryable_codes:
            return RetryDecision(False, "code_not_retryable")
        return RetryDecision(True, "retryable")


__all__ = ["RetryDecision", "RetryPolicy"]
