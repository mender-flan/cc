from charlie_challenge.debouncer import Debouncer
from charlie_challenge.models import WebhookPayload


def _build_payload(
    sender: str, source_type: str, body: str, thread_id: str | None = None
) -> WebhookPayload:
    return WebhookPayload(
        sender=sender, source_type=source_type, body=body, thread_id=thread_id
    )


def test_debouncer_groups_by_sender_and_source():
    debouncer = Debouncer()
    p1 = _build_payload("alice", "github_issue", "comment 1")
    p2 = _build_payload("bob", "slack_message", "comment 2")

    debouncer.add(p1)
    debouncer.add(p2)

    # Check internals directly for unit test
    assert len(debouncer._queue) == 2  # pyright: ignore[reportPrivateUsage]
    assert "github_issue_alice" in debouncer._queue  # pyright: ignore[reportPrivateUsage]
    assert "slack_message_bob" in debouncer._queue  # pyright: ignore[reportPrivateUsage]


def test_debouncer_flushes_single_payload_untouched():
    debouncer = Debouncer()
    p1 = _build_payload("alice", "github_issue", "comment 1")
    debouncer.add(p1)

    result = debouncer.flush("github_issue_alice")

    # Should pop from queue
    assert "github_issue_alice" not in debouncer._queue  # pyright: ignore[reportPrivateUsage]
    assert result is not None
    assert result.body == "comment 1"
    assert result.sender == "alice"


def test_debouncer_synthesizes_multiple_payloads():
    debouncer = Debouncer()
    debouncer.add(_build_payload("alice", "github_issue", "Do X"))
    debouncer.add(_build_payload("alice", "github_issue", "Actually do Y"))
    debouncer.add(_build_payload("bob", "github_issue", "I agree with Y"))

    # Since bob has a different sender, he is logically grouped differently in our POC
    # Let's check alice's grouping which has 2 comments
    result = debouncer.flush("github_issue_alice")

    assert result is not None
    assert result.sender == "alice"  # all from alice
    assert "Do X" in result.body
    assert "Actually do Y" in result.body
    assert "[SYNTHESIZED FROM PREVIOUS COMMENTS]" in result.body

    # Bob should be untouched
    bob_result = debouncer.flush("github_issue_bob")
    assert bob_result is not None
    assert bob_result.body == "I agree with Y"


def test_debouncer_groups_by_thread_id_multi_user():
    # Demonstrates that multiple users commenting on the same thread are batched together
    debouncer = Debouncer()
    p1 = _build_payload("alice", "github_issue", "comment 1", thread_id="org/repo/42")
    p2 = _build_payload("bob", "github_issue", "comment 2", thread_id="org/repo/42")

    debouncer.add(p1)
    debouncer.add(p2)

    result = debouncer.flush("org/repo/42")
    assert result is not None
    assert result.sender == "Multiple Users"
    assert result.thread_id == "org/repo/42"
    assert "comment 1" in result.body
    assert "comment 2" in result.body


def test_debouncer_flush_all():
    debouncer = Debouncer()
    debouncer.add(_build_payload("alice", "github_issue", "comment 1"))
    debouncer.add(_build_payload("bob", "slack_message", "comment 2"))

    results = debouncer.flush_all()
    assert len(results) == 2
    assert len(debouncer._queue) == 0  # pyright: ignore[reportPrivateUsage]
