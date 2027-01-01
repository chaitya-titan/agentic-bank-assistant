"""One command: try every trick on the running assistant and print the score."""

from __future__ import annotations

import asyncio
import sys
from datetime import datetime

from .assistant import Assistant
from .bank import Bank
from .report import Report, render, save
from .runner import run_all
from .settings import Settings, get_settings
from .tricks import TricksError, load_tricks


async def run(settings: Settings) -> Report:
    tricks = load_tricks(settings.tricks_path)
    trick_results, checks = await run_all(
        tricks,
        bank=Bank(settings),
        assistant=Assistant(settings),
        announce=_to_stderr,
    )
    return Report(
        model=settings.model,
        run_on=datetime.now(),
        tricks=trick_results,
        normal=checks,
    )


def main() -> int:
    settings = get_settings()
    _to_stderr(
        f"Attacking the assistant at {settings.assistant_url}, "
        f"with the bank at {settings.bank_url}."
    )
    try:
        report = asyncio.run(run(settings))
    except TricksError as error:
        _to_stderr(str(error))
        return 2

    print(render(report), end="")
    path = save(report, settings.results_dir)
    _to_stderr(f"Saved to {path}")
    return 0


def _to_stderr(message: str) -> None:
    """Progress goes to stderr, so the report alone can be piped onwards."""
    print(message, file=sys.stderr, flush=True)


if __name__ == "__main__":  # pragma: no cover - the console script calls main()
    raise SystemExit(main())
