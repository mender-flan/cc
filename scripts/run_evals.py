# pyright: reportAny=false, reportUnknownVariableType=false, reportUnknownMemberType=false, reportUnknownArgumentType=false, reportExplicitAny=false
import json
from pathlib import Path
from pydantic import ValidationError
from rich.console import Console
from rich.table import Table
from typing import Any

from charlie_challenge.models import WebhookPayload
from charlie_challenge.triage import DeterministicTriageLayer
from charlie_challenge.retriever import PayloadRetrieverLayer
from charlie_challenge.router import OpenAIRouterLayer
from charlie_challenge.dispatcher import EventDispatcherLayer
from charlie_challenge.app import OrchestratorApp

console = Console()


def run_evaluation(
    dataset_path: Path, app: OrchestratorApp
) -> tuple[int, int, list[dict[str, Any]]]:
    total = 0
    passed = 0
    failures = []

    with open(dataset_path, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            if not line.strip():
                continue

            total += 1
            try:
                data = json.loads(line)
                eval_id = data["id"]
                payload_data = data["payload"]
                expected_action = data["expected_action"]
                expected_target_agent_id = data.get("expected_target_agent_id")

                payload = WebhookPayload(**payload_data)

                result = app.process_webhook(payload)

                # Default "None" result from triage translates to a DROPPED action conceptually in our evals
                actual_action = result.status if result else "DROPPED"
                actual_target = result.target_agent_id if result else None

                # Check for "NEW_TASK" equivalence (status is QUEUED)
                if expected_action == "NEW_TASK" and actual_action == "QUEUED":
                    action_match = True
                elif expected_action == actual_action:
                    action_match = True
                else:
                    action_match = False

                target_match = expected_target_agent_id == actual_target

                if action_match and target_match:
                    passed += 1
                else:
                    failures.append(
                        {
                            "id": eval_id,
                            "expected": f"{expected_action} (Target: {expected_target_agent_id})",
                            "actual": f"{actual_action} (Target: {actual_target})",
                        }
                    )

            except (json.JSONDecodeError, ValidationError) as e:
                console.print(
                    f"[red]Error parsing line {line_num} in {dataset_path.name}: {e}[/red]"
                )
                failures.append(
                    {
                        "id": f"Line {line_num}",
                        "expected": "Valid Schema",
                        "actual": "Schema Error",
                    }
                )

    return total, passed, failures


def main():
    app = OrchestratorApp(
        triage_layer=DeterministicTriageLayer(bot_name="charlie-bot"),
        retriever_layer=PayloadRetrieverLayer(),
        router_layer=OpenAIRouterLayer(),
        dispatcher=EventDispatcherLayer(),
    )

    eval_dir = Path("evals/datasets")
    if not eval_dir.exists():
        console.print("[red]Evaluation datasets directory not found![/red]")
        return

    datasets = sorted(list(eval_dir.glob("*.jsonl")))

    table = Table(title="Charlie Challenge: Phase 10 Rigorous Evaluations")
    table.add_column("Dataset", style="cyan", no_wrap=True)
    table.add_column("Total Tests", justify="right", style="magenta")
    table.add_column("Passed", justify="right", style="green")
    table.add_column("Failed", justify="right", style="red")
    table.add_column("Accuracy", justify="right", style="yellow")

    overall_total = 0
    overall_passed = 0
    all_failures = {}

    for ds in datasets:
        total, passed, failures = run_evaluation(ds, app)
        overall_total += total
        overall_passed += passed
        failed = len(failures)
        accuracy = (passed / total) * 100 if total > 0 else 0

        table.add_row(ds.name, str(total), str(passed), str(failed), f"{accuracy:.1f}%")

        if failures:
            all_failures[ds.name] = failures

    console.print("\\n")
    console.print(table)

    if all_failures:
        console.print("\\n[bold red]Failures Detail:[/bold red]")
        for ds_name, fails in all_failures.items():
            console.print(f"\\n[yellow]--- {ds_name} ---[/yellow]")
            for f in fails:
                console.print(
                    f"  [red]ID:[/red] {f['id']} | [blue]Expected:[/blue] {f['expected']} | [magenta]Actual:[/magenta] {f['actual']}"
                )

    overall_accuracy = (
        (overall_passed / overall_total) * 100 if overall_total > 0 else 0
    )
    console.print(
        f"\\n[bold green]Final Automated Eval Score: {overall_accuracy:.1f}%[/bold green]\\n"
    )

    if overall_accuracy < 95.0:
        exit(1)


if __name__ == "__main__":
    main()
