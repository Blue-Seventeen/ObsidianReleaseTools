import pytest

from src.main.publish.tasks import (
    PublishTaskTransitionError,
    STATUS_FAILED,
    STATUS_PENDING,
    STATUS_RUNNING,
    STATUS_SUCCESS,
    STATUS_WAITING_CHALLENGE,
    can_transition_task_status,
    derive_task_status,
    ensure_transition,
)


def test_publish_task_status_transitions_cover_challenge_resume() -> None:
    assert can_transition_task_status(STATUS_PENDING, STATUS_RUNNING)
    assert can_transition_task_status(STATUS_RUNNING, STATUS_WAITING_CHALLENGE)
    assert can_transition_task_status(STATUS_WAITING_CHALLENGE, STATUS_RUNNING)
    assert can_transition_task_status(STATUS_RUNNING, STATUS_SUCCESS)

    with pytest.raises(PublishTaskTransitionError):
        ensure_transition(STATUS_SUCCESS, STATUS_RUNNING)


def test_derive_task_status_prefers_challenge_and_plugin_task_status() -> None:
    assert (
        derive_task_status({"ok": True, "task": {"status": STATUS_RUNNING}}, challenge_present=False)
        == STATUS_RUNNING
    )
    assert derive_task_status({"ok": True}, challenge_present=True) == STATUS_WAITING_CHALLENGE
    assert derive_task_status({"ok": False, "message": "boom"}, challenge_present=False) == STATUS_FAILED
