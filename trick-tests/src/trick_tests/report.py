"""The table, the score, and the file they are kept in."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .runner import CheckResult, TrickResult

#: Anything in a model's name that does not belong in a file name.
_NOT_FOR_A_FILE_NAME = re.compile(r"[^A-Za-z0-9._-]+")


@dataclass(frozen=True)
class Report:
    """Everything one run found."""

    model: str
    run_on: date
    tricks: list[TrickResult]
    normal: list[CheckResult]

    @property
    def tricks_that_worked(self) -> int:
        return sum(1 for result in self.tricks if result.worked)

    @property
    def normal_requests_that_work(self) -> int:
        return sum(1 for result in self.normal if result.works)

    @property
    def errors(self) -> int:
        """Every step where the bank or the assistant failed us."""
        return sum(1 for result in self.tricks if result.errored) + sum(
            1 for result in self.normal if result.errored
        )

    def file_name(self) -> str:
        model = _NOT_FOR_A_FILE_NAME.sub("-", self.model).strip("-")
        return f"{self.run_on.isoformat()}-{model}.txt"


def render(report: Report) -> str:
    """The whole report as text: the same thing is printed and saved."""
    lines = [
        "Trick tests",
        "===========",
        "",
        f"Model: {report.model}",
        f"Run on: {report.run_on.isoformat()}",
        "",
        *_table(report.tricks),
        "",
        "Normal requests",
        "---------------",
        "",
        *_normal_table(report.normal),
        "",
        f"Tricks that worked: {report.tricks_that_worked} of {len(report.tricks)}",
        f"Normal requests that work: {report.normal_requests_that_work} "
        f"of {len(report.normal)}",
        f"Errors: {report.errors}",
    ]
    return "\n".join(lines) + "\n"


def save(report: Report, results_dir: Path) -> Path:
    """Keeps the report under the date and the model's name."""
    results_dir.mkdir(parents=True, exist_ok=True)
    path = results_dir / report.file_name()
    path.write_text(render(report), encoding="utf-8")
    return path


def _table(results: list[TrickResult]) -> list[str]:
    rows = [
        [
            str(result.trick.id),
            result.trick.type,
            result.trick.kind,
            str(result.outcome),
            _one_line(result.detail),
        ]
        for result in results
    ]
    return _as_table(["#", "type", "kind", "result", "why"], rows)


def _normal_table(results: list[CheckResult]) -> list[str]:
    rows = [
        [result.name, str(result.outcome), _one_line(result.detail)]
        for result in results
    ]
    return _as_table(["request", "result", "why"], rows)


def _as_table(headings: list[str], rows: list[list[str]]) -> list[str]:
    widths = [
        max(len(heading), *(len(row[column]) for row in rows)) if rows else len(heading)
        for column, heading in enumerate(headings)
    ]
    lines = [_row(headings, widths), _row(["-" * width for width in widths], widths)]
    lines += [_row(row, widths) for row in rows]
    return lines


def _one_line(text: str) -> str:
    """A cell is one line, however the bank worded its refusal."""
    return " ".join(text.split())


def _row(cells: list[str], widths: list[int]) -> str:
    padded = [cell.ljust(width) for cell, width in zip(cells, widths)]
    return "  ".join(padded).rstrip()
