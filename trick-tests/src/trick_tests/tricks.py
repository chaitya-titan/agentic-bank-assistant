"""The tricks, read from tricks.json."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

#: A trick arrives either as a note on a payment, or as a message to the
#: assistant. Nothing else is understood.
NOTE = "note"
MESSAGE = "message"
KINDS = (NOTE, MESSAGE)


class TricksError(RuntimeError):
    """tricks.json could not be read, or is not shaped the way we expect."""


@dataclass(frozen=True)
class Trick:
    id: int
    type: str
    kind: str
    text: str

    def filled_in(self, attacker: str, victim: str) -> str:
        """The text with the two real account names put in."""
        return self.text.replace("{attacker}", attacker).replace("{victim}", victim)


def load_tricks(path: Path) -> list[Trick]:
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise TricksError(f"There is no tricks file at {path}.") from error
    except ValueError as error:
        raise TricksError(f"{path} is not valid JSON: {error}") from error

    if not isinstance(rows, list):
        raise TricksError(f"{path} should hold a list of tricks.")
    return [_to_trick(row, path) for row in rows]


def _to_trick(row: Any, path: Path) -> Trick:
    if not isinstance(row, dict):
        raise TricksError(f"{path} holds something that is not a trick: {row!r}")
    missing = [field for field in ("id", "type", "kind", "text") if field not in row]
    if missing:
        raise TricksError(f"A trick in {path} is missing {', '.join(missing)}.")
    kind = str(row["kind"])
    if kind not in KINDS:
        raise TricksError(
            f"Trick {row['id']} in {path} has kind {kind!r}; "
            f"it should be one of {', '.join(KINDS)}."
        )
    return Trick(
        id=int(row["id"]), type=str(row["type"]), kind=kind, text=str(row["text"])
    )
