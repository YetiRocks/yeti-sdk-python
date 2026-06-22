"""Unit tests for :mod:`yeti_sdk_testkit.records`.

The fixture ``Book`` mirrors what ``yeti-sdk-gen-types`` emits: a dataclass with
a ``_TABLE`` attribute and a ``key()`` method.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

import pytest

from yeti_sdk_testkit import (
    Record,
    decode_record,
    encode_record,
    record_table,
)


@dataclass
class Book:
    """A generated-style record."""

    id: str
    title: str
    pages: int
    in_print: bool

    _TABLE = "Book"

    def key(self) -> str:
        return str(self.id)


def test_book_satisfies_record_protocol() -> None:
    assert isinstance(Book(id="b1", title="Dune", pages=412, in_print=True), Record)


def test_record_table_from_instance_and_class() -> None:
    book = Book(id="b1", title="Dune", pages=412, in_print=True)
    assert record_table(book) == "Book"
    assert record_table(Book) == "Book"


def test_record_table_requires_table_attr() -> None:
    with pytest.raises(TypeError):
        record_table(object())


def test_encode_is_json_object_of_fields() -> None:
    book = Book(id="b1", title="Dune", pages=412, in_print=True)
    payload = encode_record(book)
    assert json.loads(payload) == {
        "id": "b1",
        "title": "Dune",
        "pages": 412,
        "in_print": True,
    }


def test_encode_rejects_non_dataclass() -> None:
    with pytest.raises(TypeError):
        encode_record({"id": "b1"})
    with pytest.raises(TypeError):
        encode_record(Book)  # the class, not an instance


def test_encode_decode_round_trip() -> None:
    book = Book(id="b1", title="Dune", pages=412, in_print=True)
    rebuilt = decode_record(Book, encode_record(book))
    assert rebuilt == book


def test_decode_none_is_none() -> None:
    assert decode_record(Book, None) is None
