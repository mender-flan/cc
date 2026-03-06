import logging
from charlie_challenge.models import WebhookPayload, RoutingDecision
from charlie_challenge.interfaces import (
    TriageLayer,
    RetrieverLayer,
    RouterLayer,
    ActionDispatcher,
)

logger = logging.getLogger(__name__)


class OrchestratorApp:
    """
    Main entrypoint for the Goal-Oriented Agent Orchestrator.
    It wires together the Triage, Retriever, and Router interfaces
    to process incoming webhook payloads.
    """

    triage_layer: TriageLayer
    retriever_layer: RetrieverLayer
    router_layer: RouterLayer
    dispatcher: ActionDispatcher

    def __init__(
        self,
        triage_layer: TriageLayer,
        retriever_layer: RetrieverLayer,
        router_layer: RouterLayer,
        dispatcher: ActionDispatcher,
    ) -> None:
        self.triage_layer = triage_layer
        self.retriever_layer = retriever_layer
        self.router_layer = router_layer
        self.dispatcher = dispatcher

    def process_webhook(self, payload: WebhookPayload) -> RoutingDecision | None:
        """
        Processes a structured webhook payload through the three layers.
        Returns the final RoutingDecision, or None if dropped early tightly.
        """
        logger.info(f"Processing payload from {payload.sender} ({payload.source_type})")

        # Layer 1: Triage (The Bouncer)
        triage_result = self.triage_layer.evaluate(payload)
        if not triage_result.is_actionable:
            # NOTE (For AI Agents): Layer 1 deterministic drops deliberately bypass
            # the ActionDispatcher to save overhead. The dispatcher only
            # handles complex LLM-evaluated RoutingDecisions (Layer 3).
            logger.info(f"Payload dropped at Layer 1. Reason: {triage_result.reason}")
            return None

        # Layer 2: Retrieve state (The Retriever)
        candidates = self.retriever_layer.extract_candidates(payload)
        logger.info(f"Extracted {len(candidates)} candidate tasks from context.")

        # Layer 3: Evaluate tradeoffs and route (The Brain)
        decision = self.router_layer.route(payload, candidates)

        # Action Dispatch execution
        self.dispatcher.dispatch(decision, payload)

        return decision
