"""Pure-Python test/support helpers for the ``yeti_sdk`` binding.

The ``yeti_sdk`` module itself is uniffi-generated from the shared
``yeti-sdk-uniffi`` Rust crate and is not checked into this repository (see the
README). This package holds the small amount of *hand-written* Python that the
round-trip tests previously duplicated inline: the typed-record JSON bridge, the
``(table, key)`` keyspace rules, severity/op-code mappings, and scan-page
assembly.

Splitting it out gives that logic one home, real unit coverage that runs without
a live node, and a stable import surface the integration tests share. Every
symbol here is plain Python and depends on neither the generated binding nor a
running server.
"""

from .keyspace import KEY_SEP, join_key, split_key
from .records import Record, decode_record, encode_record, record_table
from .scan import assemble_pages, page_sizes
from .wire import (
    OP_CREATE,
    OP_DELETE,
    OP_UPDATE,
    PubsubOp,
    Severity,
    op_name,
    severity_name,
)

__all__ = [
    "KEY_SEP",
    "join_key",
    "split_key",
    "Record",
    "decode_record",
    "encode_record",
    "record_table",
    "assemble_pages",
    "page_sizes",
    "OP_CREATE",
    "OP_UPDATE",
    "OP_DELETE",
    "PubsubOp",
    "op_name",
    "Severity",
    "severity_name",
]

__version__ = "0.1.0"
