import logging
from charlie_challenge.models import WebhookPayload

logger = logging.getLogger(__name__)


class Debouncer:
    """
    Groups rapid-fire incoming webhooks logically by their target (e.g., Pull Request ID).
    This prevents overwhelming the active agent and allows the LLM Router (Layer 3)
    to synthesize contradictory commands (e.g. "Do X", "Wait no, do Y").
    """

    def __init__(self):
        # Maps target_id -> list of payloads
        self._queue: dict[str, list[WebhookPayload]] = {}

    def _get_target_group_id(self, payload: WebhookPayload) -> str:
        """
        Determines the grouping key. We group by the physical thread ID (e.g. PR/Issue)
        to ensure multiple users on the same thread are batched together.
        Fallback to source_type and sender if no thread_id is available.
        """
        if payload.thread_id:
            return payload.thread_id
        return f"{payload.source_type}_{payload.sender}"

    def add(self, payload: WebhookPayload) -> None:
        group_id = self._get_target_group_id(payload)

        if group_id not in self._queue:
            self._queue[group_id] = []

        self._queue[group_id].append(payload)
        logger.debug(
            f"Debouncer enqueued payload from {payload.sender} onto group {group_id}"
        )

    def flush(self, group_id: str) -> WebhookPayload | None:
        """
        Takes all payloads grouped under the ID, chronologically concatenates their
        message bodies, and returns a single unified WebhookPayload.
        Returns None if queue was empty.
        """
        if group_id not in self._queue or not self._queue[group_id]:
            return None

        payloads = self._queue[group_id]

        if len(payloads) == 1:
            # Nothing to debounce, just return it
            _ = self._queue.pop(group_id)
            return payloads[0]

        # Use the chronologically latest payload as the metadata base (it has the most recent state)
        base_payload = payloads[-1]

        logger.info(f"Debouncer synthesizing {len(payloads)} payloads for {group_id}")

        # Concatenate bodies chronologically to preserve the conversation flow
        synthesized_body = "\n\n--- [SYNTHESIZED FROM PREVIOUS COMMENTS] ---\n\n".join(
            p.body for p in payloads if p.body
        )

        combined = WebhookPayload(
            sender="Multiple Users"
            if len(set(p.sender for p in payloads)) > 1
            else base_payload.sender,
            source_type=base_payload.source_type,
            body=synthesized_body,
            thread_id=base_payload.thread_id,
            candidateTasks=base_payload.candidate_tasks,
            raw_data=base_payload.raw_data,
        )

        _ = self._queue.pop(group_id)
        return combined

    def flush_all(self) -> list[WebhookPayload]:
        """Flushes all groups. Mostly used for testing."""
        results: list[WebhookPayload] = []
        # Need to copy keys because we modify dict during flush
        for group_id in list(self._queue.keys()):
            synthesized = self.flush(group_id)
            if synthesized:
                results.append(synthesized)
        return results
