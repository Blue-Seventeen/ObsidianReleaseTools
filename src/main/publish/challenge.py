from __future__ import annotations

from typing import Any, Mapping


_CHALLENGE_CODE_MAP = {
    "QRCODE_CONFIRM_REQUIRED": "qrcode",
    "CAPTCHA_REQUIRED": "captcha",
    "SMS_CODE_REQUIRED": "sms_code",
    "EMAIL_CODE_REQUIRED": "email_code",
    "MANUAL_CONFIRM_REQUIRED": "manual_confirm",
    "PASSWORD_CONFIRM_REQUIRED": "password_confirm",
}


def infer_challenge_type(value: str | None) -> str | None:
    """Infer a challenge type from a contract type or error code."""

    normalized = str(value or "").strip().lower()
    if not normalized:
        return None

    if normalized in _CHALLENGE_CODE_MAP.values():
        return normalized

    upper_value = normalized.upper()
    if upper_value in _CHALLENGE_CODE_MAP:
        return _CHALLENGE_CODE_MAP[upper_value]

    if "qrcode" in normalized or "qr_code" in normalized:
        return "qrcode"
    if "captcha" in normalized:
        return "captcha"
    if "sms" in normalized:
        return "sms_code"
    if "email" in normalized:
        return "email_code"
    if "manual" in normalized:
        return "manual_confirm"
    if "password" in normalized:
        return "password_confirm"
    return None


def normalize_challenge(
    challenge: Mapping[str, Any],
    *,
    fallback_code: str | None = None,
    fallback_message: str | None = None,
) -> dict[str, Any]:
    """Normalize challenge payloads into the shared structure."""

    challenge_type = infer_challenge_type(
        str(challenge.get("type") or challenge.get("challenge_type") or fallback_code or "")
    ) or "manual_confirm"
    payload = challenge.get("payload")
    if not isinstance(payload, Mapping):
        payload = {}

    normalized = {
        "challenge_id": str(challenge.get("challenge_id") or challenge.get("id") or "").strip()
        or f"{challenge_type}-challenge",
        "type": challenge_type,
        "message": str(challenge.get("message") or fallback_message or "").strip(),
        "payload": dict(payload),
    }
    actions = challenge.get("actions")
    if isinstance(actions, list):
        normalized["actions"] = [dict(action) for action in actions if isinstance(action, Mapping)]
    display = challenge.get("display")
    if isinstance(display, Mapping):
        normalized["display"] = dict(display)
    return normalized


def extract_challenge(response: Mapping[str, Any]) -> dict[str, Any] | None:
    """Extract a normalized challenge from a plugin response if present."""

    candidate = response.get("challenge")
    if isinstance(candidate, Mapping):
        return normalize_challenge(
            candidate,
            fallback_code=str(response.get("code") or ""),
            fallback_message=str(response.get("message") or ""),
        )

    result = response.get("result")
    if isinstance(result, Mapping):
        nested = result.get("challenge")
        if isinstance(nested, Mapping):
            return normalize_challenge(
                nested,
                fallback_code=str(response.get("code") or result.get("code") or ""),
                fallback_message=str(response.get("message") or result.get("message") or ""),
            )

    inferred_type = infer_challenge_type(str(response.get("code") or ""))
    if inferred_type is None:
        task = response.get("task")
        if isinstance(task, Mapping):
            inferred_type = infer_challenge_type(str(task.get("challenge_type") or ""))

    if inferred_type is None:
        return None

    payload = {}
    if isinstance(result, Mapping):
        payload = dict(result)

    return {
        "challenge_id": f"{inferred_type}-challenge",
        "type": inferred_type,
        "message": str(response.get("message") or "").strip(),
        "payload": payload,
    }


__all__ = ["extract_challenge", "infer_challenge_type", "normalize_challenge"]
