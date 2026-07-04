---
title: Decorators
technology: Python
framework: Python Core
level: advanced
topic: Metaprogramming
order: 18
summary: Wrap functions to add behaviour — logging, timing, caching — without changing
  their code.
---

# Decorators

## Main Explanation

In Python, functions are **first-class objects**: they can be passed around and returned like any value. A **decorator** is a function that takes a function and returns a new function that usually *wraps* the original to add behaviour.

```python
def shout(func):
    def wrapper(*args, **kwargs):
        result = func(*args, **kwargs)
        return result.upper()
    return wrapper

@shout
def greet(name):
    return f"hello {name}"

greet("ana")   # 'HELLO ANA'
```

The `@shout` line is syntactic sugar for `greet = shout(greet)`. Using `*args, **kwargs` in the wrapper lets the decorator work with any signature.

To preserve the original function's name and docstring, wrap with `functools.wraps`:

```python
from functools import wraps

def logged(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        print(f"calling {func.__name__}")
        return func(*args, **kwargs)
    return wrapper
```

## Practical Example

```python
import time
from functools import wraps

def timer(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        print(f"{func.__name__} took {time.perf_counter() - start:.4f}s")
        return result
    return wrapper

@timer
def heavy():
    return sum(i * i for i in range(10**6))

heavy()   # prints: heavy took 0.05s
```

## Key Principles

- A decorator takes a function and returns a replacement function — applied with `@decorator` above the `def`.
- Use `*args, **kwargs` so the wrapper accepts any arguments the original does.
- Always apply `@functools.wraps(func)` to the wrapper to keep the original `__name__`, `__doc__`, and signature metadata.
- Common uses: logging, timing, caching (`functools.lru_cache`), access control, retries — cross-cutting concerns kept out of the core logic.

## Summary

Decorators leverage first-class functions to wrap a target function with extra behaviour, applied cleanly via `@`. Forward arguments with `*args, **kwargs` and preserve metadata with `functools.wraps`. They're the idiomatic way to add logging, timing, caching, and similar concerns without editing the wrapped function.
