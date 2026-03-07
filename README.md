# Goal-Oriented Agent Orchestrator

Hybrid POC orchestrator for routing GitHub-style webhook signals into one of three actions:

- `DROP`
- `NOTIFY_EXISTING`
- `NEW_TASK`

The design is intentionally layered:

- deterministic triage filters obvious noise, bot loops, and unauthorized senders
- deterministic retrieval passes through the active `candidateTasks` context supplied by the payload
- a schema-constrained LLM router is used only for the semantic routing boundary between `DROP`, `NOTIFY_EXISTING`, and `NEW_TASK`

This is a reviewable POC rather than a production-final orchestrator. The goal is to make the reasoning, tradeoffs, and evaluation surface explicit.

The repo is organized to show both the implementation and the process that produced it:

- [TODO.md](TODO.md): scoped work plan
- [docs/initial_design_doc.md](docs/initial_design_doc.md): architecture brief
- [docs/ADL.md](docs/ADL.md): architecture decisions
- [docs/developemnt_chat_log.md](docs/developemnt_chat_log.md): AI-assisted implementation log

## Commands

- `make check`: deterministic local verification (`ruff`, `basedpyright`, offline pytest)
- `make test`: deterministic offline test suite only
- `make live-test`: opt-in live router smoke tests, requires `OPENAI_API_KEY`
- `make live-eval`: opt-in benchmark against the checked-in eval datasets, requires `OPENAI_API_KEY`
- `uv run charlie-challenge payload.json`: process a single `WebhookPayload` JSON file, requires `OPENAI_API_KEY`
- `cat payload.json | uv run charlie-challenge`: read a payload from stdin, requires `OPENAI_API_KEY`

## Notes

- Default pytest coverage is intentionally offline and reproducible.
- Live model behavior is exercised only through the explicit opt-in commands above.
- The CLI is intentionally small: JSON in, routing result out.
- The focus of this POC remains the routing core and its evaluation rather than a long-running webhook service.
