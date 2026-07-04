---
title: Introduction to Variables and Data Types
technology: Python
framework: Python Core
level: basic
topic: Variables
order: 2
summary: ''
---

# Introduction to Variables and Data Types

## Main Explanation

In Python, variables are declared without the need for any keyword, and their type is automatically assigned at runtime, a concept known as **dynamic typing**. This means that you can assign a value to a variable, and Python will automatically determine its data type. For example:
```python
name = "Jayant"      # str
age = 25             # int
score = 98.5         # float
is_active = True     # bool
```
To verify the data type of a variable, you can use the `type()` function, which returns the type of the variable. Alternatively, you can use the `isinstance()` function to check if a variable is of a specific type. For instance:
```python
type(42)        # <class 'int'>
type("hello")   # <class 'str'>
isinstance(42, int)  # True
```
Python also supports type conversion, which allows you to convert a variable from one data type to another. This can be achieved using functions such as `int()`, `str()`, and `float()`. For example:
```python
int("42")       # 42
str(42)         # "42"
float("3.14")   # 3.14
list((1, 2, 3)) # [1, 2, 3]
```
Although Python is dynamically typed, modern engineering practices recommend using Type Hints (PEP 484) and runtime validators like **Pydantic** to build robust, self-documenting code bases. Type Hints allow you to specify the expected type of a variable, function parameter, or return value, making your code more readable and maintainable.

It's also essential to understand the difference between mutable and immutable types in Python. Mutable types, such as `list`, `dict`, and `set`, can be changed after creation, whereas immutable types, like `int`, `str`, and `tuple`, cannot be modified once created. Attempting to modify an immutable type will result in the creation of a new object.

Additionally, it's crucial to distinguish between the `is` and `==` operators. The `==` operator compares the values of two variables, while the `is` operator compares their memory addresses (object identity). For example:
```python
a = [1, 2]
b = [1, 2]
a == b   # True  (same values)
a is b   # False (different objects in memory)
```
Understanding these concepts is vital for working with variables and data types in Python, and they will help you write more efficient, readable, and maintainable code.

## Practical Example

Let's consider a real-world scenario where we need to manage student information. We can use Python variables to store student data, such as name, age, score, and whether they are active or not.

```python
# Declare variables
name = "Jayant"      # str
age = 25             # int
score = 98.5         # float
is_active = True     # bool

# Print variable values
print("Name:", name)
print("Age:", age)
print("Score:", score)
print("Is Active:", is_active)

# Check variable types
print("Type of name:", type(name))
print("Type of age:", type(age))
print("Type of score:", type(score))
print("Type of is_active:", type(is_active))

# Perform type conversion
age_str = str(age)
print("Age as string:", age_str)
print("Type of age_str:", type(age_str))

# Use type hints for function parameters and return types
def greet(name: str) -> None:
    print("Hello, " + name + "!")

greet("Jayant")
```

In this example, we declare variables to store student data, print their values, check their types, perform type conversion, and use type hints for a function. This demonstrates how Python's dynamic typing and type conversion features can be used in a practical scenario.

## Key Principles

* Variables in Python do not require a keyword to declare and have dynamic typing.
* The data type of a variable is automatically assigned at runtime.
* Use the `type()` function to check the data type of a variable.
* Use the `isinstance()` function to check if a variable is of a specific data type.
* Type conversion can be performed using functions like `int()`, `str()`, `float()`, and `list()`.
* Python is dynamically typed, but Type Hints and runtime validators like Pydantic can be used for robust code.
* Mutable types in Python include `list`, `dict`, and `set`, while immutable types include `int`, `str`, and `tuple`.
* The `==` operator compares values, while the `is` operator compares memory addresses (object identity).

## Summary

In this lesson, you learned about variables and data types in Python, including dynamic typing, where the type is automatically assigned at runtime. You saw how to declare variables without keywords and how to use the `type()` function to check the type of a variable. You also learned about type conversion, type hinting, and the difference between mutable and immutable types. Additionally, you understood the distinction between the `is` and `==` operators for comparing values and object identities. Key concepts included:
* Dynamic typing
* Variable declaration
* Type checking and conversion
* Mutable and immutable types
* Type hinting
* Comparison operators (`is` and `==`)
