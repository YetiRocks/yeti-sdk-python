# yeti-sdk-python

The Python binding for the Yeti SDK — **uniffi-generated**, not hand-rolled.

This is the first real `yeti-sdk-{lang}` package under the ADR-025 model: the
shared [`yeti-sdk-uniffi`](../yeti-sdk-uniffi) crate wraps the Yeti client
surface once, and uniffi generates the idiomatic Python module from it. The
*same* crate generates the Swift and Kotlin packages, so the three native-client
languages share one implementation rather than three drifting hand-rolled
clients (the demoted `sdk-python` demo was the hand-rolled version).

## Scope

Today the binding exposes the `persistence/store` capability over the YTC-449
host-import RPC wire — the capability that works for a native client before the
full `RemoteBackend` (YTC-485) lands. When `RemoteBackend` generalizes the
client surface to every capability, this package widens by exporting more
methods from the same crate; **the generation pipeline does not change.**

## API

```python
import asyncio, yeti_sdk

async def main():
    store = await yeti_sdk.connect("127.0.0.1:7799")
    await store.put("notes", "greeting", b"hello")
    v = await store.get("notes", "greeting")          # b"hello"
    ok = await store.exists("notes", "greeting")       # True
    keys = await store.scan("notes", "lang-")          # ["lang-py", ...]
    existed = await store.delete("notes", "greeting")  # True

asyncio.run(main())
```

Every method is `async`; keys are namespaced per `table` (a `\x1f`-joined
`table` + `key`), matching every other Yeti binding so all share one keyspace.

## Generate

```sh
./generate.sh     # build the shared cdylib + generate the Python module + stage it
```

This produces `python/yeti_sdk.py` (the module) and `python/libyeti_sdk_uniffi.*`
(the cdylib it loads), both from `../yeti-sdk-uniffi`. Both are gitignored and
regenerated from the shared Rust source — this dir is packaging only.

For a distributable wheel, `maturin build` uses the `[tool.maturin]` config in
`pyproject.toml` (which points `manifest-path` at the shared crate). The proven
local path is `generate.sh`; the maturin wheel build is the release path.

## Test

```sh
# from the yeti repo root: a demo store server
cargo build -p yeti-host-rpc --bin yeti-host-rpc-server
YETI_RPC_ADDR=127.0.0.1:7811 ./target/debug/yeti-host-rpc-server &

python3 python/test_roundtrip.py 7811
# -> OK: put/get/exists/scan/delete round-trip via uniffi Python binding
```
