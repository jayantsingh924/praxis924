---
title: The math Module
technology: Grounding Test
framework: Python Arithmetic
level: intermediate
topic: Arithmetic
order: 8
summary: Use Python's math module for roots, rounding, constants, and trigonometry.
---

# The math Module

## Main Explanation

The standard-library `math` module provides numeric functions and constants beyond the basic operators. Import it before use:

```python
import math

math.sqrt(16)     # 4.0
math.floor(3.7)   # 3   (round down to int)
math.ceil(3.2)    # 4   (round up to int)
math.pi           # 3.141592653589793
math.e            # 2.718281828459045
```

Useful functions include:

- `math.sqrt(x)` — square root; `math.pow(x, y)` — float power.
- `math.floor(x)` / `math.ceil(x)` — round down / up to an integer.
- `math.factorial(n)`, `math.gcd(a, b)` — integer math.
- `math.log(x, base)`, `math.log10(x)`, `math.log2(x)` — logarithms.
- `math.sin`, `math.cos`, `math.radians`, `math.degrees` — trigonometry (angles in radians).
- `math.isclose(a, b)` — safe float comparison.

## Practical Example

```python
import math

# Distance between two points
def distance(x1, y1, x2, y2):
    return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)

distance(0, 0, 3, 4)        # 5.0

# Area of a circle
def circle_area(r):
    return math.pi * r ** 2

# Compare floats safely (0.1 + 0.2 != 0.3 exactly)
math.isclose(0.1 + 0.2, 0.3)   # True
```

## Key Principles

- `import math` first; its functions operate on (and usually return) floats.
- Use `math.floor`/`math.ceil` for directional rounding to integers; use the built-in `round()` for nearest-value rounding.
- Trig functions expect **radians** — convert with `math.radians(degrees)`.
- Never compare floats with `==`; use `math.isclose()` to avoid binary floating-point surprises.

## Summary

The `math` module adds roots, logs, factorials, constants (`pi`, `e`), trigonometry, and float-safe comparison to Python. Import it, remember trig works in radians, prefer `math.isclose()` over `==` for floats, and pick `floor`/`ceil` vs `round()` based on the rounding behaviour you need.
