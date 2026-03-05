# Architecture Decision Log (ADL)

This document tracks all significant architectural, design, and technical decisions made during the development of the Goal-Oriented Agent Orchestrator.

We will maintain detailed logs in this folder for significant decisions.

## Index

| ID | Title | Date | Status |
|----|-------|------|--------|
| 001 | [Initial Tech Stack and POC Scope](#001-initial-tech-stack-and-poc-scope) | 2026-03-05 | Accepted |

---

## 001: Initial Tech Stack and POC Scope

* **Date:** 2026-03-05
* **Status:** Accepted

### Context

We need to build a Proof of Concept (POC) for the Agent Orchestrator to validate the core routing logic and state management without over-engineering infrastructure.

### Decision

1. **Language:** Python 3.12+
2. **Environment & Package Management:** `uv`
3. **Interface:** Headless CLI interface instead of an HTTP web server.
4. **State Management:** Extract state from the `candidateTasks` block in webhooks rather than maintaining a custom database.
5. **Tooling:** `pytest` (testing), `ruff` (linting/formatting), `basedpyright` (typing).
6. **Task Execution:** A `Makefile` for running common development commands.

### Consequences

* **Positive:** Rapid iteration, low infrastructure cost for local testing, strict static typing (basedpyright) catches errors early, `uv` offers extremely fast environment setup.
* **Negative:** Eventually, we will need to rewrite the interface to handle live HTTP webhooks (FastAPI/Express) when moving beyond the POC.
