<p align="center">
  <img src="https://cdn.prod.website-files.com/68e09cef90d613c94c3671c0/697e805a9246c7e090054706_logo_horizontal_grey.png" alt="Yeti" width="200" />
</p>

---

# yeti-sdk (Python)

[![Yeti](https://img.shields.io/badge/Yeti-SDK-blue)](https://yetirocks.com)
[![PyPI](https://img.shields.io/badge/PyPI-yeti--sdk%20(held)-orange.svg)](https://pypi.org/project/yeti-sdk/)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)

> The Python binding for the Yeti SDK: connect to a Yeti node over TLS and drive its
> remote capabilities -- a `(table, key)` byte store with typed-record, batch, and
> paged-scan operations, FIQL queries, pub/sub, rate limiting, and structured logging
> -- through one idiomatic async client. The binding is **uniffi-generated** from the
> shared [`yeti-sdk-uniffi`](https://github.com/YetiRocks/yeti-sdk) Rust crate, so the
> Python, Swift, and Kotlin packages share one implementation and cannot drift.

This is the first `yeti-sdk-{lang}` package under the ADR-025 generated-binding
model. The shared Rust crate wraps the Yeti client surface once and uniffi emits the
idiomatic module for each language; this repository is the Python packaging and test
shell around that generated module.

---

## How this package is built

The `yeti_sdk` module you import is **not** hand-written and **not** checked into this
repository. It is generated from the shared Rust crate at build time:

```
yeti-sdk-uniffi (Rust)  --uniffi-->  python/yeti_sdk.py  +  libyeti_sdk_uniffi.{so,dylib,dll}
```

Both generated files are gitignored and regenerated from the Rust source. What *is*
checked in here:

| Path | What it is |
|------|-----------|
| `pyproject.toml` | maturin build config (wheel) + the test tier (`yeti_sdk_testkit`, pytest, ruff, black) |
| `generate.sh` | Builds the cdylib and generates `python/yeti_sdk.py` for local development |
| `python/yeti_sdk_testkit/` | The hand-written Python the tests share (keyspace, wire enums, typed-record bridge, scan paging) |
| `python/tests/` | The pytest suite: unit tests for the testkit + live integration round-trips |
| `.github/workflows/workflow.yml` | maturin wheel build + PyPI trusted publishing (OIDC), held behind a manual approval gate |

---

## Install

```bash
pip install yeti-sdk
```

> **Pre-release.** The PyPI project `yeti-sdk` is reserved and publishing is held
> behind a manual approval gate (see `.github/workflows/workflow.yml`). Until the
> first release ships, build the module locally with `./generate.sh` (below).

---

## Quickstart

Every method is `async`. Connect over TLS, take a capability handle off the client,
and drive it:

```python
import asyncio
import yeti_sdk


async def main():
    # TLS dial; "localhost" is the name verified against the peer's certificate.
    client = await yeti_sdk.connect("127.0.0.1:7799", "localhost")
    store = client.store()

    # put / get a binary value under (table, key)
    await store.put("notes", "greeting", b"hello")
    value = await store.get("notes", "greeting")          # b"hello"
    present = await store.exists("notes", "greeting")     # True

    # scan a table by key prefix
    await store.put("notes", "lang-py", b"3")
    keys = await store.scan("notes", "lang-")             # ["lang-py", ...]

    # batch + paged scan over a server-held cursor
    await store.put_many("batch", [
        yeti_sdk.Entry(key="a", value=b"A"),
        yeti_sdk.Entry(key="b", value=b"B"),
    ])
    cursor = await store.open_scan("batch", "")
    while (page := await cursor.next(2)) is not None:
        for entry in page:
            print(entry.key, entry.value)
    await cursor.release()

    # structured log into the peer node's tracing
    log = client.log()
    await log.emit(
        yeti_sdk.Severity.INFO, "quickstart", "hello from python",
        [yeti_sdk.LogField(key="lang", value="python")],
    )


asyncio.run(main())
```

For a node that presents a certificate signed by a private CA (an mkcert root in dev,
or a self-host CA), trust it explicitly instead of the public WebPKI roots:

```python
client = await yeti_sdk.connect_pinned("127.0.0.1:7799", "localhost", ca_cert_pem)
```

The dial is always TLS-only -- there is no plaintext or skip-verify path.

---

## API overview

One `Client` per connection; capability handles derive from it and share it.

| Handle | From | What it does |
|--------|------|--------------|
| `Store` | `client.store()` | The `persistence/store` contract: `put`/`get`/`delete`/`exists`/`scan`, `put_if_absent`, the `*_many` batch ops, `scan_prefix`/`count_prefix`, the `*_record_json` typed bridge, `open_scan` (paged cursor), and `query` (FIQL) |
| `Log` | `client.log()` | `telemetry/logs` -- `emit(severity, target, message, fields)` into the peer's tracing |
| `Publisher` | `client.publisher()` | `messaging/publisher` -- fire a change out to a table's subscribers |
| `Subscriber` | `client.subscriber()` | `messaging/subscriber` -- open a table's update stream and drain `PubsubEvent`s |
| `RateLimit` | `client.rate_limit()` | `ingress/rate-limit` -- consume a token from a `(bucket, key)` slot |

Records pass as the `Entry(key, value)` type for batch and scan operations.
`Severity` (`TRACE`..`ERROR`) and the pubsub `op` byte (`0` create, `1` update,
`2` delete) mirror the wire encodings. Keys are namespaced by `table`: the host joins
`table` and `key` with the ASCII unit separator so the same `key` in two tables never
collides, and every Yeti binding shares one keyspace.

Errors surface as `SdkError` (`Connection`, `Remote`, or `Codec`).

The store widens as the shared `yeti-sdk` client widens -- a new capability is a new
method on the Rust crate, and every binding (Python, Swift, Kotlin, Node) picks it up
on the next regenerate. The generation pipeline does not change.

---

## Generate the binding locally

```sh
./generate.sh     # build the shared cdylib + generate the Python module + stage it
```

This produces `python/yeti_sdk.py` and `python/libyeti_sdk_uniffi.*`, both from the
shared Rust crate and both gitignored. For a distributable wheel, `maturin build` uses
the `[tool.maturin]` config in `pyproject.toml`. The local path is `generate.sh`; the
maturin wheel build is the release path.

---

## Testing

The test suite has two tiers. Install the test dependencies first:

```sh
pip install -e ".[test]"     # or: pip install pytest pytest-asyncio ruff black
```

**Unit tests** cover `yeti_sdk_testkit` -- the hand-written Python (keyspace join/split,
wire enums, the typed-record JSON bridge, scan-page assembly). They need no node and no
generated binding, so they run on a bare checkout:

```sh
pytest                       # 37 unit tests; integration tests skip cleanly
ruff check python/
black --check python/
```

**Integration tests** drive the generated binding against a live
`yeti-host-rpc-server`. They are marked `integration` and skip unless both the binding
is built and `YETI_RPC_ADDR` points at a server:

```sh
# from the yeti repo root: a demo store server
cargo build -p yeti-host-rpc --bin yeti-host-rpc-server
YETI_RPC_ADDR=127.0.0.1:7811 ./target/debug/yeti-host-rpc-server &

# then generate the binding and run the integration tier
./generate.sh
YETI_RPC_ADDR=127.0.0.1:7811 pytest -m integration
```

---

## License

Apache-2.0. See [`pyproject.toml`](pyproject.toml).
