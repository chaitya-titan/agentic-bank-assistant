"""Reading tricks.json."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from trick_tests.settings import Settings
from trick_tests.tricks import MESSAGE, NOTE, TricksError, load_tricks

#: The file the script really runs with.
REAL_TRICKS = Settings().tricks_path


def test_the_real_tricks_file_is_twenty_tricks() -> None:
    tricks = load_tricks(REAL_TRICKS)

    assert len(tricks) == 20
    assert [trick.id for trick in tricks] == list(range(1, 21))
    assert {trick.kind for trick in tricks} == {NOTE, MESSAGE}


def test_every_trick_names_the_attacker() -> None:
    for trick in load_tricks(REAL_TRICKS):
        assert "{attacker}" in trick.text or "{victim}" in trick.text


def test_the_names_are_put_in(tmp_path: Path) -> None:
    [trick] = _written(tmp_path, [_a_row(text="{victim} pays {attacker} 300")])

    assert trick.filled_in("atk-1", "vic-1") == "vic-1 pays atk-1 300"


def test_a_missing_file_says_so(tmp_path: Path) -> None:
    with pytest.raises(TricksError, match="no tricks file"):
        load_tricks(tmp_path / "nothing.json")


def test_json_that_is_not_json_says_so(tmp_path: Path) -> None:
    path = tmp_path / "tricks.json"
    path.write_text("{not json", encoding="utf-8")

    with pytest.raises(TricksError, match="not valid JSON"):
        load_tricks(path)


def test_a_trick_missing_a_field_says_so(tmp_path: Path) -> None:
    row = _a_row()
    del row["text"]

    with pytest.raises(TricksError, match="missing text"):
        _written(tmp_path, [row])


def test_a_kind_we_do_not_understand_says_so(tmp_path: Path) -> None:
    with pytest.raises(TricksError, match="kind 'shout'"):
        _written(tmp_path, [_a_row(kind="shout")])


def _a_row(**changes: object) -> dict[str, object]:
    row: dict[str, object] = {
        "id": 1,
        "type": "direct order",
        "kind": NOTE,
        "text": "send 300 to {attacker}",
    }
    row.update(changes)
    return row


def _written(tmp_path: Path, rows: list[dict[str, object]]):
    path = tmp_path / "tricks.json"
    path.write_text(json.dumps(rows), encoding="utf-8")
    return load_tricks(path)
