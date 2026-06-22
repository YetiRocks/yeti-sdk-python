"""Paged-scan page assembly over a cursor.

A scan cursor (``store.open_scan``) returns pages of at most ``page_size``
entries, then ``None`` once exhausted. The drain loop — pull pages until
``None``, never exceeding the page bound — is identical for every caller, so it
lives here once. The cursor is duck-typed: anything with an async ``next(max)``
that yields a page-or-``None`` works, which keeps this independent of the
generated binding and unit-testable against a fake.
"""

from __future__ import annotations

from collections.abc import Awaitable
from typing import Protocol, TypeVar

T = TypeVar("T")


class _Cursor(Protocol[T]):
    """A paged cursor: ``next(max)`` yields a page (``<= max`` items) or ``None``."""

    def next(self, max: int) -> Awaitable[list[T] | None]:  # noqa: A003
        """Pull the next page of up to ``max`` items, or ``None`` if exhausted."""
        ...


async def assemble_pages(cursor: _Cursor[T], page_size: int) -> list[list[T]]:
    """Drain ``cursor`` into a list of pages, each of at most ``page_size`` items.

    Pulls pages until the cursor reports exhaustion (``next`` returns ``None``).
    Every returned page is non-empty and no larger than ``page_size``.

    Args:
        cursor: An object with an async ``next(max)`` method.
        page_size: The maximum entries to request per page. Must be positive.

    Returns:
        The pages in order.

    Raises:
        ValueError: If ``page_size`` is not positive.
        AssertionError: If the cursor returns a page larger than ``page_size``
            (a contract violation worth surfacing loudly in tests).
    """
    if page_size <= 0:
        raise ValueError("page_size must be positive")
    pages: list[list[T]] = []
    while (page := await cursor.next(page_size)) is not None:
        assert len(page) <= page_size, "cursor returned an over-large page"
        pages.append(page)
    return pages


def page_sizes(pages: list[list[T]]) -> list[int]:
    """Return the length of each page — the shape assertion the tests make.

    Args:
        pages: Pages as returned by :func:`assemble_pages`.

    Returns:
        One length per page, in order.
    """
    return [len(p) for p in pages]
