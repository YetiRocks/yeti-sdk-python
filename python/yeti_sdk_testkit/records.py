"""The typed-record JSON bridge over the raw byte store (YTC-521).

The store surface is schemaless bytes. A typed record rides it through the
binding's ``put_record_json`` / ``get_record_json`` methods: the Python side
hands the binding a JSON string and the Rust core re-encodes it to the canonical
named-MessagePack value, so a record written here reads back identically from the
native, REST, and GraphQL surfaces.

A generated record class (from ``yeti-sdk-gen-types python schema.graphql``) is a
``dataclass`` carrying a ``_TABLE`` name and a ``key()`` method. The helpers here
are the thin serialize/deserialize layer such a class uses; they are split out so
both the generator's output and the round-trip tests share one implementation.
"""

from __future__ import annotations

import dataclasses
import json
from typing import Any, Protocol, TypeVar, runtime_checkable


@runtime_checkable
class Record(Protocol):
    """Structural type for a generated record.

    A record is a dataclass instance that also exposes its table name and a
    string key. The generator emits ``_TABLE`` as a class attribute and ``key``
    as a method; this protocol captures exactly that contract so the helpers can
    accept any conforming class without importing it.
    """

    _TABLE: str

    def key(self) -> str:
        """Return this record's primary key as a string."""
        ...


R = TypeVar("R")


def record_table(record_or_cls: Any) -> str:
    """Return the table name for a record instance or its class.

    Args:
        record_or_cls: A generated record instance or its class.

    Returns:
        The value of the ``_TABLE`` attribute.

    Raises:
        TypeError: If no ``_TABLE`` attribute is present.
    """
    table = getattr(record_or_cls, "_TABLE", None)
    if not isinstance(table, str):
        raise TypeError("record type is missing a string _TABLE attribute")
    return table


def encode_record(record: Any) -> str:
    """Serialize a dataclass record to the JSON string the binding accepts.

    Args:
        record: A dataclass instance (typically a generated record).

    Returns:
        A JSON object string of the record's fields, ready to hand to
        ``store.put_record_json``.

    Raises:
        TypeError: If ``record`` is not a dataclass instance.
    """
    if not dataclasses.is_dataclass(record) or isinstance(record, type):
        raise TypeError("encode_record expects a dataclass instance")
    return json.dumps(dataclasses.asdict(record))


def decode_record(cls: type[R], raw: str | None) -> R | None:
    """Rebuild a typed record from the JSON string the binding returns.

    Args:
        cls: The dataclass type to construct.
        raw: The JSON string from ``store.get_record_json``, or ``None`` when the
            key was absent.

    Returns:
        A ``cls`` instance, or ``None`` if ``raw`` is ``None`` (absent key).
    """
    if raw is None:
        return None
    return cls(**json.loads(raw))
