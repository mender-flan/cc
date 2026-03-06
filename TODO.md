# Project TODOs: Goal-Oriented Agent Orchestrator

This document outlines the initial tasks required to build the Agent Orchestrator as described in the architecture design. These items are designed to map roughly onto issue tracker items.

**IMPORTANT WORKFLOW RULE**: Before beginning ANY new phase, you must create and checkout a new git branch for that phase (e.g., `git checkout -b phase-2-core-design`).

## Phase 1: Project Setup & Foundation

- [x] Choose a tech stack (e.g., language, CLI framework)
- [x] Set up the development environment (linting, testing framework, formatting)
- [x] Initialize Git repository structure and define branching strategy
- [x] Set up CI/CD pipeline basics (e.g., running tests on PR)

## Phase 2: Core System Design

- [x] Define the core system interfaces and abstractions
- [x] 🛑 STOP AND SYNC: Review Phase 2 with user

## Phase 3: Layer 1 - Deterministic Triage (The Bouncer)

- [ ] Define webhook event schemas (e.g., GitHub issue comments, PR reviews)
- [ ] Create a CLI interface to accept incoming webhook payloads (via file or stdin)
- [x] Implement fast, non-LLM heuristic checks (authorization, bot-mention verification)
- [x] Implement noise and loop filtering (drop known bot-to-bot loop patterns)
- [x] Write unit tests for Layer 1 filtering logic
- [x] Phase Wrap-up: AI-Readability Refactor Pass (Comments & Doc pointers)
- [x] Phase Wrap-up: Ensure 100% Core Test Coverage
- [x] Phase Wrap-up: Update Architecture Decision Log (ADL)
- [x] 🛑 STOP AND SYNC: Review Phase 3 with user

## Phase 4: Layer 2 - State Mapping (The Retriever)

*Note: Ensure `test_sample_payloads.py` continues to pass as we implement this layer, adding checks for CandidateTasks correlation.*

- [ ] Define data models for incoming messages, focusing on the `candidateTasks` field
- [ ] Implement logic to extract `candidateTasks` from the webhook payload to determine the active state
- [ ] Implement evaluation logic to map the incoming signal to the provided `candidateTasks`
- [ ] Write tests to verify state mapping and extraction accuracy
- [ ] Phase Wrap-up: AI-Readability Refactor Pass
- [ ] Phase Wrap-up: Ensure 100% Core Test Coverage
- [ ] Phase Wrap-up: Update Architecture Decision Log (ADL)
- [ ] 🛑 STOP AND SYNC: Review Phase 4 with user

## Phase 5: Layer 3 - The LLM Router (The Brain)

- [ ] Define the strict JSON schema for the LLM output (as specified in the design doc)
- [ ] Integrate with an LLM provider (e.g., OpenAI, Anthropic, Gemini)
- [ ] Design and implement the Chain-of-Thought prompting strategy based on the routing decision matrix
- [ ] Implement logic to perform the LLM call, parse the JSON, and validate the decision contract
- [ ] Create unit tests for Layer 3's prompt generation and response parsing
- [ ] Phase Wrap-up: AI-Readability Refactor Pass
- [ ] Phase Wrap-up: Ensure 100% Core Test Coverage
- [ ] Phase Wrap-up: Update Architecture Decision Log (ADL)
- [ ] 🛑 STOP AND SYNC: Review Phase 5 with user

## Phase 6: Antifragility - Debouncing & Synthesis

- [ ] Implement a temporal windowing/debouncing mechanism for incoming webhooks on the same issue
- [ ] Create the logic to bundle rapidly-fired comments and synthesize them into a single "goal delta"
- [ ] Test the debouncing behavior to ensure it prevents duplicate agent notifications
- [ ] Phase Wrap-up: AI-Readability Refactor Pass
- [ ] Phase Wrap-up: Ensure 100% Core Test Coverage
- [ ] Phase Wrap-up: Update Architecture Decision Log (ADL)
- [ ] 🛑 STOP AND SYNC: Review Phase 6 with user

## Phase 7: Action Execution & Dispatch

- [ ] Implement the `DROP` action handler (logging and observability)
- [ ] Implement the `NOTIFY_EXISTING` action handler (appending the signal/delta to an active agent's context)
- [ ] Implement the `NEW_TASK` action handler (queueing a new environment/agent to be spawned)
- [ ] Phase Wrap-up: AI-Readability Refactor Pass
- [ ] Phase Wrap-up: Ensure 100% Core Test Coverage
- [ ] Phase Wrap-up: Update Architecture Decision Log (ADL)
- [ ] 🛑 STOP AND SYNC: Review Phase 7 with user

## Phase 8: Rigorous Evaluation & Testing

- [ ] Build evaluation dataset: Category A (State Collisions & Boundaries)
- [ ] Build evaluation dataset: Category B (Volatility & Input Synthesis)
- [ ] Build evaluation dataset: Category C (Security, Safety & Prompt Injection)
- [ ] Implement an automated evaluation runner to test the orchestrator's routing decisions against the datasets
- [ ] Phase Wrap-up: AI-Readability Refactor Pass
- [ ] Phase Wrap-up: Ensure 100% Core Test Coverage
- [ ] Phase Wrap-up: Update Architecture Decision Log (ADL)
- [ ] 🛑 STOP AND SYNC: Review Phase 8 with user
