---
title: Context Managers
technology: Python
framework: Python Core
level: advanced
topic: Resource Management
order: 19
summary: Use the with statement and context managers to acquire and release resources
  safely.
---

# Context Managers

## Main Explanation

A **context manager** guarantees that setup and cleanup happen around a block of code, even if an error occurs. You use one with the `with` statement:

```python
with open("data.txt") as f:
    data = f.read()
# file is automatically closed here, even if read() raised
```

Any object implementing the **context-manager protocol** works with `with`:

- `__enter__(self)` runs at the start and its return value is bound to the `as` variable.
- `__exit__(self, exc_type, exc, tb)` runs at the end (always), receiving any exception info so it can clean up.

The simplest way to write your own is the `@contextmanager` decorator, where code before `yield` is setup and code after is cleanup:

```python
from contextlib import contextmanager

@contextmanager
def opened(path, mode):
    f = open(path, mode)
    try:
        yield f
    finally:
        f.close()
```

## Practical Example

```python
import time
from contextlib import contextmanager

@contextmanager
def timer(label):
    start = time.perf_counter()
    try:
        yield
    finally:
        print(f"{label}: {time.perf_counter() - start:.4f}s")

with timer("load"):
    data = [i * i for i in range(10**6)]
# prints "load: 0.05s" whether or not the block raised
```

## Key Principles

- `with` ensures cleanup runs no matter how the block exits — return, exception, or normal end.
- Prefer `with` over manual `try/finally` for files, locks, network connections, and DB transactions.
- Write managers via a class (`__enter__`/`__exit__`) or, more simply, a generator decorated with `@contextmanager` (cleanup after `yield`, ideally in a `finally`).
- You can open multiple managers in one statement: `with a() as x, b() as y:`.

## Summary

Context managers pair setup with guaranteed cleanup around a `with` block. Implement the protocol with `__enter__`/`__exit__`, or write a generator with `@contextmanager`. They're the safe, idiomatic way to manage files, locks, and connections so resources are always released.
