from typing import Protocol
from charlie_challenge.models import (
    WebhookPayload,
    TriageResult,
    CandidateTask,
    RoutingDecision,
    DispatchResult,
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


class DispatcherLayer(Protocol):
    """Layer 4: Translates routing decisions into literal backend system actions."""

    def dispatch(
        self, decision: RoutingDecision, payload: WebhookPayload
    ) -> DispatchResult: ...
