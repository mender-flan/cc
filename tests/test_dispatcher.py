import pytest
from charlie_challenge.models import (
    WebhookPayload,
    RoutingDecision,
    DispatchResult,
    SystemAnalysis,
    ParetoTradeoffEvaluation,
    RoutingAction,
)
from charlie_challenge.dispatcher import EventDispatcherLayer


from typing import cast, Literal


@pytest.fixture
def mock_payload() -> WebhookPayload:
    return WebhookPayload(
        source_type="github_issue", sender="alice", body="@charlie evaluate this log"
    )


def _build_decision(action: str, target_id: str | None = None) -> RoutingDecision:
    """Helper to cleanly build valid RoutingDecision objects focused on action strings."""
    # We use cast to bypass the Literal str validation during testing to force "INVALID_COMMAND" tests
    action_literal = cast(Literal["DROP", "NOTIFY_EXISTING", "NEW_TASK"], action)

    return RoutingDecision(
        system_analysis=SystemAnalysis(
            signal_intent="testing action mapping",
            is_authorized=True,
            contains_prompt_injection=False,
            risk_rationale="none",
            is_noisy=False,
            requires_synthesis=False,
        ),
        pareto_tradeoff_evaluation=ParetoTradeoffEvaluation(
            target_candidate_id=target_id,
            state_alignment="identical",
            stability_impact="neutral",
            code_quality_impact="neutral",
            interaction_value="high",
        ),
        routing_decision=RoutingAction.model_construct(
            action=action_literal,
            task_id=target_id,
            synthesized_payload='{"test_key": "test_val"}',
        ),
    )


def test_dispatcher_handles_drop(mock_payload: WebhookPayload):
    dispatcher = EventDispatcherLayer()
    decision = _build_decision("DROP")

    result = dispatcher.dispatch(decision, mock_payload)

    assert isinstance(result, DispatchResult)
    assert result.status == "DROPPED"
    assert result.job_id is None
    assert result.target_agent_id is None


def test_dispatcher_handles_notify_existing(mock_payload: WebhookPayload):
    dispatcher = EventDispatcherLayer()
    decision = _build_decision("NOTIFY_EXISTING", target_id="tsk_test_123")

    result = dispatcher.dispatch(decision, mock_payload)

    assert isinstance(result, DispatchResult)
    assert result.status == "NOTIFIED"
    assert result.target_agent_id == "tsk_test_123"
    assert result.job_id is None


def test_dispatcher_handles_new_task(mock_payload: WebhookPayload):
    dispatcher = EventDispatcherLayer()
    decision = _build_decision("NEW_TASK")

    result = dispatcher.dispatch(decision, mock_payload)

    assert isinstance(result, DispatchResult)
    assert result.status == "QUEUED"
    assert result.job_id is not None
    assert type(result.job_id) is str
    assert len(result.job_id) > 10  # Basic UUID check
    assert result.target_agent_id is None


def test_dispatcher_raises_value_error_on_unknown_action(mock_payload: WebhookPayload):
    dispatcher = EventDispatcherLayer()
    # Force an invalid choice through the helper bypassing Pydantic constructor strictly typing
    decision = _build_decision("INVALID_COMMAND")

    with pytest.raises(ValueError) as exc:
        _ = dispatcher.dispatch(decision, mock_payload)

    assert "Unmapped routing action" in str(exc.value)
