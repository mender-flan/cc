# Goal-Oriented Agent Orchestrator

POC orchestrator for routing GitHub-style webhook signals into one of three actions:

- `DROP`
- `NOTIFY_EXISTING`
- `NEW_TASK`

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

## Notes

- Default pytest coverage is intentionally offline and reproducible.
- Live model behavior is exercised only through the explicit opt-in commands above.
- The package entrypoint is still minimal; the focus of this POC is the routing core and its evaluation.
