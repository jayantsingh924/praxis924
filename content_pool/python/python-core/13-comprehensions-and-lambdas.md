---
title: Comprehensions and Lambdas
technology: Python
framework: Python Core
level: intermediate
topic: Functional Python
order: 13
summary: Write concise, readable transformations with comprehensions and small anonymous
  functions.
---

# Comprehensions and Lambdas

## Main Explanation

A **comprehension** is a compact way to build a new collection from an existing iterable in a single expression. Python supports list, set, and dictionary comprehensions:

```python
squares = [n * n for n in range(5)]          # list  -> [0, 1, 4, 9, 16]
evens   = {n for n in range(10) if n % 2 == 0}  # set  -> {0, 2, 4, 6, 8}
lengths = {w: len(w) for w in ["hi", "bye"]}    # dict -> {'hi': 2, 'bye': 3}
```

The general shape is `expression for item in iterable if condition`. The `if` clause is optional and filters items.

A **lambda** is a small anonymous function written inline: `lambda args: expression`. It returns the value of its single expression and is handy when a function is needed briefly — typically as an argument to `sorted`, `map`, `filter`, or `max`.

```python
add = lambda a, b: a + b
add(2, 3)  # 5
```

## Practical Example

```python
people = [{"name": "Ana", "age": 30}, {"name": "Bo", "age": 22}]

# Sort by a computed key using a lambda
by_age = sorted(people, key=lambda p: p["age"])

# Transform + filter in one comprehension
names_of_adults = [p["name"] for p in people if p["age"] >= 18]

# A generator expression (parentheses) is lazy — great for large data
total_age = sum(p["age"] for p in people)
```

## Key Principles

- Prefer a comprehension over a manual `for` loop that only appends to a list — it's clearer and faster.
- Keep comprehensions short; if you need multiple conditions or nesting that hurts readability, use a normal loop.
- Use a **generator expression** `(... for ...)` instead of a list when you only iterate once — it avoids building the whole list in memory.
- Reserve `lambda` for tiny throwaway functions; if it needs a name or more than one expression, write a `def`.

## Summary

Comprehensions build lists, sets, and dicts from iterables in one readable expression, optionally filtering with `if`. Lambdas are one-line anonymous functions, most useful as `key`/callback arguments. Both make data transformations concise — use them when they improve clarity, and fall back to loops and `def` when logic grows.
