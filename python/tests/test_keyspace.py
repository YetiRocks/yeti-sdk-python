"""Unit tests for :mod:`yeti_sdk_testkit.keyspace`."""

from __future__ import annotations

import pytest

from yeti_sdk_testkit import KEY_SEP, join_key, split_key


def test_sep_is_unit_separator() -> None:
    assert KEY_SEP == "\x1f"
    assert ord(KEY_SEP) == 31


def test_join_uses_separator() -> None:
    assert join_key("notes", "greeting") == "notes\x1fgreeting"


def test_join_split_round_trip() -> None:
    for table, key in [("notes", "greeting"), ("Book", "b1"), ("", "")]:
        assert split_key(join_key(table, key)) == (table, key)


def test_distinct_tables_do_not_collide() -> None:
    assert join_key("notes", "greeting") != join_key("other", "greeting")


@pytest.mark.parametrize("bad", ["a\x1fb", "\x1f", "pre\x1fpost"])
def test_join_rejects_separator_in_table(bad: str) -> None:
    with pytest.raises(ValueError):
        join_key(bad, "k")


@pytest.mark.parametrize("bad", ["a\x1fb", "\x1f"])
def test_join_rejects_separator_in_key(bad: str) -> None:
    with pytest.raises(ValueError):
        join_key("t", bad)


@pytest.mark.parametrize("bad", ["nosep", "a\x1fb\x1fc", ""])
def test_split_rejects_malformed(bad: str) -> None:
    with pytest.raises(ValueError):
        split_key(bad)
