"""Shared pytest fixtures.

Two tiers of test live in this suite:

* **Unit tests** exercise :mod:`yeti_sdk_testkit` — pure Python, always run,
  no node and no generated binding required.
* **Integration tests** drive the generated ``yeti_sdk`` binding against a live
  ``yeti-host-rpc-server``. They are marked ``integration`` and skip cleanly
  when the binding cannot be imported or no server address is configured, so the
  default ``pytest`` run is green on a bare checkout.

Point the integration tests at a running server with ``YETI_RPC_ADDR`` (e.g.
``YETI_RPC_ADDR=127.0.0.1:7811``); without it they skip.
"""

from __future__ import annotations

import os

import pytest


def _yeti_sdk_available() -> bool:
    """Whether the generated ``yeti_sdk`` module can be imported."""
    try:
        import yeti_sdk  # noqa: F401
    except Exception:
        return False
    return True


@pytest.fixture(scope="session")
def rpc_addr() -> str:
    """The address of a live ``yeti-host-rpc-server`` for integration tests.

    Skips the test when ``YETI_RPC_ADDR`` is unset, so the integration tier only
    runs when an operator has pointed it at a server.
    """
    addr = os.environ.get("YETI_RPC_ADDR")
    if not addr:
        pytest.skip("set YETI_RPC_ADDR to run integration tests")
    return addr


@pytest.fixture(scope="session")
def yeti_sdk():
    """The generated binding module, or skip if it is not installed."""
    if not _yeti_sdk_available():
        pytest.skip("yeti_sdk binding not built (run ./generate.sh)")
    import yeti_sdk

    return yeti_sdk


def pytest_configure(config: pytest.Config) -> None:
    """Register the ``integration`` marker."""
    config.addinivalue_line(
        "markers",
        "integration: requires the generated binding and a live RPC server",
    )
