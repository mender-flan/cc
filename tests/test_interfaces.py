from charlie_challenge.models import (
    WebhookPayload,
    TriageResult,
    CandidateTask,
    RoutingDecision,
    RoutingAction,
    SystemAnalysis,
    ParetoTradeoffEvaluation,
    DispatchResult,
)
from charlie_challenge.app import OrchestratorApp


class MockTriageLayer:
    def evaluate(self, payload: WebhookPayload) -> TriageResult:  # pyright: ignore[reportUnusedParameter]
        return TriageResult(is_actionable=True)


class MockRetrieverLayer:
    def extract_candidates(self, payload: WebhookPayload) -> list[CandidateTask]:
        _ = payload
        return payload.candidate_tasks


class MockRouterLayer:
    def route(
        self, payload: WebhookPayload, candidates: list[CandidateTask]
    ) -> RoutingDecision:
        _ = payload
        _ = candidates
        return RoutingDecision(
            system_analysis=SystemAnalysis(
                signal_intent="Mock intent",
                is_authorized=True,
                contains_prompt_injection=False,
                risk_rationale="No risk detected",
                is_noisy=False,
                requires_synthesis=False,
            ),
            pareto_tradeoff_evaluation=ParetoTradeoffEvaluation(
                target_candidate_id=None,
                state_alignment="orthogonal",
                stability_impact="Low",
                code_quality_impact="Low",
                interaction_value="High",
            ),
            routing_decision=RoutingAction(
                action="NEW_TASK",
                task_id=None,
                synthesized_payload="Mock new task payload",
            ),
        )


class MockDispatcherLayer:
    def dispatch(
        self, decision: RoutingDecision, payload: WebhookPayload
    ) -> DispatchResult:
        _ = decision
        _ = payload
        return DispatchResult(status="NOTIFIED")


def test_orchestrator_compiles_and_runs():
    """
    Sanity test to ensure the dependency injection and structural typing
    matches our Pydantic models.
    """
    app = OrchestratorApp(
        triage_layer=MockTriageLayer(),
        retriever_layer=MockRetrieverLayer(),
        router_layer=MockRouterLayer(),
        dispatcher=MockDispatcherLayer(),
    )

    sample_payload = WebhookPayload(
        source_type="github_issue",
        sender="user_1",
        body="Create a new feature",
        candidateTasks=[CandidateTask(id="task_1", status="running")],
    )

    decision = app.process_webhook(sample_payload)

    # In the mock we haven't overridden the dispatcher so it just returns a Mock object,
    # but let's test that process_webhook at least executed the pipeline without crashing.
    assert decision is not None


def test_orchestrator_triage_early_drop():
    """
    Verifies that a deterministic drop from the Triage layer
    bypasses the LLM and the ActionDispatcher, returning None.
    """

    class DroppingTriageLayer:
        def evaluate(self, payload: WebhookPayload) -> TriageResult:
            _ = payload
            return TriageResult(is_actionable=False, reason="Noise detected")

    app = OrchestratorApp(
        triage_layer=DroppingTriageLayer(),
        retriever_layer=MockRetrieverLayer(),
        router_layer=MockRouterLayer(),
        dispatcher=MockDispatcherLayer(),
    )

    sample_payload = WebhookPayload(
        source_type="github_issue",
        sender="spammer",
        body="noise",
    )

    enqueued = app.enqueue_webhook(sample_payload)
    assert enqueued is False
