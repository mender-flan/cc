from typing import Protocol
from charlie_challenge.models import (
    WebhookPayload,
    TriageResult,
    CandidateTask,
    RoutingDecision,
)


class TriageLayer(Protocol):
    """
    Triage Layer: Deterministic Triage (The Bouncer).
    Responsible for fast, non-LLM heuristic checks to filter out noise,
    loops, and unauthorized requests.
    """

    def evaluate(self, payload: WebhookPayload) -> TriageResult: ...


class RetrieverLayer(Protocol):
    """
    Layer 2: Semantic & State Mapping (The Retriever).
    Responsible for identifying which active candidate tasks are relevant
    to the incoming webhook signal.

    (In the POC, this may simply extract from payload.candidate_tasks).
    """

    def extract_candidates(self, payload: WebhookPayload) -> list[CandidateTask]: ...


class RouterLayer(Protocol):
    """
    Layer 3: The LLM Router (The Brain).
    Responsible for evaluating the untrusted payload against candidate tasks
    and making the final Pareto-optimal routing decision.
    """

    def route(
        self, payload: WebhookPayload, candidates: list[CandidateTask]
    ) -> RoutingDecision: ...


class ActionDispatcher(Protocol):
    """
    Responsible for executing the final `RoutingDecision` (e.g., actually
    sending the 'DROP' log, the 'NOTIFY_EXISTING' queue update, or the
    'NEW_TASK' spawn request).
    """

    def dispatch(
        self, decision: RoutingDecision, original_payload: WebhookPayload
    ) -> None: ...
