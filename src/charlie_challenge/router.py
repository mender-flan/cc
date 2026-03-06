import logging
import json
from openai import OpenAI
from pydantic import ValidationError

from charlie_challenge.models import WebhookPayload, CandidateTask, RoutingDecision
from charlie_challenge.interfaces import RouterLayer
from charlie_challenge.settings import config
from charlie_challenge.prompts import ROUTER_SYSTEM_PROMPT

logger = logging.getLogger(__name__)


class OpenAIRouterLayer(RouterLayer):
    """
    Layer 3: The LLM Router (The Brain).

    Uses OpenAI's Structured Outputs feature to deterministically map a
    WebhookPayload and list of CandidateTasks to the strict `RoutingDecision`
    JSON contract.
    """

    client: OpenAI
    model: str

    def __init__(self, client: OpenAI | None = None) -> None:
        # Allow injecting a custom/mock client, otherwise build from settings
        self.client = client or OpenAI(api_key=config.openai_api_key)
        self.model = config.openai_model

    def route(  # pyright: ignore[reportImplicitOverride]
        self, payload: WebhookPayload, candidates: list[CandidateTask]
    ) -> RoutingDecision:

        logger.info(
            f"Routing payload targeting {len(candidates)} candidate tasks through LLM..."
        )

        # We must serialize the Pydantic models to JSON to feed into the prompt safely
        payload_json = payload.model_dump_json(indent=2)
        candidates_json = json.dumps([c.model_dump() for c in candidates], indent=2)

        user_message = f"""
        # INCOMING WEBHOOK PAYLOAD
        ```json
        {payload_json}
        ```
        
        # ACTIVE CANDIDATE TASKS
        ```json
        {candidates_json}
        ```
        """

        try:
            # We use the beta parse method to natively map the completion to our Pydantic schema
            response = self.client.beta.chat.completions.parse(
                model=self.model,
                messages=[
                    {"role": "system", "content": ROUTER_SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
                response_format=RoutingDecision,
                temperature=0.0,  # zero-temp for deterministic routing
            )

            decision = response.choices[0].message.parsed

            # The .parsed output can occasionally be None if the model literally refused,
            # though extremely rare with Structured Outputs and temperature 0.
            if not decision:
                logger.error("LLM refused to output a valid RoutingDecision block.")
                raise ValueError("OpenAI returned a None parsed decision.")

            logger.info(f"LLM routed decision: {decision.routing_decision.action}")
            return decision

        except ValidationError as e:
            # Reached if OpenAI somehow broke the strict schema guarantee
            logger.error(f"Failed to validate LLM output against RoutingDecision: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error during LLM routing: {e}")
            raise
