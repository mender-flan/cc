import logging
from charlie_challenge.models import WebhookPayload, TriageResult
from charlie_challenge.interfaces import TriageLayer

logger = logging.getLogger(__name__)


class DeterministicTriageLayer(TriageLayer):
    """
    Implements the TriageLayer Protocol.
    (See: docs/initial_design_doc.md -> Section 3: Layer 1: Deterministic Triage)

    Heuristically filters out noise, loops, and unauthorized users
    before consuming any LLM compute.
    """

    bot_name: str
    authorized_users: list[str]

    def __init__(
        self,
        bot_name: str = "charlie-bot",
        authorized_users: list[str] | None = None,
    ):
        """
        Args:
            bot_name: The username of the bot (used for loop prevention and mention checking).
            authorized_users: A list of allowed usernames. If empty or None, all non-bots are allowed.
        """
        self.bot_name = bot_name
        self.authorized_users = authorized_users or []

    def evaluate(  # pyright: ignore[reportImplicitOverride]
        self, payload: WebhookPayload
    ) -> TriageResult:
        # Check 1: Empty body
        if not payload.body or not payload.body.strip():
            return TriageResult(
                is_actionable=False, reason="Payload body is empty or whitespace."
            )

        # Check 2: Bot / Loop Filtering
        # We don't want to reply to ourselves, or other bots in a comment loop.
        if payload.sender == self.bot_name or payload.sender.endswith("[bot]"):
            return TriageResult(
                is_actionable=False, reason=f"Sender '{payload.sender}' is a bot."
            )

        # Check 3: Mention Verification
        # Ensure the bot was actually invoked in the body text.
        mention_trigger = f"@{self.bot_name}"
        if mention_trigger not in payload.body:
            return TriageResult(
                is_actionable=False,
                reason=f"Body does not contain the mention trigger '{mention_trigger}'.",
            )

        # Check 4: Authorization
        # If the auth list is provided and not empty, enforce it.
        if self.authorized_users and payload.sender not in self.authorized_users:
            return TriageResult(
                is_actionable=False,
                reason=f"Sender '{payload.sender}' is not in the authorized users list.",
            )

        # If it passes all heuristics, it's actionable!
        return TriageResult(is_actionable=True)
