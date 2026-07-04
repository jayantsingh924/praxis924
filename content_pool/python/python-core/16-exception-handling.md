---
title: Exception Handling
technology: Python
framework: Python Core
level: intermediate
topic: Robustness
order: 16
summary: Handle runtime errors gracefully with try/except/else/finally and raise meaningful
  exceptions.
---

# Exception Handling

## Main Explanation

When something goes wrong at runtime, Python **raises an exception**. If nothing handles it, the program stops with a traceback. The `try`/`except` block lets you catch and respond to errors:

```python
try:
    value = int(user_input)
except ValueError:
    print("That wasn't a number.")
```

The full structure has four parts:

```python
try:
    result = risky()
except (KeyError, IndexError) as err:   # catch specific types
    print("lookup failed:", err)
else:
    print("ok:", result)                # runs only if no exception
finally:
    cleanup()                           # always runs (success or failure)
```

You can signal your own errors with `raise`, and define custom exception types by subclassing `Exception`:

```python
class InsufficientFunds(Exception):
    pass

raise InsufficientFunds("balance too low")
```

## Practical Example

```python
def safe_divide(a, b):
    try:
        return a / b
    except ZeroDivisionError:
        return None
    finally:
        print("division attempted")

safe_divide(10, 2)   # prints message, returns 5.0
safe_divide(10, 0)   # prints message, returns None
```

## Key Principles

- Catch **specific** exception types, not a bare `except:` — broad catches hide bugs.
- Use `else` for code that should run only when no exception occurred, and `finally` for cleanup that must always run (closing files, releasing locks).
- **Raise** exceptions for truly exceptional conditions; don't use them for ordinary control flow.
- Add context with `raise NewError(...) from err` to preserve the original cause.
- Prefer custom exception classes for domain errors so callers can handle them precisely.

## Summary

Exceptions represent runtime errors; `try`/`except` catches them, `else` runs on success, and `finally` always runs for cleanup. Catch specific types, raise meaningful (often custom) exceptions for exceptional cases, and avoid bare catches so real bugs stay visible.
