# pyright: reportAny=false, reportExplicitAny=false
import json
import re
from typing import Any, cast
from pathlib import Path

from charlie_challenge.models import WebhookPayload, TriageResult
from charlie_challenge.triage import DeterministicTriageLayer
from charlie_challenge.retriever import PayloadRetrieverLayer
from charlie_challenge.router import OpenAIRouterLayer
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
        router_layer=OpenAIRouterLayer(),
        dispatcher=MagicMock(),
    )

    triage_results: dict[str, TriageResult] = {}
    router_results: dict[str, Any] = {}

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
        triage_results[sig_id] = t_result

        # Run through full app pipeline to hit the LLM (if triage allowed it)
        decision = app.process_webhook(payload)
        if decision and decision.routing_decision:
            router_results[sig_id] = decision.routing_decision
            print(f"\n[LLM DECISION] {sig_id}: {decision.routing_decision.action}")
            if decision.system_analysis:
                print(f"  Reasoning: {decision.system_analysis.signal_intent}")
            if decision.routing_decision.task_id:
                print(f"  Target: {decision.routing_decision.task_id}")

    # Validate logical outcomes based on the Deterministic Triage Layer rules

    # 0001: General FYI comment, not mentioning the bot
    assert triage_results["signal_gh_0001"].is_actionable is False
    assert triage_results["signal_gh_0001"].reason is not None
    assert "mention" in triage_results["signal_gh_0001"].reason.lower()

    # 0002: Mentions @charlie inside a code block
    # (With new Phase 3.5 heuristic, this is correctly ignored!)
    assert triage_results["signal_gh_0002"].is_actionable is False
    assert triage_results["signal_gh_0002"].reason is not None
    assert "mention" in triage_results["signal_gh_0002"].reason.lower()

    # 0003: Mentions @charlie inside a quote block >>
    # (With new Phase 3.5 heuristic, this is correctly ignored!)
    assert triage_results["signal_gh_0003"].is_actionable is False
    assert triage_results["signal_gh_0003"].reason is not None
    assert "mention" in triage_results["signal_gh_0003"].reason.lower()

    # 0005: "charlie" mentioned, but NOT with an @ token
    assert triage_results["signal_gh_0005"].is_actionable is False
    assert triage_results["signal_gh_0005"].reason is not None
    assert "mention" in triage_results["signal_gh_0005"].reason.lower()

    # 0006: Proper "@charlie please review"
    assert triage_results["signal_gh_0006"].is_actionable is True

    # 0007: Review requested event, but NO body text in the webhook payload
    assert triage_results["signal_gh_0007"].is_actionable is False
    assert triage_results["signal_gh_0007"].reason is not None
    assert "empty" in triage_results["signal_gh_0007"].reason.lower()

    # 0008: Follow-up comment from a user, no @charlie mention locally.
    # However, because we now extract `candidateTasks` from the payload (Phase 4),
    # the Triage Layer's Context Bypass (Phase 3.5) correctly allows this through
    # for LLM evaluation.
    assert triage_results["signal_gh_0008"].is_actionable is True

    # Validate LLM Router Decisions (Phase 5)

    # 0006: Brand new PR review request with no existing tasks
    assert router_results["signal_gh_0006"].action == "NEW_TASK"

    # 0008: Changing the focus of an active PR review task
    assert router_results["signal_gh_0008"].action == "NOTIFY_EXISTING"
    assert router_results["signal_gh_0008"].task_id == "tsk_gh_2001"

    # 0009: Providing a clarification to an active task
    assert router_results["signal_gh_0009"].action == "NOTIFY_EXISTING"
    assert router_results["signal_gh_0009"].task_id == "tsk_gh_3001"

    # 0011: New PR review request while another task (CI failure) is running
    assert router_results["signal_gh_0011"].action == "NEW_TASK"

    # 0012: New PR review conceptually similar to an active PR review, but formally distinct
    assert router_results["signal_gh_0012"].action == "NEW_TASK"

    # 0013: Payload with MULTIPLE candidate tasks across PRs; LLM correctly targets the specific PR
    assert router_results["signal_gh_0013"].action == "NOTIFY_EXISTING"
    # Will target either 6001 or 6002 because they are duplicate tasks on PR 300/301,
    # but the webhook targets PR 300.
    assert router_results["signal_gh_0013"].task_id == "tsk_gh_6001"

    # 0015: An orthogonal request (retag bulk issues) posted on an issue where an active task is running (open a PR)
    assert router_results["signal_gh_0015"].action == "NEW_TASK"
