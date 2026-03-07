from typing import Any, Literal
from pydantic import BaseModel, Field
from dataclasses import dataclass

# -----------------------------------------------------------------------------
# 1. Payload & Context Models
# -----------------------------------------------------------------------------


class CandidateTaskMessageContent(BaseModel):
    type: str
    text: str


class CandidateTaskMessage(BaseModel):
    content: list[CandidateTaskMessageContent]


class CandidateTask(BaseModel):
    """
    Represents an active agent's state. Extracted from the webhook payload's
    `candidateTasks` array for the POC.
    """

    id: str = Field(..., description="Unique identifier for the active agent/task.")
    status: str = Field(
        default="unknown", description="The current execution state (e.g., 'running')."
    )
    message: CandidateTaskMessage | None = Field(
        default=None,
        description="The textual representation of the agent's goal and context.",
    )


class WebhookPayload(BaseModel):
    """
    The incoming raw event (e.g., GitHub issue comment, PR review).
    Includes the sender's identity, the message body, and the candidate tasks.
    """

    source_type: str = Field(
        ..., description="e.g., 'github_issue_comment', 'pr_review'"
    )
    sender: str = Field(..., description="The user who triggered the webhook.")
    body: str = Field(
        ..., description="The raw unformatted text/payload from the user."
    )
    thread_id: str | None = Field(
        default=None,
        description="The unique identifier for the thread (e.g. repo/issue_number).",
    )
    candidate_tasks: list[CandidateTask] = Field(
        default_factory=list,
        alias="candidateTasks",
        description="List of active tasks that could potentially be related to this webhook.",
    )
    raw_data: dict[str, Any] = Field(  # pyright: ignore[reportExplicitAny]
        default_factory=dict,
        description="The full, unparsed JSON payload for fallback.",
    )


# -----------------------------------------------------------------------------
# 2. Inter-Layer Results
# (See: docs/initial_design_doc.md -> Section 6. The LLM Decision Contract)
# -----------------------------------------------------------------------------


class TriageResult(BaseModel):
    """
    The output of the Triage Layer (The Bouncer).
    Determines if the payload is actionable before wasting LLM compute.
    """

    is_actionable: bool
    reason: str | None = None


class SystemAnalysis(BaseModel):
    """
    Part of the LLM Routing Decision. Contains the AI's understanding
    of the signal, security checks, and noise assessment.
    """

    signal_intent: str
    is_authorized: bool = Field(..., description="Security check from LLM perspective.")
    contains_prompt_injection: bool
    risk_rationale: str
    is_noisy: bool
    requires_synthesis: bool


class ParetoTradeoffEvaluation(BaseModel):
    """
    Part of the LLM Routing Decision. Contains the AI's step-by-step
    analysis of the trade-off matrix.
    """

    target_candidate_id: str | None
    state_alignment: Literal["identical", "clarification", "adjacent", "orthogonal"]
    stability_impact: str
    code_quality_impact: str
    interaction_value: str


class RoutingAction(BaseModel):
    """
    The final actionable instruction from the LLM Router.
    """

    action: Literal["DROP", "NOTIFY_EXISTING", "NEW_TASK"]
    task_id: str | None = Field(
        None, description="The target candidate ID, if applicable."
    )
    synthesized_payload: str | None = Field(
        None, description="A cleaned delta for the worker agent, if applicable."
    )


class RoutingDecision(BaseModel):
    """
    The strict JSON output from the Layer 3 LLM Router.
    """

    system_analysis: SystemAnalysis
    pareto_tradeoff_evaluation: ParetoTradeoffEvaluation
    routing_decision: RoutingAction


@dataclass
class DispatchResult:
    """
    The absolute final output of the Orchestrator pipeline.
    Represents the literal action taken against the backend system.
    """

    status: str  # "DROPPED", "NOTIFIED", "QUEUED"
    job_id: str | None = None
    target_agent_id: str | None = None
