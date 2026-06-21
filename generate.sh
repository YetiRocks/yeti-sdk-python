#!/usr/bin/env bash
# Generate the Python module from the shared yeti-sdk-uniffi crate.
set -euo pipefail
cd "$(dirname "$0")"

LIB="$(../yeti-sdk-uniffi/gen.sh python "$PWD/python")"
cp "$LIB" python/
echo "generated python/yeti_sdk.py + staged $(basename "$LIB")"
echo "test: YETI_RPC_ADDR=127.0.0.1:7811 ../../target/debug/yeti-host-rpc-server & ; python3 python/test_roundtrip.py 7811"
