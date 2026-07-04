---
title: Modulo and Exponentiation
technology: Grounding Test
framework: Python Arithmetic
level: basic
topic: Arithmetic
order: 6
summary: Use the remainder operator (%) and the power operator (**), including pow()
  with a modulus.
---

# Modulo and Exponentiation

## Main Explanation

The **modulo** operator `%` returns the remainder after division:

```python
17 % 5     # 2   (17 = 3*5 + 2)
10 % 2     # 0   (even -> remainder 0)
```

The result takes the sign of the **divisor** in Python:

```python
-7 % 3     # 2
7 % -3     # -2
```

The **exponentiation** operator `**` raises a number to a power:

```python
2 ** 10    # 1024
9 ** 0.5   # 3.0   (fractional exponent = root)
```

The built-in `pow(base, exp, mod)` computes `(base ** exp) % mod` efficiently — important in cryptography and large-number math:

```python
pow(2, 10)        # 1024
pow(2, 10, 1000)  # 24   (1024 % 1000)
```

## Practical Example

```python
# Is a number even? Check the remainder when divided by 2.
def is_even(n):
    return n % 2 == 0

# Wrap an index around a list of length n (circular buffer)
def next_index(i, n):
    return (i + 1) % n      # 0,1,2,...,n-1,0,1,...

# Compound interest: principal * (1 + rate) ** years
1000 * (1 + 0.05) ** 3      # 1157.625
```

## Key Principles

- `%` gives the remainder; in Python the result has the **sign of the divisor**.
- A very common idiom: `n % 2 == 0` tests for even numbers; `x % k == 0` tests divisibility by `k`.
- `**` does powers, and fractional exponents compute roots (`x ** 0.5` is the square root).
- Use three-argument `pow(base, exp, mod)` for fast modular exponentiation instead of `(base ** exp) % mod`.

## Summary

`%` returns the division remainder (sign follows the divisor) and is the standard way to test evenness or divisibility and to wrap indices. `**` raises to a power, with fractional exponents giving roots. For modular powers, prefer `pow(base, exp, mod)`.
