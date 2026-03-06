import logging
import uuid
from charlie_challenge.models import WebhookPayload, RoutingDecision, DispatchResult
from charlie_challenge.interfaces import DispatcherLayer

logger = logging.getLogger(__name__)


class EventDispatcherLayer(DispatcherLayer):
    """
    Layer 4: The Dispatcher (The Hands).

    Receives the literal, validated JSON `RoutingDecision` from Layer 3 and translates
    it into backend system actions (e.g., publishing to Kafka, triggering Argo workflows,
    or terminating processes).
    """

    def dispatch(  # pyright: ignore[reportImplicitOverride]
        self, decision: RoutingDecision, payload: WebhookPayload
    ) -> DispatchResult:

        action = decision.routing_decision.action
        _ = payload  # Logically unused in this POC but required by the interface

        if action == "DROP":
            logger.info("Dispatcher invoked DROP. Signal discarded entirely.")
            # In a real system, we might update an observability counter here
            return DispatchResult(status="DROPPED")

        elif action == "NOTIFY_EXISTING":
            target_id = decision.routing_decision.task_id
            delta = decision.routing_decision.synthesized_payload

            # Simulated Message Queue Dispatch
            logger.info(
                f"Dispatcher queuing MESSAGE DELTA for active agent {target_id}"
            )
            logger.debug(f">> [Payload]: {delta}")

            return DispatchResult(status="NOTIFIED", target_agent_id=target_id)

        elif action == "NEW_TASK":
            # Simulated Job Orchestrator (e.g., kicking off a K8s Job)
            new_job_id = str(uuid.uuid4())
            context = decision.routing_decision.synthesized_payload

            logger.info(
                f"Dispatcher scheduling NEW AGENT ENVIRONMENT: Job ID {new_job_id}"
            )
            logger.debug(f">> [Initial Context]: {context}")

            return DispatchResult(status="QUEUED", job_id=new_job_id)

        else:
            logger.error(
                f"FATAL: Dispatcher encountered unrecognized action '{action}'!"
            )
            raise ValueError(f"Unmapped routing action: {action}")
