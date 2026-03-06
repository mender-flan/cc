from charlie_challenge.models import WebhookPayload
from charlie_challenge.triage import DeterministicTriageLayer


def test_triage_happy_path():
    triage = DeterministicTriageLayer(bot_name="charlie-bot")
    payload = WebhookPayload(
        source_type="github_issue",
        sender="human_user",
        body="Hey @charlie-bot, can you fix this?",
    )
    result = triage.evaluate(payload)
    assert result.is_actionable is True
    assert result.reason is None


def test_triage_empty_body():
    triage = DeterministicTriageLayer(bot_name="charlie-bot")
    payload = WebhookPayload(
        source_type="github_issue",
        sender="human_user",
        body="   ",
    )
    result = triage.evaluate(payload)
    assert result.is_actionable is False
    assert result.reason is not None
    assert "empty" in result.reason.lower()


def test_triage_bot_loop_self():
    triage = DeterministicTriageLayer(bot_name="charlie-bot")
    payload = WebhookPayload(
        source_type="github_issue",
        sender="charlie-bot",
        body="@charlie-bot hello",
    )
    result = triage.evaluate(payload)
    assert result.is_actionable is False
    assert result.reason is not None
    assert "bot" in result.reason.lower()


def test_triage_bot_loop_other():
    triage = DeterministicTriageLayer(bot_name="charlie-bot")
    payload = WebhookPayload(
        source_type="github_issue",
        sender="dependabot[bot]",
        body="@charlie-bot hello",
    )
    result = triage.evaluate(payload)
    assert result.is_actionable is False
    assert result.reason is not None
    assert "bot" in result.reason.lower()


def test_triage_missing_mention():
    triage = DeterministicTriageLayer(bot_name="charlie-bot")
    payload = WebhookPayload(
        source_type="github_issue",
        sender="human_user",
        body="I wonder if someone can fix this.",
    )
    result = triage.evaluate(payload)
    assert result.is_actionable is False
    assert result.reason is not None
    assert "mention" in result.reason.lower()


def test_triage_authorization_allow_all():
    # If no users are specified, any human who mentions the bot is allowed
    triage = DeterministicTriageLayer(bot_name="charlie-bot", authorized_users=[])
    payload = WebhookPayload(
        source_type="github_issue",
        sender="random_stranger",
        body="@charlie-bot help me",
    )
    result = triage.evaluate(payload)
    assert result.is_actionable is True


def test_triage_authorization_enforced():
    # If users are specified, it acts as an allowlist
    triage = DeterministicTriageLayer(
        bot_name="charlie-bot", authorized_users=["admin", "trusted_dev"]
    )

    valid_payload = WebhookPayload(
        source_type="github_issue",
        sender="trusted_dev",
        body="@charlie-bot please investigate",
    )
    valid_result = triage.evaluate(valid_payload)
    assert valid_result.is_actionable is True

    invalid_payload = WebhookPayload(
        source_type="github_issue",
        sender="random_stranger",
        body="@charlie-bot try this",
    )
    invalid_result = triage.evaluate(invalid_payload)
    assert invalid_result.is_actionable is False
    assert invalid_result.reason is not None
    assert "authorized" in invalid_result.reason.lower()


def test_triage_active_task_bypass():
    # Even with an empty body and no mention, if there are active candidate tasks, it passes
    triage = DeterministicTriageLayer(bot_name="charlie-bot")
    payload = WebhookPayload(
        source_type="github_issue",
        sender="human_user",
        body="",
        candidateTasks=[
            {"id": "task_1", "goal": "Fix bug", "state": "running"}  # pyright: ignore[reportArgumentType]
        ],
    )
    result = triage.evaluate(payload)
    assert result.is_actionable is True


def test_triage_mention_in_code_block():
    triage = DeterministicTriageLayer(bot_name="charlie-bot")
    payload = WebhookPayload(
        source_type="github_issue",
        sender="human_user",
        body="Here is some code:\n```javascript\n// @charlie-bot please fix\n```",
    )
    result = triage.evaluate(payload)
    assert result.is_actionable is False
    assert result.reason is not None
    assert "mention" in result.reason.lower()


def test_triage_mention_in_quote():
    triage = DeterministicTriageLayer(bot_name="charlie-bot")
    payload = WebhookPayload(
        source_type="github_issue",
        sender="human_user",
        body="> @charlie-bot fix this\n\nI don't think that will work.",
    )
    result = triage.evaluate(payload)
    assert result.is_actionable is False
    assert result.reason is not None
    assert "mention" in result.reason.lower()
