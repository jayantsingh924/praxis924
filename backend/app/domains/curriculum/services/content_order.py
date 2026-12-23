# Praxis924 — sibling order from the content pool, with ties broken (fix-first-learner-onboarding D6).
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
"""The pool may repeat an `order_index` (all seven Python fundamentals paths say 0). A sibling
group WITH a repeat is stored as the rank 0..n-1 by (order_index, the given extra fields,
position in the file); a group without one keeps its values untouched, gaps included. The
importer stores this; content sync hashes the pool side with it, or every tied lesson would
look changed forever. Migration d5f2a9c7e1b3 applies the same rule to existing rows."""


def pool_ranks(items: list, *extra_keys: str) -> list[int]:
    """Stored order of each item, in input order (see the module docstring)."""
    values = [item.get("order_index") or 0 for item in items]
    if len(set(values)) == len(values):
        return values
    order = sorted(
        range(len(items)),
        key=lambda i: (items[i].get("order_index") or 0,
                       *[(items[i].get(k) or 0) for k in extra_keys], i),
    )
    ranks = [0] * len(items)
    for rank, i in enumerate(order):
        ranks[i] = rank
    return ranks
