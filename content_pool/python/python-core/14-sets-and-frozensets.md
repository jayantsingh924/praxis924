---
title: Sets and Frozensets
technology: Python
framework: Python Core
level: intermediate
topic: Data Structures
order: 14
summary: Use sets for fast membership tests, de-duplication, and mathematical set
  operations.
---

# Sets and Frozensets

## Main Explanation

A **set** is an unordered collection of **unique**, hashable elements. Sets are written with curly braces or the `set()` constructor (use `set()` for an empty set — `{}` makes a dict):

```python
colors = {"red", "green", "red"}   # -> {'red', 'green'}  (duplicate dropped)
empty = set()
```

Sets excel at two things: **O(1) membership tests** (`x in s`) and **set algebra**:

```python
a = {1, 2, 3}
b = {3, 4}
a | b   # union        -> {1, 2, 3, 4}
a & b   # intersection -> {3}
a - b   # difference   -> {1, 2}
a ^ b   # symmetric difference -> {1, 2, 4}
```

A **frozenset** is an immutable set. Because it's hashable, it can be used as a dictionary key or placed inside another set.

## Practical Example

```python
# De-duplicate a list while checking membership quickly
seen = set()
unique = []
for item in ["a", "b", "a", "c"]:
    if item not in seen:
        seen.add(item)
        unique.append(item)
# unique -> ['a', 'b', 'c']

# frozenset as a dict key
regions = {frozenset({"us", "ca"}): "North America"}
```

## Key Principles

- Sets store **unique** items and are **unordered** — never rely on element order.
- Membership (`in`) on a set is roughly constant time, versus linear time on a list.
- Elements must be **hashable** (immutable types like numbers, strings, tuples). Lists can't go in a set.
- Use a **frozenset** when you need an immutable, hashable set (dict keys, set-of-sets).

## Summary

Sets hold unique, unordered, hashable items and give fast membership tests plus union/intersection/difference operations. Reach for a set to de-duplicate data or test "is this present?" efficiently. Use a frozenset when you need that collection to be immutable and hashable.
