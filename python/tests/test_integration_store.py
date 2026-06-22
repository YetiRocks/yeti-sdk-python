"""Integration round-trip for the store + log capabilities.

This is the restructured ``test_roundtrip.py``: the same full capability surface,
now a pytest module driven by the ``yeti_sdk`` and ``rpc_addr`` fixtures so it
skips cleanly when the binding or a server is absent. It also exercises the
:mod:`yeti_sdk_testkit` scan helper against the real cursor.

Run it with a live server:

    cargo build -p yeti-host-rpc --bin yeti-host-rpc-server
    YETI_RPC_ADDR=127.0.0.1:7811 ./target/debug/yeti-host-rpc-server &
    YETI_RPC_ADDR=127.0.0.1:7811 pytest -m integration
"""

from __future__ import annotations

import pytest

from yeti_sdk_testkit import assemble_pages, page_sizes

pytestmark = pytest.mark.integration


async def _connect(yeti_sdk, rpc_addr):
    client = await yeti_sdk.connect(rpc_addr, "localhost")
    return client, client.store()


@pytest.mark.asyncio
async def test_put_get_exists_delete(yeti_sdk, rpc_addr) -> None:
    _, store = await _connect(yeti_sdk, rpc_addr)
    await store.delete_many("notes", ["greeting"])

    await store.put("notes", "greeting", b"hello")
    assert await store.get("notes", "greeting") == b"hello"
    assert await store.get("notes", "absent") is None
    assert await store.exists("notes", "greeting") is True
    assert await store.exists("notes", "absent") is False
    # tables are first-class: same key, other table is absent
    assert await store.get("other", "greeting") is None

    assert await store.delete("notes", "greeting") is True
    assert await store.delete("notes", "greeting") is False


@pytest.mark.asyncio
async def test_scan_and_put_if_absent(yeti_sdk, rpc_addr) -> None:
    _, store = await _connect(yeti_sdk, rpc_addr)
    await store.delete_many("notes", ["lang-py", "lang-rs"])
    await store.delete_many("kv", ["k1"])

    await store.put("notes", "lang-py", b"3")
    await store.put("notes", "lang-rs", b"1")
    assert sorted(await store.scan("notes", "lang-")) == ["lang-py", "lang-rs"]

    assert await store.put_if_absent("kv", "k1", b"v1") is True
    assert await store.put_if_absent("kv", "k1", b"v2") is False
    assert await store.get("kv", "k1") == b"v1"


@pytest.mark.asyncio
async def test_batch_ops(yeti_sdk, rpc_addr) -> None:
    _, store = await _connect(yeti_sdk, rpc_addr)
    await store.delete_many("batch", ["a", "b"])

    await store.put_many(
        "batch",
        [yeti_sdk.Entry(key="a", value=b"A"), yeti_sdk.Entry(key="b", value=b"B")],
    )
    entries = sorted(await store.scan_prefix("batch", ""), key=lambda e: e.key)
    assert [(e.key, e.value) for e in entries] == [("a", b"A"), ("b", b"B")]
    assert await store.count_prefix("batch", "") == 2

    assert await store.get_many("batch", ["a", "absent", "b"]) == [b"A", None, b"B"]
    assert await store.delete_many("batch", ["a", "b", "absent"]) == 2


@pytest.mark.asyncio
async def test_scan_cursor_via_testkit(yeti_sdk, rpc_addr) -> None:
    _, store = await _connect(yeti_sdk, rpc_addr)
    await store.delete_many("pages", [f"k{i}" for i in range(5)])
    for i in range(5):
        await store.put("pages", f"k{i}", bytes([i]))

    cursor = await store.open_scan("pages", "k")
    pages = await assemble_pages(cursor, 2)
    assert page_sizes(pages) == [2, 2, 1]
    assert await cursor.next(2) is None
    await cursor.release()

    # early release frees the server-side resource
    cursor = await store.open_scan("pages", "k")
    first = await cursor.next(1)
    assert first is not None and len(first) == 1
    await cursor.release()


@pytest.mark.asyncio
async def test_log_emit(yeti_sdk, rpc_addr) -> None:
    client, _ = await _connect(yeti_sdk, rpc_addr)
    log = client.log()
    await log.emit(
        yeti_sdk.Severity.INFO,
        "roundtrip",
        "hello from pytest",
        [yeti_sdk.LogField(key="lang", value="python")],
    )
    await log.emit(yeti_sdk.Severity.WARN, "roundtrip", "and a warning", [])
