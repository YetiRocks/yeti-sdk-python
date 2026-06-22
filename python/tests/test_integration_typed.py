"""Typed-record integration round-trip (YTC-521).

This is the restructured ``test_typed_roundtrip.py``: a schema-shaped record is
written typed and read back typed against a live server, with the JSON bridge now
supplied by :mod:`yeti_sdk_testkit.records` instead of hand-rolled inline. A real
app gets the ``Book`` class from ``yeti-sdk-gen-types python schema.graphql``;
here it is hand-written to the same shape to keep the test self-contained.
"""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from yeti_sdk_testkit import decode_record, encode_record, record_table

pytestmark = pytest.mark.integration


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


async def _put_typed(store, record) -> None:
    await store.put_record_json(record_table(record), record.key(), encode_record(record))


async def _get_typed(store, cls, key):
    return decode_record(cls, await store.get_record_json(record_table(cls), key))


@pytest.mark.asyncio
async def test_typed_round_trip(yeti_sdk, rpc_addr) -> None:
    client = await yeti_sdk.connect(rpc_addr, "localhost")
    store = client.store()
    await store.delete("Book", "b1")

    book = Book(id="b1", title="Dune", pages=412, in_print=True)
    await _put_typed(store, book)
    assert await _get_typed(store, Book, "b1") == book

    # absent -> None
    assert await _get_typed(store, Book, "nope") is None

    # the typed write is the canonical named map: the raw byte surface still
    # returns bytes (schemaless path intact)
    raw = await store.get("Book", "b1")
    assert isinstance(raw, bytes) and len(raw) > 0

    await store.delete("Book", "b1")
