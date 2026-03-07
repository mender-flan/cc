import logging
from charlie_challenge.models import WebhookPayload, DispatchResult
from charlie_challenge.interfaces import (
    TriageLayer,
    RetrieverLayer,
    RouterLayer,
    DispatcherLayer,
)
from charlie_challenge.debouncer import Debouncer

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
    dispatcher: DispatcherLayer
    debouncer: Debouncer

    def __init__(
        self,
        triage_layer: TriageLayer,
        retriever_layer: RetrieverLayer,
        router_layer: RouterLayer,
        dispatcher: DispatcherLayer,
        debouncer: Debouncer | None = None,
    ) -> None:
        self.triage_layer = triage_layer
        self.retriever_layer = retriever_layer
        self.router_layer = router_layer
        self.dispatcher = dispatcher
        self.debouncer = debouncer or Debouncer()

    def enqueue_webhook(self, payload: WebhookPayload) -> bool:
        """
        Entrypoint for the API layer: adds the webhook to the internal
        debouncer queue instead of processing it immediately.
        Returns True if queued, False if dropped by Triage.
        """
        logger.info(f"Queuing payload from {payload.sender} via {payload.source_type}")

        # Layer 1: Triage (The Bouncer)
        # We must triage BEFORE debouncing so that allowlists and bot-loops
        # evaluate the true sender, not a synthesized "Multiple Users" string.
        triage_result = self.triage_layer.evaluate(payload)
        if not triage_result.is_actionable:
            logger.info(
                f"Payload dropped at Layer 1 before queuing. Reason: {triage_result.reason}"
            )
            return False

        self.debouncer.add(payload)
        return True

    def process_queue(self) -> dict[str, DispatchResult | None]:
        """
        Simulates a background CRON job or delayed task runner.
        Flushes the debouncer queue to yield synthesized payloads,
        then runs them through the formal input pipeline.
        Returns a map of target group ID to DispatchResult (if any).
        """
        results: dict[str, DispatchResult | None] = {}

        # Flush all queued payloads safely
        synthesized_payloads = self.debouncer.flush_all()

        for payload in synthesized_payloads:
            logger.info(
                f"Processing synthesized payload batch (sender: {payload.sender})"
            )

            # Use the normal pipeline on the combined chunk
            result = self.process_webhook(payload)

            # The target_group_id acts as the key
            group_key = payload.thread_id or f"{payload.source_type}_{payload.sender}"
            results[group_key] = result

        return results

    def process_webhook(self, payload: WebhookPayload) -> DispatchResult | None:
        """
        Orchestrates the input pipeline for a pre-triaged webhook.
        Returns a literal DispatchResult (what happened to the backend system).
        Note: Layer 1 Triage is now handled upfront in `enqueue_webhook`.
        """
        logger.info(f"Processing payload from {payload.sender} ({payload.source_type})")
        # Layer 2: Retrieve state (The Retriever)
        candidates = self.retriever_layer.extract_candidates(payload)
        logger.info(f"Extracted {len(candidates)} candidate tasks from context.")

        # Layer 3: Router
        router_decision = self.router_layer.route(payload, candidates)
        if not router_decision:
            logger.info("Layer 3 output was None. Stopping.")
            return None

        logger.info(
            f"Layer 3 Output -> Action: {router_decision.routing_decision.action}"
        )

        # Layer 4: Dispatcher
        dispatch_result = self.dispatcher.dispatch(router_decision, payload)
        logger.info(f"Layer 4 Output -> Dispatch Status: {dispatch_result.status}")

        return dispatch_result
