# pyright: reportAny=false
from unittest.mock import MagicMock
from charlie_challenge.models import (
    WebhookPayload,
    CandidateTask,
    RoutingDecision,
    SystemAnalysis,
    ParetoTradeoffEvaluation,
    RoutingAction,
)
from charlie_challenge.router import OpenAIRouterLayer


def test_router_returns_structured_decision():
    # Mock the complicated OpenAI client response
    mock_client = MagicMock()
    mock_response = MagicMock()

    # Create a valid mocked decision that matches our Pydantic schema
    expected_decision = RoutingDecision(
        system_analysis=SystemAnalysis(
            signal_intent="Testing intent",
            is_authorized=True,
            contains_prompt_injection=False,
            risk_rationale="Safe",
            is_noisy=False,
            requires_synthesis=False,
        ),
        pareto_tradeoff_evaluation=ParetoTradeoffEvaluation(
            target_candidate_id=None,
            state_alignment="orthogonal",
            stability_impact="None",
            code_quality_impact="None",
            interaction_value="New Task entirely",
        ),
        routing_decision=RoutingAction(
            action="NEW_TASK",
            task_id=None,
            synthesized_payload="Created new task for test.",
        ),
    )

    # Wire the mock to return the expected decision inside the .parsed attribute
    mock_response.choices = [MagicMock()]
    mock_response.choices[0].message.parsed = expected_decision
    mock_client.beta.chat.completions.parse.return_value = mock_response

    router = OpenAIRouterLayer(client=mock_client)

    payload = WebhookPayload(
        source_type="test", sender="human", body="Does routing work?"
    )
    candidates = [CandidateTask(id="task_X", status="running")]

    # Execute the route
    result = router.route(payload, candidates)

    # Assert it called the client
    assert mock_client.beta.chat.completions.parse.called
    call_kwargs = mock_client.beta.chat.completions.parse.call_args.kwargs
    assert call_kwargs["response_format"] is RoutingDecision
    assert call_kwargs["temperature"] == 0.0
    assert call_kwargs["messages"][0]["role"] == "system"
    assert call_kwargs["messages"][1]["role"] == "user"
    assert result == expected_decision
    assert result.routing_decision.action == "NEW_TASK"


def test_router_handles_refusal_none():
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.choices = [MagicMock()]
    mock_response.choices[0].message.parsed = None  # Refusal
    mock_client.beta.chat.completions.parse.return_value = mock_response

    router = OpenAIRouterLayer(client=mock_client)
    payload = WebhookPayload(source_type="test", sender="human", body="test")

    import pytest

    with pytest.raises(ValueError, match="OpenAI returned a None parsed decision"):
        _ = router.route(payload, [])


def test_router_handles_validation_error():
    mock_client = MagicMock()

    from pydantic import ValidationError

    # Force the mock to raise a validation error when called
    mock_client.beta.chat.completions.parse.side_effect = (
        ValidationError.from_exception_data(title="TestError", line_errors=[])
    )

    router = OpenAIRouterLayer(client=mock_client)
    payload = WebhookPayload(source_type="test", sender="human", body="test")

    import pytest

    with pytest.raises(ValidationError):
        _ = router.route(payload, [])


def test_router_handles_generic_exception():
    mock_client = MagicMock()
    mock_client.beta.chat.completions.parse.side_effect = Exception("OpenAI API Down")

    router = OpenAIRouterLayer(client=mock_client)
    payload = WebhookPayload(source_type="test", sender="human", body="test")

    import pytest

    with pytest.raises(Exception, match="OpenAI API Down"):
        _ = router.route(payload, [])
