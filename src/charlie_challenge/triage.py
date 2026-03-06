import logging
import re
from charlie_challenge.models import WebhookPayload, TriageResult
from charlie_challenge.interfaces import TriageLayer

logger = logging.getLogger(__name__)


def _strip_markdown_quotes_and_code(text: str) -> str:
    """Removes triple backticks, single backticks, and blockquotes for naive mention checking."""
    # Remove triple-backtick code blocks
    text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    # Remove inline code blocks
    text = re.sub(r"`.*?`", "", text)
    # Remove markdown quote lines
    text = re.sub(r"^>.*$", "", text, flags=re.MULTILINE)
    return text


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
        has_active_tasks = len(payload.candidate_tasks) > 0

        # Check 1: Bot / Loop Filtering (ALWAYS applies)
        # We don't want to reply to ourselves, or other bots in a comment loop.
        if payload.sender == self.bot_name or payload.sender.endswith("[bot]"):
            return TriageResult(
                is_actionable=False, reason=f"Sender '{payload.sender}' is a bot."
            )

        # Check 2: Authorization (ALWAYS applies)
        # If the auth list is provided and not empty, enforce it.
        if self.authorized_users and payload.sender not in self.authorized_users:
            return TriageResult(
                is_actionable=False,
                reason=f"Sender '{payload.sender}' is not in the authorized users list.",
            )

        # --- CONTEXT BYPASS ---
        # If there are active candidate tasks for this issue/PR, bypass the strict body/mention
        # heuristics. Let the LLM Router determine relevance (allowing follow-up comments or UI button clicks).
        if has_active_tasks:
            return TriageResult(is_actionable=True)

        # Check 3: Empty body
        if not payload.body or not payload.body.strip():
            return TriageResult(
                is_actionable=False,
                reason="Payload body is empty or whitespace (and no active tasks).",
            )

        # Check 4: Mention Verification
        # Ensure the bot was actually invoked in the body text (excluding quotes/code blocks)
        mention_trigger = f"@{self.bot_name}"
        clean_body = _strip_markdown_quotes_and_code(payload.body)

        if mention_trigger not in clean_body:
            return TriageResult(
                is_actionable=False,
                reason=f"Body does not contain a valid mention trigger '{mention_trigger}' outside of quotes/code.",
            )

        # If it passes all heuristics, it's actionable!
        return TriageResult(is_actionable=True)
