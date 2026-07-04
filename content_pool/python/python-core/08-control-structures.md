---
title: Control Structures
technology: Python
framework: Python Core
level: basic
topic: Control
order: 8
summary: ''
---

# Control Structures

## Main Explanation

Control structures are the backbone of any programming language, and Python is no exception. At its core, control flow defines the execution order of code statements, with Python using indentation to define code blocks. This structure is essential for managing the flow of a program, allowing developers to dictate the order in which statements are executed.

### Loop Control
Loops are a fundamental control structure in Python, used to repeat a set of statements for a specified number of iterations. There are two primary types of loops: `for` and `while`. A `for` loop iterates over a sequence, such as a list, tuple, string, or dictionary, whereas a `while` loop runs as long as a condition is true.

```python
# for loop
for i in range(3):
    print(i) # 0, 1, 2

# while loop
count = 0
while count < 3:
    print(count)
    count += 1
```

Within these loops, Python provides several loop control statements to manipulate the flow of execution. The `break` statement terminates the loop immediately, while the `continue` statement skips the rest of the current iteration and moves to the next. The `pass` statement is a null statement, used as a placeholder when a statement is required syntactically but no execution of code is necessary.

### Context Managers
In addition to loop control, Python also provides context managers to manage resources, ensuring that setup and teardown tasks are executed safely and reliably. Context managers can be used to handle tasks such as opening and closing files, locks, or databases. The `contextlib` module allows developers to create context managers using generator functions decorated with the `@contextmanager` decorator.

```python
from contextlib import contextmanager

@contextmanager
def my_context():
    print("Setup resource")
    try:
        yield "Resource Value"
    finally:
        print("Teardown resource")
```

In this example, everything before the `yield` statement runs during setup, and everything in the `finally` block runs during teardown. This ensures that resources are properly cleaned up, even if exceptions occur.

### Decorator Pattern
The decorator pattern is a design pattern that allows developers to dynamically add responsibilities or behaviors to an object without subclassing. Python supports this pattern natively using function and class decorators. The `@contextmanager` decorator is an example of this pattern, wrapping the execution of a generator function to create a context manager.

By combining these control structures, developers can create complex and robust programs that manage resources efficiently and handle errors effectively. Understanding control flow, loop control, context managers, and the decorator pattern is essential for any Python developer, and is crucial for building scalable and maintainable applications.

## Practical Example

Let's consider a real-world scenario where we want to iterate over a list of numbers and print each number, but we want to stop the iteration when we encounter a specific number, say 5. We can use a `for` loop along with the `break` statement to achieve this.

```python
numbers = [1, 2, 3, 4, 5, 6, 7, 8, 9]
for num in numbers:
    if num == 5:
        break
    print(num)
```

In this example, the loop will iterate over the `numbers` list and print each number until it encounters the number 5. When it encounters 5, the `break` statement will terminate the loop immediately, and the program will continue executing the code after the loop.

Alternatively, let's say we want to skip the number 5 and continue iterating over the rest of the list. We can use the `continue` statement instead of `break`.

```python
numbers = [1, 2, 3, 4, 5, 6, 7, 8, 9]
for num in numbers:
    if num == 5:
        continue
    print(num)
```

In this case, when the loop encounters the number 5, the `continue` statement will skip the rest of the current iteration and move on to the next iteration, effectively skipping the number 5.

We can also use the `pass` statement as a placeholder when we don't want to execute any code for a particular condition.

```python
numbers = [1, 2, 3, 4, 5, 6, 7, 8, 9]
for num in numbers:
    if num == 5:
        pass
    print(num)
```

In this example, when the loop encounters the number 5, the `pass` statement will do nothing, and the loop will continue executing the code after the `if` statement, effectively printing all numbers including 5.

## Key Principles

* Control flow defines the execution order of code statements in Python.
* Indentation is used to define code blocks in Python.
* The `break` statement terminates a loop immediately.
* The `continue` statement skips the rest of the current iteration and moves to the next.
* The `pass` statement is a null statement, used as a placeholder.
* `for` loops iterate over a sequence, such as a list, tuple, string, or dictionary.
* `while` loops run as long as a condition is true.
* Context managers ensure that setup and teardown tasks are executed safely and reliably.
* The `@contextmanager` decorator allows you to create context managers using generator functions.

## Summary

This lesson covers control structures in Python, including loop control statements (`break`, `continue`, `pass`) and loops (`for`, `while`). It also touches on control flow, which defines the execution order of code statements, and context managers, which manage resources and ensure setup and teardown tasks are executed safely. Key concepts include using indentation to define code blocks, iterating over sequences with `for` loops, and running conditional loops with `while` loops. Additionally, the lesson introduces context managers and the `@contextmanager` decorator for managing resources.
