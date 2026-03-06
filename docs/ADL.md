<!-- markdownlint-disable MD024 MD060 -->
# Architecture Decision Log (ADL)

This document tracks all significant architectural, design, and technical decisions made during the development of the Goal-Oriented Agent Orchestrator.

We will maintain detailed logs in this folder for significant decisions.

## Index

| ID | Title | Date | Status |
|----|-------|------|--------|
| 001 | [Initial Tech Stack and POC Scope](#001-initial-tech-stack-and-poc-scope) | 2026-03-05 | Accepted |
| 002 | [Core System Interface Design](#002-core-system-interface-design) | 2026-03-06 | Accepted |
| 003 | [Deterministic Triage Ruleset](#003-deterministic-triage-ruleset) | 2026-03-06 | Accepted |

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

---

## 004 State Retrieval & Pass-Through Mapping

* **Date:** 2026-03-06
* **Status:** Accepted

### Context

### Context

Phase 4 implementation of Layer 2 (Retriever).

* In a production environment, this layer performs a database/vector lookup to find any active orchestrated agents working on the related webhook target (e.g., matching the PR or Issue ID).
* For this POC, the `sample_webhook_payloads.json` fixture dynamically injects context directly into the `candidateTasks` array.

### Decision

The Retriever was built as a purely deterministic pass-through mapping layer. Layer 2 does not use AI; it simply extracts `payload.candidate_tasks` and enforces Pydantic formatting to ensure clean context for Layer 3. The `CandidateTask` model was heavily nested to accurately mirror the raw JSON payload syntax.

---

## 005 The LLM Router (Layer 3)

* **Date:** 2026-03-06
* **Status:** Accepted

### Context

Phase 5 implementation of the AI brain.

### Decision

1. We used OpenAI's `beta.chat.completions.parse` method to take advantage of **Structured Outputs**.
2. Configuration (like `OPENAI_API_KEY`) is strictly managed via `pydantic-settings` to enforce type safety on environment variables.

### Rationale

By passing our Phase 2 Pydantic `RoutingDecision` model directly into the OpenAI client, we mathematically guarantee that the LLM response will adhere strictly to our schema. This eliminates the need for messy regex parsing, JSON patching, or fallback loops in the orchestrator pipeline.

---

## 006 The Dispatcher (Layer 4)

## Phase 6: Layer 4 - The Dispatcher

**Context:** The LLM Router emits structured JSON describing what the active backend *should* do, but we need a formalized seam between the reasoning engine and the actual system executing side-effects (e.g. creating issues, tagging users, spinning up agent jobs).
**Decision:** We define an abstract `DispatcherLayer` interface that accepts the validated `SystemAnalysis` output and translates the `RoutingAction` Enum into concrete backend commands.
**Rationale:** This decoupling ensures the core prompt engineering can evolve independently of the backend SDK definitions, and allows the Orchestrator to easily support multiple platforms (Slack, JIRA, GitHub) by just injecting a new Dispatcher layer implementation.

## Phase 7: Antifragility - Debouncing and Synthesis

**Context:** Users often fire multiple rapid, sometimes contradictory comments in succession (e.g. "Do X", "Wait no, do Y", "Actually X was right but use Z"). Processing these synchronously through the Orchestrator would result in thrashing the active worker agents.
**Decision:** We introduce a stateful `Debouncer` queue *before* the Orchestrator pipeline. It temporarily batches incoming `WebhookPayload`s logically by their `source_type` and `sender` (target entity ID). After a brief window, it flushes the queue, chronologically concatenating the message bodies into a single, synthesized payload.
**Rationale:** The LLM Router's `SystemAnalysis` schema is already explicitly designed to detect noise and synthesize ambiguous tasks. By grouping the webhooks first, we offload the difficult task of reconciling contradictory statements to the LLM layer, turning a fragile architectural race condition into a robust design pattern.

---

## 002: Core System Interface Design

* **Date:** 2026-03-06
* **Status:** Accepted

### Context

We needed to define the fundamental abstract contracts (Interfaces) and data structures (`models.py`) that stitch the Orchestrator together, while ensuring future AI agents can easily parse and understand the code.

### Decision

1. **Structural Typing:** Used Python `Protocol` instead of inheritance (`ABC`) to define layer boundaries (Triage, Retriever, Router, Dispatcher). This maximizes flexibility without forcing tight coupling.
2. **Pydantic Validation:** All data boundaries (`WebhookPayload`, `CandidateTask`, `RoutingDecision`) are strictly validated via Pydantic up front.
3. **Layer 1 Early-Exit (Drop Fast-Path):** Non-actionable signals caught by the Triage layer return `None` immediately, bypassing the `ActionDispatcher` entirely. Note: This technically differs from the original design doc (which implied the dispatcher handles `DROP`), but it significantly reduces latency and complexity overhead for obvious noise/loop events.
4. **AI-Targeted Documentation:** Source code explicitly references sections of `docs/initial_design_doc.md` via comments where architectural constraints apply.

### Consequences

* **Positive:** Complete decoupling allows arbitrary mock implementations, achieving 100% test coverage easily. AI agents map the code back to theory seamlessly. Fast-pathing Layer 1 prevents unnecessary dispatcher logic.
* **Negative:** The Action Dispatcher is not a true single-sink for all logging; Layer 1 drops must handle their own internal logging, distributing observability across the layers slightly.

---

## 003: Deterministic Triage Ruleset

* **Date:** 2026-03-06
* **Status:** Accepted

### Context

We needed to implement the `TriageLayer` (Layer 1) to act as an incredibly fast hardware-level block against noise, loops, and unauthenticated users to avoid burning LLM compute budget on irrelevant webhooks.

### Decision

Implemented `DeterministicTriageLayer` with four strict rules evaluated sequentially:

1. **Empty Body Check:** Immediate drop for payloads with no meaningful text.
2. **Bot Loop Preventer:** Immediate drop if the sender ends with `[bot]` or equals the orchestrator's configured `bot_name`. This eliminates infinite webhook echo loops.
3. **Explicit Mention Check:** The bot MUST be explicitly `@` mentioned in the body string to be considered actionable. We do not passively read traffic for intent detection in Layer 1.
4. **Hardcoded Authorization:** Accepts an injected list of `authorized_users`. If the list is empty, it fails open (allow all non-bots). If provided, it acts as a strict allowlist.

### Consequences

* **Positive:** Guaranteed zero LLM spend on noise. Simple to test. Extensible rule chain.
* **Negative:** Triage is extremely rigid. A user misspelling `@charlie-bot` will be dropped silently without any LLM fallback attempt.

---

## Phase 9: Architecture and Security Review Insights

**Context:** Over the course of the POC, we built a fully deterministically routed framework backed by OpenAI's structured outputs.
**Decision:** We conducted a final codebase review and Red-Team adversarial test suite (`test_red_team.py`).
**Rationale:** It is crucial to document the known security boundaries and future scaling bottlenecks before concluding the POC.

1. **Adversarial Resilience (Prompt Injection):** The current `OpenAIRouterLayer` leverages the beta `client.beta.chat.completions.parse` with a Pydantic `RoutingDecision` model. Because the schema is strictly enforced down to the OpenAI tokenizer, the system is mathematically immune to classic prompt injections that attempt to force the bot to execute bash ("rm -rf /") or output its system prompt. Any unrecognized intent is just safely classified into `action: NEW_TASK` or `action: DROP`.
2. **Debouncer Scalability Risk:** The `Debouncer` class built in Phase 7 uses an in-memory `dict`. For a single-process deployment, this is fine. If the POC scales to a multi-instance Kubernetes deployment, webhooks for the same PR might hit different pods, preventing debouncing. Future work should abstract `Debouncer`'s storage to use a distributed cache like Redis (`SETEX`, `APPEND`).
3. **LLM Vendor Lock-in:** The system is currently deeply coupled to OpenAI's structured outputs SDK. If we migrate to Anthropic/Claude, we will need to rewrite the prompt to use XML schema definitions or standard JSON repair loops, which may reduce reliability compared to the current mathematical assurance.
