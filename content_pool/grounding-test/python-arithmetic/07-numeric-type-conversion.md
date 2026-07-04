---
title: Numeric Type Conversion
technology: Grounding Test
framework: Python Arithmetic
level: basic
topic: Arithmetic
order: 7
summary: Convert between int, float, and numeric strings safely, and know how mixed
  types behave.
---

# Numeric Type Conversion

## Main Explanation

Python has distinct numeric types — `int`, `float`, `complex` — and built-in functions to convert between them:

```python
int(3.9)      # 3     (truncates toward zero, does NOT round)
float(5)      # 5.0
int("42")     # 42    (parse a numeric string)
float("3.14") # 3.14
str(10)       # '10'  (number -> string)
```

In **mixed arithmetic**, Python automatically promotes to the wider type, so `int + float` is a `float`:

```python
3 + 2.0       # 5.0  (int promoted to float)
```

Converting a non-numeric string raises `ValueError`, so validate or guard input:

```python
int("12a")    # ValueError: invalid literal for int() with base 10: '12a'
```

## Practical Example

```python
def to_number(text, default=0.0):
    try:
        return float(text)
    except ValueError:
        return default

to_number("19.99")   # 19.99
to_number("n/a")     # 0.0

# Reading user input (always a string) and doing math
price = float(input("price: "))   # "9.50" -> 9.5
qty   = int(input("qty: "))       # "3" -> 3
total = price * qty
```

## Key Principles

- `int()` **truncates** the fractional part (toward zero) — use `round()` if you want rounding.
- `int + float` promotes to `float` automatically; you rarely need manual conversion for math.
- `input()` and file/CSV data are **strings** — convert before doing arithmetic.
- Wrap `int()`/`float()` on untrusted strings in `try/except ValueError` to handle bad input.

## Summary

Use `int()`, `float()`, and `str()` to convert between numeric types and text. `int()` truncates rather than rounds, mixed int/float math promotes to float, and parsing user/file strings can raise `ValueError` — so guard conversions of untrusted input.
