import io
import json
import sys
from pathlib import Path

import pytest

import charlie_challenge
from charlie_challenge.models import DispatchResult, WebhookPayload


class StubApp:
    def __init__(self, result: DispatchResult | None) -> None:
        self.result: DispatchResult | None = result
        self.seen_payload: WebhookPayload | None = None

    def process_webhook(self, payload: WebhookPayload) -> DispatchResult | None:
        self.seen_payload = payload
        return self.result


def test_cli_processes_payload_file(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
):
    payload_path = tmp_path / "payload.json"
    _ = payload_path.write_text(
        json.dumps(
            {
                "source_type": "github_issue",
                "sender": "alice",
                "body": "@charlie-bot please review this",
                "candidateTasks": [],
            }
        ),
        encoding="utf-8",
    )

    stub_app = StubApp(DispatchResult(status="QUEUED", job_id="job_123"))
    monkeypatch.setattr(charlie_challenge, "build_default_app", lambda: stub_app)

    exit_code = charlie_challenge.main([str(payload_path)])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert stub_app.seen_payload is not None
    assert stub_app.seen_payload.sender == "alice"
    assert json.loads(captured.out) == {
        "status": "QUEUED",
        "job_id": "job_123",
        "target_agent_id": None,
    }


def test_cli_reads_payload_from_stdin(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
):
    payload_text = json.dumps(
        {
            "source_type": "github_issue",
            "sender": "bob",
            "body": "@charlie-bot summarize this issue",
            "candidateTasks": [],
        }
    )
    monkeypatch.setattr(sys, "stdin", io.StringIO(payload_text))

    stub_app = StubApp(None)
    monkeypatch.setattr(charlie_challenge, "build_default_app", lambda: stub_app)

    exit_code = charlie_challenge.main([])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert stub_app.seen_payload is not None
    assert stub_app.seen_payload.sender == "bob"
    assert json.loads(captured.out) == {"status": "DROPPED"}


def test_cli_rejects_missing_payload_file(capsys: pytest.CaptureFixture[str]):
    with pytest.raises(SystemExit) as exc_info:
        _ = charlie_challenge.main(["does-not-exist.json"])

    captured = capsys.readouterr()

    assert exc_info.value.code == 2
    assert "Payload file not found" in captured.err
