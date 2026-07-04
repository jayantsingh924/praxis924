---
title: Operator Precedence
technology: Grounding Test
framework: Python Arithmetic
level: basic
topic: Arithmetic
order: 4
summary: Learn the order Python applies arithmetic operators and how parentheses override
  it.
---

# Operator Precedence

## Main Explanation

When an expression mixes operators, Python evaluates them in a fixed **order of precedence** — higher-precedence operators run first. For arithmetic the order (high to low) is:

1. `()` parentheses
2. `**` exponentiation
3. unary `-x` (negation)
4. `*`, `/`, `//`, `%`
5. `+`, `-`

```python
2 + 3 * 4      # 14, not 20  (multiplication before addition)
(2 + 3) * 4    # 20          (parentheses first)
2 ** 3 ** 2    # 512         (** is right-associative: 2 ** (3 ** 2))
-3 ** 2        # -9          (** before unary minus: -(3 ** 2))
```

Operators of equal precedence are evaluated **left to right** (left-associative) — except `**`, which is right-associative.

## Practical Example

```python
# Average of three numbers — parentheses make intent explicit
a, b, c = 4, 8, 6
avg = (a + b + c) / 3        # 6.0

# Without parentheses this would be wrong:
wrong = a + b + c / 3        # 4 + 8 + 2.0 = 14.0
```

## Key Principles

- Multiplication/division bind tighter than addition/subtraction.
- `**` has very high precedence and is right-associative.
- When in doubt, **add parentheses** — they make intent clear and prevent subtle bugs, even when not strictly required.
- Equal-precedence operators evaluate left to right.

## Summary

Python resolves mixed expressions by operator precedence: parentheses, then `**`, then unary minus, then `* / // %`, then `+ -`, with left-to-right associativity (except right-associative `**`). Use parentheses liberally to make the evaluation order explicit and avoid mistakes.
