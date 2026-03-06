import logging
from charlie_challenge.models import WebhookPayload, CandidateTask
from charlie_challenge.interfaces import RetrieverLayer

logger = logging.getLogger(__name__)


class PayloadRetrieverLayer(RetrieverLayer):
    """
    Layer 2: Semantic & State Mapping (The Retriever).

    POC NOTE: In a production environment with persistent state, this layer
    would connect to a database (e.g., Postgres, Redis) to query for active
    agent states relating to the `payload.source_type` or Issue ID.

    For this POC (as defined in docs/initial_design_doc.md Section 4),
    we rely on the incoming WebhookPayload to inherently carry the targeted
    `candidate_tasks` inside the JSON context, making this a deterministic pass-through.
    """

    def extract_candidates(  # pyright: ignore[reportImplicitOverride]
        self, payload: WebhookPayload
    ) -> list[CandidateTask]:

        candidates = payload.candidate_tasks

        if not candidates:
            logger.debug("No candidate tasks found in the payload context.")
            return []

        logger.info(f"Retrieved {len(candidates)} candidate tasks from payload.")
        return candidates
