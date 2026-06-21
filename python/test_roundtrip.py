"""End-to-end round-trip for the uniffi-generated yeti_sdk Python binding.

Drives the async capability surface against a live `yeti-host-rpc-server`
(canonical contract), proving the ADR-025 generated-binding pipeline:
Rust core source -> uniffi -> Python module -> real network calls.
"""

import asyncio
import sys

import yeti_sdk


async def main(port: str) -> None:
    client = await yeti_sdk.connect(f"127.0.0.1:{port}")
    store = client.store()

    # Self-clean: the server may be long-lived and shared (e.g. the node
    # round-trip ran first); remove every key this test asserts on.
    await store.delete_many("notes", ["greeting", "lang-js", "lang-py", "lang-rs"])
    await store.delete_many("kv", ["k1"])
    await store.delete_many("batch", ["a", "b"])
    await store.delete_many("pages", [f"k{i}" for i in range(5)])

    # put / get round-trip with binary value
    await store.put("notes", "greeting", b"hello")
    v = await store.get("notes", "greeting")
    assert v == b"hello", f"get returned {v!r}"

    # absent key -> None
    assert await store.get("notes", "absent") is None

    # exists
    assert await store.exists("notes", "greeting") is True
    assert await store.exists("notes", "absent") is False

    # tables are first-class on the canonical wire: same key, other table
    assert await store.get("other", "greeting") is None

    # scan keys by prefix
    await store.put("notes", "lang-py", b"3")
    await store.put("notes", "lang-rs", b"1")
    keys = sorted(await store.scan("notes", "lang-"))
    assert keys == ["lang-py", "lang-rs"], f"scan returned {keys!r}"

    # delete reports prior existence
    assert await store.delete("notes", "greeting") is True
    assert await store.delete("notes", "greeting") is False

    # put_if_absent inserts once, then refuses
    assert await store.put_if_absent("kv", "k1", b"v1") is True
    assert await store.put_if_absent("kv", "k1", b"v2") is False
    assert await store.get("kv", "k1") == b"v1"

    # put_many + scan_prefix (with values) + count_prefix
    await store.put_many("batch", [
        yeti_sdk.Entry(key="a", value=b"A"),
        yeti_sdk.Entry(key="b", value=b"B"),
    ])
    entries = sorted(await store.scan_prefix("batch", ""), key=lambda e: e.key)
    assert [(e.key, e.value) for e in entries] == [("a", b"A"), ("b", b"B")]
    assert await store.count_prefix("batch", "") == 2

    # get_many: order preserved, None for absent
    vals = await store.get_many("batch", ["a", "absent", "b"])
    assert vals == [b"A", None, b"B"], f"get_many returned {vals!r}"

    # delete_many: count of keys that existed
    assert await store.delete_many("batch", ["a", "b", "absent"]) == 2

    # --- scan cursor (YTC-485 T2): paged pull over a server-held resource ---
    for i in range(5):
        await store.put("pages", f"k{i}", bytes([i]))
    cursor = await store.open_scan("pages", "k")
    pages = []
    while (page := await cursor.next(2)) is not None:
        assert len(page) <= 2
        pages.append(page)
    assert [len(p) for p in pages] == [2, 2, 1], f"pages {[len(p) for p in pages]!r}"
    # exhausted cursor: next() stays None, release() is a no-op
    assert await cursor.next(2) is None
    await cursor.release()

    # early release frees the server-side resource
    cursor = await store.open_scan("pages", "k")
    first = await cursor.next(1)
    assert first is not None and len(first) == 1
    await cursor.release()

    # --- telemetry/logs: fire-and-acknowledge into the peer's tracing ---
    log = client.log()
    await log.emit(yeti_sdk.Severity.INFO, "roundtrip", "hello from python", [
        yeti_sdk.LogField(key="lang", value="python"),
    ])
    await log.emit(yeti_sdk.Severity.WARN, "roundtrip", "and a warning", [])

    print("OK: full capability surface round-trip via uniffi Python binding")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "7799"))
