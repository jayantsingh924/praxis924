---
title: 'Control Flow: Conditional Statements and Loops'
technology: Python
framework: Python Core
level: basic
topic: Control Flow
order: 7
summary: ''
---

# Control Flow: Conditional Statements and Loops

## Main Explanation

Control flow is a fundamental concept in programming that defines the execution order of code statements. In Python, control flow is managed using indentation to define code blocks. There are several types of control flow statements, including conditional statements and loops.

### Conditional Statements
Conditional statements are used to execute different blocks of code based on certain conditions. The most common types of conditional statements in Python are `if`, `elif`, and `else`. The `if` statement is used to check if a condition is true, and if it is, the code block following the `if` statement is executed. The `elif` statement is used to check another condition if the initial `if` condition is false. The `else` statement is used to execute a block of code if all the previous conditions are false.

```python
score = 85

if score >= 90:
    print("A")
elif score >= 80:
    print("B")
else:
    print("C")
```

In addition to `if-elif-else` statements, Python also supports pattern matching using the `match-case` statement, which was introduced in Python 3.10. This statement is similar to a switch-case statement in other languages.

```python
status = 404

match status:
    case 200:
        print("Success")
    case 404:
        print("Not Found")
    case _:
        print("Unknown Status")
```

### Loops
Loops are used to execute a block of code repeatedly for a specified number of times. There are two main types of loops in Python: `for` loops and `while` loops. A `for` loop is used to iterate over a sequence, such as a list, tuple, string, or dictionary.

```python
for i in range(3):
    print(i) # 0, 1, 2
```

A `while` loop is used to execute a block of code as long as a certain condition is true.

```python
count = 0
while count < 3:
    print(count)
    count += 1
```

### Loop Control Statements
Loop control statements are used to control the flow of a loop. There are three main types of loop control statements in Python: `break`, `continue`, and `pass`. The `break` statement is used to terminate a loop immediately. The `continue` statement is used to skip the rest of the current iteration and move to the next iteration. The `pass` statement is a null statement that is used as a placeholder.

### Event Loop
The event loop is a concept in asynchronous programming that manages and distributes the execution of different tasks. It listens for events and handles them in a single-thread cycle. The event loop is at the center of asynchronous programming in Python.

In summary, control flow is a crucial concept in programming that defines the execution order of code statements. Python supports various types of control flow statements, including conditional statements, loops, and loop control statements. Understanding these concepts is essential for writing efficient and effective code.

## Practical Example

Let's consider a simple e-commerce application where we want to process a list of orders. We'll use a `for` loop to iterate over the orders, and conditional statements to handle different order statuses. We'll also use loop control statements to skip or terminate the loop as needed.

```python
# Define a list of orders
orders = [
    {"id": 1, "status": "pending"},
    {"id": 2, "status": "shipped"},
    {"id": 3, "status": "cancelled"},
    {"id": 4, "status": "pending"},
    {"id": 5, "status": "delivered"}
]

# Iterate over the orders
for order in orders:
    # Check the order status
    match order["status"]:
        case "pending":
            print(f"Order {order['id']} is pending")
        case "shipped":
            print(f"Order {order['id']} has been shipped")
            # Skip the rest of the current iteration if the order is shipped
            continue
        case "cancelled":
            print(f"Order {order['id']} has been cancelled")
            # Terminate the loop if the order is cancelled
            break
        case _:
            print(f"Unknown status for order {order['id']}")

    # This code will be skipped if the order is shipped or cancelled
    print(f"Processing order {order['id']}...")
```

In this example, we use a `for` loop to iterate over the orders, and a `match` statement to check the order status. We use the `continue` statement to skip the rest of the current iteration if the order is shipped, and the `break` statement to terminate the loop if the order is cancelled. The `pass` statement is not used in this example, but it could be used as a placeholder if we needed to add more logic in the future.

## Key Principles

* Control flow defines the execution order of code statements in Python.
* Python uses indentation to define code blocks.
* The `break` statement terminates a loop immediately.
* The `continue` statement skips the rest of the current iteration and moves to the next.
* The `pass` statement is a null statement, used as a placeholder.
* A `for` loop iterates over a sequence (list, tuple, string, dictionary).
* A `while` loop runs as long as a condition is true.
* Conditional statements (`if`, `elif`, `else`) control the flow of a program based on conditions.
* Pattern matching (`match-case`) is used for conditional execution based on specific values, introduced in Python 3.10.
* The `match-case` statement is similar to `switch-case` in other languages, with a default case specified by `_`.

## Summary

This lesson covers control flow in Python, including conditional statements and loops. It introduces the `if`, `elif`, and `else` statements for conditionals, as well as the `for` and `while` loops for iteration. Additionally, it touches on loop control statements like `break`, `continue`, and `pass`, and provides an overview of pattern matching with `match` and `case`. By the end of this lesson, learners will understand how to manage the execution order of code statements using indentation, conditionals, loops, and other control flow mechanisms in Python.
