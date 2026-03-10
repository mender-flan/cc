import argparse
import json
import logging
import sys
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path
from typing import cast

from pydantic import ValidationError

from charlie_challenge.app import OrchestratorApp
from charlie_challenge.dispatcher import EventDispatcherLayer
from charlie_challenge.models import DispatchResult, WebhookPayload
from charlie_challenge.retriever import PayloadRetrieverLayer
from charlie_challenge.triage import DeterministicTriageLayer


def build_default_app() -> OrchestratorApp:
    """
    Build the production-facing POC app wiring.

    Imports the OpenAI router lazily so CLI help and offline tests do not
    require OpenAI credentials until the app is actually executed.
    """
    from charlie_challenge.router import OpenAIRouterLayer
    from charlie_challenge.settings import get_settings

    settings = get_settings()

    return OrchestratorApp(
        triage_layer=DeterministicTriageLayer(
            bot_name=settings.bot_name,
            authorized_users=settings.authorized_users,
        ),
        retriever_layer=PayloadRetrieverLayer(),
        router_layer=OpenAIRouterLayer(),
        dispatcher=EventDispatcherLayer(),
    )


def _read_payload_text(payload_path: str | None) -> str:
    if payload_path is None or payload_path == "-":
        return sys.stdin.read()

    return Path(payload_path).read_text(encoding="utf-8")


def load_payload(payload_path: str | None) -> WebhookPayload:
    payload_text = _read_payload_text(payload_path).strip()
    if not payload_text:
        raise ValueError("No payload JSON provided.")

    payload_data = cast(object, json.loads(payload_text))
    return WebhookPayload.model_validate(payload_data)


def _serialize_result(result: DispatchResult | None) -> dict[str, object]:
    if result is None:
        return {"status": "DROPPED"}

    return asdict(result)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="charlie-challenge",
        description=(
            "Run the goal-oriented orchestrator against a single webhook payload."
        ),
    )
    _ = parser.add_argument(
        "payload",
        nargs="?",
        default="-",
        help="Path to a WebhookPayload JSON file. Use '-' or omit to read stdin.",
    )
    _ = parser.add_argument(
        "--log-level",
        default="WARNING",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Python logging level for the orchestrator run.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    payload_path = cast(str | None, args.payload)
    log_level_name = cast(str, args.log_level)
    log_levels: dict[str, int] = {
        "DEBUG": logging.DEBUG,
        "INFO": logging.INFO,
        "WARNING": logging.WARNING,
        "ERROR": logging.ERROR,
        "CRITICAL": logging.CRITICAL,
    }

    logging.basicConfig(level=log_levels[log_level_name])

    try:
        payload = load_payload(payload_path)
        app = build_default_app()
        result = app.process_webhook(payload)
    except FileNotFoundError as exc:
        missing_filename = cast(str | None, exc.filename)
        missing_path = missing_filename or payload_path or "<stdin>"
        parser.exit(2, f"Payload file not found: {missing_path}\n")
    except json.JSONDecodeError as exc:
        parser.exit(2, f"Invalid JSON payload: {exc}\n")
    except ValidationError as exc:
        parser.exit(2, f"Input or configuration validation failed: {exc}\n")
    except ValueError as exc:
        parser.exit(2, f"{exc}\n")

    print(json.dumps(_serialize_result(result), indent=2))
    return 0


__all__ = ["build_default_app", "load_payload", "main"]
