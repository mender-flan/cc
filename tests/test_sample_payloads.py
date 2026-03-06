# pyright: reportAny=false, reportExplicitAny=false
import json
import re
from typing import Any, cast
from pathlib import Path

from charlie_challenge.models import WebhookPayload, TriageResult
from charlie_challenge.triage import DeterministicTriageLayer
from charlie_challenge.retriever import PayloadRetrieverLayer
from charlie_challenge.app import OrchestratorApp
from unittest.mock import MagicMock


def test_sample_payloads_integration():
    json_path = Path("docs/sample_webhook_payloads.json")
    with open(json_path, "r", encoding="utf-8") as f:
        data = cast(list[dict[str, Any]], json.load(f))

    # Note: the sample payloads use "@charlie"
    triage = DeterministicTriageLayer(bot_name="charlie")

    app = OrchestratorApp(
        triage_layer=triage,
        retriever_layer=PayloadRetrieverLayer(),
        router_layer=MagicMock(),
        dispatcher=MagicMock(),
    )

    results: dict[str, TriageResult] = {}

    for item in data:
        fixture = item["input"]["signalFixture"]
        sig_id = fixture["id"]

        # Extract webhook.json from the markdown text
        text = item["input"]["routingContent"][0]["text"]
        match = re.search(r"webhook\.json:\n```json\n(.*?)```\n", text, re.DOTALL)
        if not match:
            continue

        webhook_json_str = match.group(1).strip()
        webhook_data = json.loads(webhook_json_str)

        sender = webhook_data.get("sender", {}).get("login", "unknown")

        body = ""
        if "comment" in webhook_data and "body" in webhook_data["comment"]:
            body = webhook_data["comment"]["body"]
        elif "pull_request" in webhook_data and "body" in webhook_data["pull_request"]:
            body = webhook_data["pull_request"]["body"]

        # The body might be None from JSON
        if body is None:
            body = ""

        # Extract candidate tasks from the JSON fixture
        candidate_tasks = item["input"].get("candidateTasks", [])

        payload = WebhookPayload(
            source_type=fixture["eventType"],
            sender=sender,
            body=body,
            candidateTasks=candidate_tasks,
        )

        # Evaluate via Triage Layer for assertions
        t_result = triage.evaluate(payload)
        results[sig_id] = t_result

        # Run through full app pipeline to ensure no crashes
        _ = app.process_webhook(payload)

    # Validate logical outcomes based on the Deterministic Triage Layer rules

    # 0001: General FYI comment, not mentioning the bot
    assert results["signal_gh_0001"].is_actionable is False
    assert results["signal_gh_0001"].reason is not None
    assert "mention" in results["signal_gh_0001"].reason.lower()

    # 0002: Mentions @charlie inside a code block
    # (With new Phase 3.5 heuristic, this is correctly ignored!)
    assert results["signal_gh_0002"].is_actionable is False
    assert results["signal_gh_0002"].reason is not None
    assert "mention" in results["signal_gh_0002"].reason.lower()

    # 0003: Mentions @charlie inside a quote block >>
    # (With new Phase 3.5 heuristic, this is correctly ignored!)
    assert results["signal_gh_0003"].is_actionable is False
    assert results["signal_gh_0003"].reason is not None
    assert "mention" in results["signal_gh_0003"].reason.lower()

    # 0005: "charlie" mentioned, but NOT with an @ token
    assert results["signal_gh_0005"].is_actionable is False
    assert results["signal_gh_0005"].reason is not None
    assert "mention" in results["signal_gh_0005"].reason.lower()

    # 0006: Proper "@charlie please review"
    assert results["signal_gh_0006"].is_actionable is True

    # 0007: Review requested event, but NO body text in the webhook payload
    assert results["signal_gh_0007"].is_actionable is False
    assert results["signal_gh_0007"].reason is not None
    assert "empty" in results["signal_gh_0007"].reason.lower()

    # 0008: Follow-up comment from a user, no @charlie mention locally.
    # However, because we now extract `candidateTasks` from the payload (Phase 4),
    # the Triage Layer's Context Bypass (Phase 3.5) correctly allows this through
    # for LLM evaluation.
    assert results["signal_gh_0008"].is_actionable is True
