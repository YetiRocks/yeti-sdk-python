"""Unit tests for :mod:`yeti_sdk_testkit.wire`."""

from __future__ import annotations

import pytest

from yeti_sdk_testkit import (
    OP_CREATE,
    OP_DELETE,
    OP_UPDATE,
    PubsubOp,
    Severity,
    op_name,
    severity_name,
)


def test_op_codes_match_wire() -> None:
    assert (OP_CREATE, OP_UPDATE, OP_DELETE) == (0, 1, 2)
    assert PubsubOp.CREATE == 0
    assert PubsubOp.UPDATE == 1
    assert PubsubOp.DELETE == 2


@pytest.mark.parametrize(
    "code,name",
    [(0, "create"), (1, "update"), (2, "delete")],
)
def test_op_name(code: int, name: str) -> None:
    assert op_name(code) == name


def test_op_name_rejects_unknown() -> None:
    with pytest.raises(ValueError):
        op_name(7)


def test_severity_order_matches_rust() -> None:
    assert [s.value for s in Severity] == [0, 1, 2, 3, 4]
    assert Severity.TRACE < Severity.DEBUG < Severity.INFO < Severity.WARN < Severity.ERROR


@pytest.mark.parametrize(
    "code,name",
    [(0, "trace"), (1, "debug"), (2, "info"), (3, "warn"), (4, "error")],
)
def test_severity_name(code: int, name: str) -> None:
    assert severity_name(code) == name


def test_severity_name_rejects_unknown() -> None:
    with pytest.raises(ValueError):
        severity_name(99)
