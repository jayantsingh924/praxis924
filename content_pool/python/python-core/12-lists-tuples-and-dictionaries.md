---
title: Lists, Tuples, and Dictionaries
technology: Python
framework: Python Core
level: intermediate
topic: Data Structures
order: 12
summary: ''
---

# Lists, Tuples, and Dictionaries

## Main Explanation

Data structures are a fundamental concept in programming, and Python provides several built-in data types to store and manipulate data. In this section, we will explore three essential data structures in Python: lists, tuples, and dictionaries.

### Lists
A list is an ordered collection of values that can be of any data type, including strings, integers, floats, and other lists. Lists are denoted by square brackets `[]` and are mutable, meaning they can be modified after creation. Lists are useful when you need to store a collection of items that may need to be changed or updated. For example: `[1, 2, 3]` or `["hello", "world"]`.

### Tuples
A tuple is an immutable list, meaning it cannot be changed after creation. Tuples are denoted by parentheses `()` and are useful when you need to store a collection of items that should not be modified. For example: `(1, 2, 3)` or `("hello", "world")`. Tuples are also more memory-efficient than lists because they are immutable.

### Dictionaries
A dictionary is an unordered collection of key-value pairs. Dictionaries are denoted by curly brackets `{}` and are mutable, meaning they can be modified after creation. Dictionaries are useful when you need to store data with a specific key or identifier. For example: `{"name": "John", "age": 30}`. Dictionaries can also be created using dictionary comprehensions, which provide a concise way to create dictionaries from existing data. For example: `{x: x**2 for x in range(5)}` creates a dictionary with keys from 0 to 4 and values that are the square of the key.

### Comprehensions
Comprehensions are a powerful tool in Python that allow you to create lists, dictionaries, and sets in a concise and readable way. List comprehensions, dictionary comprehensions, and set comprehensions are all available in Python. For example, a dictionary comprehension can be used to create a dictionary from an existing list or other data structure. Set comprehensions can be used to create a set of unique values from an existing list or other data structure.

### Mutable and Immutable Types
In Python, data types can be either mutable or immutable. Mutable types can be changed after creation, while immutable types cannot be changed and modifying them creates a new object. Lists, dictionaries, and sets are mutable, while integers, strings, and tuples are immutable.

### Comparing Values and Objects
In Python, the `==` operator is used to compare the values of two objects, while the `is` operator is used to compare the memory addresses of two objects. For example, `a = [1, 2]` and `b = [1, 2]` are two separate lists with the same values, so `a == b` returns `True`, but `a is b` returns `False`.

### Functions with Arbitrary Arguments
Functions in Python can accept arbitrary positional arguments using the `*args` syntax and arbitrary keyword arguments using the `**kwargs` syntax. The `*args` syntax returns a tuple of positional arguments, while the `**kwargs` syntax returns a dictionary of keyword arguments. For example: `def print_args(*args, **kwargs):` can be used to print the arguments passed to a function.

By understanding these data structures and concepts, you can write more efficient and effective Python code. Whether you're working with lists, tuples, dictionaries, or other data structures, Python provides a wide range of tools and features to help you get the job done.

## Practical Example

Let's consider a real-world scenario where we have a list of students with their names and ages, and we want to create a dictionary where the keys are the student names and the values are their corresponding ages. We also want to filter out students who are under 18 years old.

```python
# Define a list of students
students = [
    {"name": "John", "age": 20},
    {"name": "Alice", "age": 17},
    {"name": "Bob", "age": 22},
    {"name": "Charlie", "age": 19}
]

# Use a dictionary comprehension to create a new dictionary with students who are 18 or older
eligible_students = {student["name"]: student["age"] for student in students if student["age"] >= 18}

# Print the resulting dictionary
print(eligible_students)
```

When you run this code, it will output:
```python
{'John': 20, 'Bob': 22, 'Charlie': 19}
```

In this example, we used a dictionary comprehension to create a new dictionary `eligible_students` that only includes students who are 18 or older. The comprehension iterates over the `students` list and uses the `name` and `age` values from each dictionary to create a new key-value pair in the resulting dictionary.

This code demonstrates the use of dictionary comprehensions, conditional filtering, and basic data structures like lists and dictionaries. It also showcases how to create a new data structure from an existing one using a concise and readable syntax.

## Key Principles

* Lists are mutable, ordered collections of values that can be of any data type, including strings, integers, floats, and other lists.
* Tuples are immutable, ordered collections of values that can be of any data type, including strings, integers, floats, and other tuples.
* Dictionaries are mutable, unordered collections of key-value pairs where each key is unique and maps to a specific value.
* Sets are mutable, unordered collections of unique values.
* The `is` operator checks for object identity, while the `==` operator checks for equality of values.
* Comprehensions can be used to create lists, dictionaries, and sets in a concise and readable way.
* Dictionary comprehensions create a new dictionary from an iterable of key-value pairs.
* Set comprehensions automatically remove duplicate values.
* Mutable data types (`list`, `dict`, `set`) can be changed after creation, while immutable data types (`int`, `str`, `tuple`) cannot be changed and modifying them creates a new object.

## Summary

This lesson covers the fundamentals of lists, tuples, and dictionaries in Python. It explains the characteristics of each data structure, including mutability and immutability, and provides examples of how to create and use them. Key concepts include the differences between mutable types (`list`, `dict`, `set`) and immutable types (`int`, `str`, `tuple`), as well as how to compare values using `==` and object identity using `is`. Additionally, the lesson touches on dictionary and set comprehensions, and introduces the use of arbitrary arguments (`*args` and `**kwargs`) in functions. By the end of this lesson, learners will have a solid understanding of these essential data structures and be able to apply them in their Python programming.
