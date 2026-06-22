"""The ``(table, key)`` keyspace shared by every Yeti binding.

A record is addressed by a ``table`` namespace and a ``key`` within it. On the
host wire these are joined with the ASCII unit separator (``\\x1f``, ``US``) into
a single namespaced key, so the same ``key`` string in two different tables never
collides and every language binding lands in one keyspace.

The generated binding passes ``table`` and ``key`` as separate arguments and the
host does the join; these helpers reproduce the join/split so tests can assert on
the on-wire form and so callers that need the namespaced key (logging, cache
keys, fixtures) compute it the one canonical way.
"""

from __future__ import annotations

#: ASCII unit separator (``US``) — the byte that joins ``table`` and ``key``.
KEY_SEP = "\x1f"


def join_key(table: str, key: str) -> str:
    """Join ``table`` and ``key`` into the namespaced wire key.

    Args:
        table: The table namespace. Must not contain :data:`KEY_SEP`.
        key: The key within the table. Must not contain :data:`KEY_SEP`.

    Returns:
        The ``table`` and ``key`` joined by :data:`KEY_SEP`.

    Raises:
        ValueError: If ``table`` or ``key`` itself contains :data:`KEY_SEP`,
            which would make the join ambiguous to split back apart.
    """
    if KEY_SEP in table:
        raise ValueError("table must not contain the unit separator")
    if KEY_SEP in key:
        raise ValueError("key must not contain the unit separator")
    return f"{table}{KEY_SEP}{key}"


def split_key(joined: str) -> tuple[str, str]:
    """Split a namespaced wire key back into ``(table, key)``.

    Args:
        joined: A key produced by :func:`join_key`.

    Returns:
        The ``(table, key)`` pair.

    Raises:
        ValueError: If ``joined`` does not contain exactly one
            :data:`KEY_SEP`, so it is not a well-formed namespaced key.
    """
    parts = joined.split(KEY_SEP)
    if len(parts) != 2:
        raise ValueError("joined key must contain exactly one unit separator")
    return parts[0], parts[1]
