#!/usr/bin/env python
"""
The Librarian — entry points for the CrewAI CLI and launch configurations.

    curate     →  curation only (prompt tuning)
    run_crew   →  full pipeline
    train      →  train the crew
    replay     →  replay from a specific task ID
    test       →  test and evaluate the crew
"""

import json
import sys
import warnings
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

from librarian.crew import LibrarianCrew
from librarian.tools.calibre_tool import get_log, is_in_library, reset_log

warnings.filterwarnings("ignore", category=SyntaxWarning, module="pysbd")
load_dotenv()


def _log_path(prefix: str) -> Path:
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    return log_dir / f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"


def _write_log(log_path: Path, result) -> None:
    """Write tool calls + final output to the run log, sorted by timestamp."""
    entries = list(get_log())
    entries.append({
        "timestamp": datetime.now().isoformat(),
        "type": "finish",
        "output": result.raw,
    })
    log_path.write_text(json.dumps(entries, indent=2))


def run():
    """Run the full pipeline."""
    reset_log()
    log_path = _log_path("run")
    result = LibrarianCrew().crew().kickoff()
    _write_log(log_path, result)
    print(f"\nFull step log: {log_path}")
    return result


def curate():
    """Run just the curation step. Useful for tuning the agent prompt."""
    reset_log()
    log_path = _log_path("curate")
    result = LibrarianCrew().curate().kickoff()
    _write_log(log_path, result)

    output = result.tasks_output[0].pydantic
    if output:
        print(f"\n=== TASTE SUMMARY ===\n{output.taste_summary}")

        _PLACEHOLDERS = {"title", "author", "genre", "reason", "", " "}
        good, bad = [], []
        for rec in output.recommendations:
            if rec.title.strip() in _PLACEHOLDERS or rec.author.strip() in _PLACEHOLDERS:
                bad.append(("placeholder", rec))
            elif is_in_library(rec.title):
                bad.append(("already owned", rec))
            else:
                good.append(rec)

        print(f"\n=== RECOMMENDATIONS ({len(good)} valid) ===")
        for i, rec in enumerate(good, 1):
            print(f"{i:2}. {rec.author} — {rec.title} [{rec.genre}]")
            print(f"    {rec.reason}")

        if bad:
            print(f"\n=== REJECTED ({len(bad)} entries stripped) ===")
            for reason, rec in bad:
                print(f"    [{reason}] {rec.author} — {rec.title}")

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
