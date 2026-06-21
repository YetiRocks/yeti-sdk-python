"""Typed-record round-trip for the Python binding (YTC-521).

Proves the typed layer over the raw byte surface: a schema-shaped record is
written as a typed value and read back as a typed value, against a live
canonical `yeti-host-rpc-server`. Serialization stays the canonical
named-MessagePack wire — the Python side hands the binding a JSON string and
the Rust core re-encodes it, so this interops with the Rust typed surface and
the REST/GraphQL path.

A real app gets the `Book` class from `yeti-sdk-gen-types python schema.graphql`.
Here we hand-write the same shape the generator emits (dataclass + `_TABLE` +
`key()`) plus the thin `put_typed` / `get_typed` helpers a generated module
carries, to keep the test self-contained.
"""

import asyncio
import dataclasses
import json
import sys
from dataclasses import dataclass

import yeti_sdk


@dataclass
class Book:
    """`Book` record (mirrors generator output)."""

    id: str
    title: str
    pages: int
    in_print: bool

    _TABLE = "Book"

    def key(self) -> str:
        return str(self.id)


async def put_typed(store, record) -> None:
    """Generated helper: serialize the record to JSON and write it typed."""
    payload = json.dumps(dataclasses.asdict(record))
    await store.put_record_json(type(record)._TABLE, record.key(), payload)


async def get_typed(store, cls, key):
    """Generated helper: read a record by key and rebuild the typed value."""
    raw = await store.get_record_json(cls._TABLE, key)
    if raw is None:
        return None
    return cls(**json.loads(raw))


async def main(port: str) -> None:
    client = await yeti_sdk.connect(f"127.0.0.1:{port}")
    store = client.store()

    await store.delete("Book", "b1")

    book = Book(id="b1", title="Dune", pages=412, in_print=True)

    # write typed -> read typed
    await put_typed(store, book)
    got = await get_typed(store, Book, "b1")
    assert got == book, f"typed get returned {got!r}"

    # absent -> None
    assert await get_typed(store, Book, "nope") is None

    # the typed write is the canonical named map: the raw byte surface still
    # returns bytes (schemaless path intact)
    raw = await store.get("Book", "b1")
    assert isinstance(raw, bytes) and len(raw) > 0

    await store.delete("Book", "b1")
    print("OK: typed record round-trip (Python) via the JSON bridge")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "7799"))
