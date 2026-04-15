#!/usr/bin/env python
"""
The Librarian — entry points for the CrewAI CLI and launch configurations.

    crewai run          →  full pipeline
    crewai run curate   →  curation only (prompt tuning)
    crewai replay       →  replay from a specific task ID
    crewai train        →  train the crew
    crewai test         →  test and evaluate the crew
"""

import json
import sys
import warnings
from datetime import datetime
from pathlib import Path

warnings.filterwarnings("ignore", category=SyntaxWarning, module="pysbd")

from librarian.crew import LibrarianCrew


def _make_step_callback(log_path: Path):
    """Logs each agent step to a JSON file for post-run inspection."""
    steps = []

    def callback(step_output):
        entry = {"timestamp": datetime.now().isoformat()}

        # AgentAction (mid-run tool call)
        if hasattr(step_output, "tool"):
            entry.update({
                "type": "action",
                "agent": getattr(step_output, "agent", "unknown"),
                "tool": step_output.tool,
                "tool_input": getattr(step_output, "tool_input", None),
                "output": str(getattr(step_output, "observation", "")),
            })
        # AgentFinish (final answer)
        else:
            entry.update({
                "type": "finish",
                "agent": getattr(step_output, "agent", "unknown"),
                "output": str(getattr(step_output, "output", step_output)),
            })

        steps.append(entry)
        log_path.write_text(json.dumps(steps, indent=2))

    return callback


def _log_path(prefix: str) -> Path:
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    return log_dir / f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"


def run():
    """Run the full pipeline."""
    log_path = _log_path("run")
    result = (
        LibrarianCrew()
        .crew()
        .kickoff(inputs={}, callbacks={"step_callback": _make_step_callback(log_path)})
    )
    print(f"\nFull step log: {log_path}")
    return result


def curate():
    """Run just the curation step. Useful for tuning the agent prompt."""
    log_path = _log_path("curate")
    librarian = LibrarianCrew()
    crew = librarian.curate()
    crew.step_callback = _make_step_callback(log_path)

    result = crew.kickoff()

    output = result.tasks_output[0].pydantic
    if output:
        print(f"\n=== TASTE SUMMARY ===\n{output.taste_summary}")
        print("\n=== RECOMMENDATIONS ===")
        for i, rec in enumerate(output.recommendations, 1):
            print(f"{i:2}. {rec.author} — {rec.title} [{rec.genre}]")
            print(f"    {rec.reason}")
    print(f"\nFull step log: {log_path}")
    return result


def train():
    """Train the crew for a given number of iterations."""
    try:
        LibrarianCrew().crew().train(
            n_iterations=int(sys.argv[1]),
            filename=sys.argv[2],
            inputs={},
        )
    except Exception as e:
        raise Exception(f"An error occurred while training the crew: {e}")


def replay():
    """Replay the crew execution from a specific task."""
    try:
        LibrarianCrew().crew().replay(task_id=sys.argv[1])
    except Exception as e:
        raise Exception(f"An error occurred while replaying the crew: {e}")


def test():
    """Test the crew execution and return the results."""
    try:
        LibrarianCrew().crew().test(
            n_iterations=int(sys.argv[1]),
            eval_llm=sys.argv[2],
            inputs={},
        )
    except Exception as e:
        raise Exception(f"An error occurred while testing the crew: {e}")
