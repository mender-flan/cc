from charlie_challenge.models import WebhookPayload, CandidateTask
from charlie_challenge.retriever import PayloadRetrieverLayer


def test_retriever_empty_candidates():
    retriever = PayloadRetrieverLayer()
    payload = WebhookPayload(
        source_type="github_issue", sender="human_user", body="hello", candidateTasks=[]
    )

    candidates = retriever.extract_candidates(payload)
    assert candidates == []
    assert len(candidates) == 0


def test_retriever_extracts_candidates():
    retriever = PayloadRetrieverLayer()

    # Using the python dict representation since candidateTasks is aliased to candidate_tasks internally
    payload = WebhookPayload(
        source_type="github_issue",
        sender="human_user",
        body="update on the auth flow?",
        candidateTasks=[
            {"id": "agent_alpha", "status": "running"}  # pyright: ignore[reportArgumentType]
        ],
    )

    candidates = retriever.extract_candidates(payload)
    assert len(candidates) == 1
    assert isinstance(candidates[0], CandidateTask)
    assert candidates[0].id == "agent_alpha"
    assert candidates[0].status == "running"
