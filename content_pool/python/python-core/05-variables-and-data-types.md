---
title: Variables and Data Types
technology: Python
framework: Python Core
level: basic
topic: Variables
order: 5
summary: ''
---

# Variables and Data Types

## Main Explanation

In Python, variables are declared without the need for any keyword, and their type is automatically assigned at runtime, a concept known as **dynamic typing**. This means that the data type of a variable is determined by the type of value it holds, rather than by a explicit type declaration. For example:
```python
name = "Jayant"      # str
age = 25             # int
score = 98.5         # float
is_active = True     # bool
```
To check the type of a variable, you can use the `type()` function, which returns the type of the given object. Alternatively, you can use the `isinstance()` function to check if an object is an instance of a particular class. For example:
```python
type(42)        # <class 'int'>
type("hello")   # <class 'str'>
isinstance(42, int)  # True
```
Python also supports type conversion, which allows you to convert a value from one type to another. This can be done using functions such as `int()`, `str()`, and `float()`. For example:
```python
int("42")       # 42
str(42)         # "42"
float("3.14")   # 3.14
list((1, 2, 3)) # [1, 2, 3]
```
It's worth noting that Python has both mutable and immutable types. Mutable types, such as `list`, `dict`, and `set`, can be changed after creation, while immutable types, such as `int`, `str`, and `tuple`, cannot be changed and modifying them creates a new object.

In addition to understanding the basics of variables and data types, it's also important to understand the difference between the `is` and `==` operators. The `==` operator compares the values of two objects, while the `is` operator compares their memory addresses (object identity). For example:
```python
a = [1, 2]
b = [1, 2]
a == b   # True  (same values)
a is b   # False (different objects in memory)
```
Python has a variety of built-in data types, including `int`, `float`, `str`, `bool`, `list`, `dict`, `tuple`, and `set`. Each of these types has its own use case, such as counting and indexing with `int`, decimal values with `float`, text with `str`, and conditions with `bool`.

| Type | Example | Use case |
|---|---|---|
| `int` | `42` | Counting, indexing |
| `float` | `3.14` | Decimal values |
| `str` | `"hello"` | Text |
| `bool` | `True/False` | Conditions |
| `list` | `[1, 2, 3]` | Ordered collection |
| `dict` | `{"key": "val"}` | Key-value data |
| `tuple` | `(1, 2)` | Immutable list |
| `set` | `{1, 2, 3}` | Unique values |

Finally, Python also supports type hinting, which allows you to specify the expected types of variables, function parameters, and return values. Type hints are not enforced at runtime by the interpreter but are checked by static analyzers or IDEs. For example:
```python
from typing import List, Dict, Union, Optional

# Basic type hints
def process_user(name: str, score: int) -> str:
    return f"User {name} scored {score}"

# Complex types
def sum_scores(scores: List[float]) -> float:
    return sum(scores)

# Optional values (can be None)
def find_user(user_id: int) -> Optional[str]:
    # returns str or None
    return "Jayant" if user_id == 1 else None
```

## Practical Example

Let's consider a real-world example of a student management system. We want to store information about a student, including their name, age, score, and whether they are active or not. We can use Python variables to store this information.

```python
# Declare variables
name = "Jayant"      # str
age = 25             # int
score = 98.5         # float
is_active = True     # bool

# Print the variables
print("Name:", name)
print("Age:", age)
print("Score:", score)
print("Is Active:", is_active)
```

In this example, we declare four variables: `name`, `age`, `score`, and `is_active`. We then print the values of these variables to the console.

We can also use type checking to verify the data type of a variable. For example:

```python
# Check the type of a variable
print(type(name))    # <class 'str'>
print(type(age))     # <class 'int'>
print(type(score))   # <class 'float'>
print(type(is_active)) # <class 'bool'>
```

Additionally, we can use type conversion to convert a variable from one data type to another. For example:

```python
# Convert a string to an integer
age_str = "25"
age_int = int(age_str)
print(age_int)       # 25

# Convert an integer to a string
age_str = str(age)
print(age_str)        # "25"
```

This example demonstrates how to use variables and data types in a real-world scenario. By understanding how to declare and use variables, you can write more effective and efficient Python code.

## Key Principles

* In Python, variables do not require a keyword to declare and are dynamically typed.
* Variables can hold different data types, including `int`, `float`, `str`, `bool`, `list`, `dict`, `tuple`, and `set`.
* The `type()` function can be used to check the data type of a variable.
* The `isinstance()` function checks if an object is an instance of a particular class.
* Type conversion can be performed using functions like `int()`, `str()`, `float()`, and `list()`.
* Mutable types (`list`, `dict`, `set`) can be changed after creation, while immutable types (`int`, `str`, `tuple`) cannot.
* The `==` operator compares values, while the `is` operator compares memory addresses (object identity).
* Type hints can be used to specify the expected types of variables, function parameters, and return values, but are not enforced at runtime.
* Common data types and their use cases include:
  + `int` for counting and indexing
  + `float` for decimal values
  + `str` for text
  + `bool` for conditions
  + `list` for ordered collections
  + `dict` for key-value data
  + `tuple` for immutable lists
  + `set` for unique values

## Summary

In this lesson, you learned about variables and data types in Python. Python uses dynamic typing, where the type is automatically assigned at runtime. You discovered how to declare variables, check their types, and convert between types. The lesson also covered common data types, including `int`, `float`, `str`, `bool`, `list`, `dict`, `tuple`, and `set`, as well as the concepts of mutable and immutable types. Additionally, you were introduced to type hinting, which allows you to specify expected types for variables, function parameters, and return values, although these hints are not enforced at runtime.
