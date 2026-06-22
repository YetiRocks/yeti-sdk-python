"""Unit tests for :mod:`yeti_sdk_testkit.scan`.

A ``FakeCursor`` stands in for the binding's ``ScanCursor``: it hands out items
in ``page_size`` chunks and reports exhaustion with ``None``, exactly like the
server-held resource.
"""

from __future__ import annotations

import pytest

from yeti_sdk_testkit import assemble_pages, page_sizes


class FakeCursor:
    """An in-memory paged cursor with the binding's ``next(max)`` contract."""

    def __init__(self, items: list[int]) -> None:
        self._items = list(items)
        self._pos = 0

    async def next(self, max: int) -> list[int] | None:  # noqa: A003
        if self._pos >= len(self._items):
            return None
        page = self._items[self._pos : self._pos + max]
        self._pos += len(page)
        return page


@pytest.mark.asyncio
async def test_assemble_pages_shape() -> None:
    cursor = FakeCursor(list(range(5)))
    pages = await assemble_pages(cursor, 2)
    assert page_sizes(pages) == [2, 2, 1]
    assert [v for page in pages for v in page] == [0, 1, 2, 3, 4]


@pytest.mark.asyncio
async def test_empty_scan_yields_no_pages() -> None:
    cursor = FakeCursor([])
    assert await assemble_pages(cursor, 3) == []


@pytest.mark.asyncio
async def test_exhausted_cursor_stays_none() -> None:
    cursor = FakeCursor([1])
    await assemble_pages(cursor, 10)
    assert await cursor.next(10) is None


@pytest.mark.asyncio
async def test_exact_multiple_page_size() -> None:
    cursor = FakeCursor(list(range(6)))
    pages = await assemble_pages(cursor, 3)
    assert page_sizes(pages) == [3, 3]


@pytest.mark.asyncio
async def test_rejects_non_positive_page_size() -> None:
    with pytest.raises(ValueError):
        await assemble_pages(FakeCursor([1]), 0)


@pytest.mark.asyncio
async def test_detects_over_large_page() -> None:
    class BadCursor:
        async def next(self, max: int) -> list[int] | None:  # noqa: A003
            return [1, 2, 3]  # ignores max, over-large forever

    with pytest.raises(AssertionError):
        await assemble_pages(BadCursor(), 1)
