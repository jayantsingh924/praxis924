---
title: Modules and Packages
technology: Python
framework: Python Core
level: intermediate
topic: Code Organization
order: 20
summary: Organize code across files with modules and packages, and import what you
  need cleanly.
---

# Modules and Packages

## Main Explanation

A **module** is simply a `.py` file. Its top-level names (functions, classes, variables) can be reused elsewhere via `import`:

```python
# math_utils.py
def square(n):
    return n * n

# main.py
import math_utils
math_utils.square(5)        # 25

from math_utils import square
square(5)                    # 25

from math_utils import square as sq   # alias
```

A **package** is a directory of modules. With an `__init__.py` (or as a namespace package), the directory becomes importable with dotted paths:

```text
shop/
  __init__.py
  cart.py
  payments/
    __init__.py
    stripe.py
```

```python
from shop.payments import stripe
```

The standard library ships hundreds of modules (`math`, `json`, `datetime`, `os`, `collections`). Third-party packages are installed with `pip` and imported the same way.

## Practical Example

```python
# guard so code runs only when the file is executed directly, not when imported
def main():
    print("running as a script")

if __name__ == "__main__":
    main()
```

```python
from collections import Counter
from datetime import date

Counter("banana")     # Counter({'a': 3, 'n': 2, 'b': 1})
date.today().year
```

## Key Principles

- Each `.py` file is a module; group related modules into a package directory.
- Prefer explicit imports (`from pkg import thing`) over `from pkg import *`, which pollutes the namespace.
- Use `if __name__ == "__main__":` to separate importable code from script-only code.
- Modules are executed once and cached on first import; later imports reuse the cached module.
- Lean on the standard library before reaching for a dependency.

## Summary

Modules (`.py` files) and packages (directories of modules) let you split a program into reusable, named units imported via `import`/`from`. Use explicit imports, the `__name__ == "__main__"` guard, and the rich standard library to keep code organized and maintainable.
