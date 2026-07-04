---
title: Integer and Float Division
technology: Grounding Test
framework: Python Arithmetic
level: basic
topic: Arithmetic
order: 5
summary: Tell apart true division (/) and floor division (//), and know the types
  they return.
---

# Integer and Float Division

## Main Explanation

Python has two division operators:

- `/` is **true division** and always returns a `float`:

  ```python
  10 / 2     # 5.0  (float, even though it divides evenly)
  7 / 2      # 3.5
  ```

- `//` is **floor division** — it divides then rounds *down* to the nearest whole number:

  ```python
  7 // 2     # 3
  -7 // 2    # -4   (floors toward negative infinity, not toward zero)
  7.0 // 2   # 3.0  (float in -> float out)
  ```

The result type of `//` follows the operands: two ints give an int; if either is a float, the result is a float.

## Practical Example

```python
total_minutes = 137
hours = total_minutes // 60      # 2
minutes = total_minutes % 60     # 17
print(f"{hours}h {minutes}m")    # 2h 17m

# Average that you want as a decimal -> use /
scores = [80, 90, 95]
average = sum(scores) / len(scores)   # 88.333...
```

## Key Principles

- `/` always yields a `float`; `//` yields the floored quotient.
- Floor division rounds **down** (toward negative infinity), so `-7 // 2` is `-4`, not `-3`.
- The type of `//` depends on operands: int//int -> int, but float involved -> float.
- Pair `//` with `%` (modulo) to split a value into a quotient and remainder.

## Summary

Use `/` for true division (always a float) and `//` for floor division (quotient rounded down). Watch the negative-number behaviour of `//` and remember that a float operand makes the result a float. Together `//` and `%` cleanly break a number into quotient and remainder.
