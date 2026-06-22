"""Wire enums mirrored on the Python side: log severities and pubsub op codes.

These integer encodings are owned by the Rust core and surfaced through the
generated binding (``yeti_sdk.Severity`` and the ``op`` field on a pubsub event).
The mirrors here let pure-Python tests name and assert on those codes without
importing the binding, and give callers a stable mapping when they decode a raw
``op`` byte off a subscription event.
"""

from __future__ import annotations

from enum import IntEnum

#: ``pubsub-op`` u8 — a record was created.
OP_CREATE = 0
#: ``pubsub-op`` u8 — a record was updated.
OP_UPDATE = 1
#: ``pubsub-op`` u8 — a record was deleted.
OP_DELETE = 2


class PubsubOp(IntEnum):
    """The change-event operation, matching the wire ``pubsub-op`` u8.

    The integer values are load-bearing: they are exactly the bytes the host
    sends on a ``messaging/subscriber`` event.
    """

    CREATE = OP_CREATE
    UPDATE = OP_UPDATE
    DELETE = OP_DELETE


class Severity(IntEnum):
    """Log severity, mirroring ``yeti_sdk.Severity`` and its wire encoding.

    The order (and therefore the integer values) matches the Rust ``Severity``
    enum: ``Trace`` is the finest detail and ``Error`` the coarsest.
    """

    TRACE = 0
    DEBUG = 1
    INFO = 2
    WARN = 3
    ERROR = 4


def op_name(op: int) -> str:
    """Return the lowercase name for a ``pubsub-op`` u8.

    Args:
        op: A wire op code (``0``, ``1``, or ``2``).

    Returns:
        ``"create"``, ``"update"``, or ``"delete"``.

    Raises:
        ValueError: If ``op`` is not a known op code.
    """
    try:
        return PubsubOp(op).name.lower()
    except ValueError as exc:
        raise ValueError(f"unknown pubsub op: {op}") from exc


def severity_name(severity: int) -> str:
    """Return the lowercase name for a severity code.

    Args:
        severity: A wire severity code (``0``..``4``).

    Returns:
        The severity name in lowercase (``"trace"`` .. ``"error"``).

    Raises:
        ValueError: If ``severity`` is not a known severity code.
    """
    try:
        return Severity(severity).name.lower()
    except ValueError as exc:
        raise ValueError(f"unknown severity: {severity}") from exc
