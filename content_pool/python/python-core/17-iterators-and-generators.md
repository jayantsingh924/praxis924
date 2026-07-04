---
title: Iterators and Generators
technology: Python
framework: Python Core
level: advanced
topic: Iteration
order: 17
summary: Understand the iterator protocol and use generators for lazy, memory-efficient
  sequences.
---

# Iterators and Generators

## Main Explanation

Iteration in Python rests on two protocols. An **iterable** is anything you can loop over (list, str, dict). Calling `iter()` on it returns an **iterator**, whose `__next__()` yields items one at a time until it raises `StopIteration`.

```python
it = iter([10, 20])
next(it)   # 10
next(it)   # 20
next(it)   # raises StopIteration
```

A **generator** is the easiest way to create an iterator: a function that uses `yield`. Each `yield` produces a value and **pauses** the function, resuming where it left off on the next call. State is preserved automatically.

```python
def countdown(n):
    while n > 0:
        yield n
        n -= 1

list(countdown(3))   # [3, 2, 1]
```

Generators are **lazy** — they compute values on demand, so they can represent huge or even infinite sequences without storing them all in memory.

## Practical Example

```python
def read_large_file(path):
    with open(path) as f:
        for line in f:           # the file object is itself a lazy iterator
            yield line.rstrip()

# Process a multi-gigabyte file one line at a time, constant memory:
for line in read_large_file("huge.log"):
    if "ERROR" in line:
        print(line)

# Generator expression: lazy, parentheses instead of brackets
first_million_squares = (n * n for n in range(1_000_000))
```

## Key Principles

- A function containing `yield` is a generator; calling it returns a generator object without running the body until you iterate.
- Generators keep their local state between `yield`s — no manual bookkeeping needed.
- Use generators (or generator expressions) for **large or streaming data** to keep memory flat.
- A generator is single-use: once exhausted, iterate a fresh one to start over.

## Summary

The iterator protocol (`iter`/`next`/`StopIteration`) powers every `for` loop. Generators — functions with `yield`, or generator expressions — are lazy iterators that produce values on demand and preserve state between calls, making them ideal for large, streaming, or infinite sequences with minimal memory.
