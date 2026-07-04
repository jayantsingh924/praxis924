---
title: Defining and Using Functions
technology: Python
framework: Python Core
level: intermediate
topic: Functions
order: 9
summary: ''
---

# Defining and Using Functions

## Main Explanation

Functions are a fundamental concept in programming, and in Python, they are defined using the `def` keyword. A function is a reusable block of code that runs only when called, making it a powerful tool for organizing and structuring code. 

### Defining Functions
To define a function, you use the `def` keyword followed by the function name and parameters in parentheses. For example:
```python
def greet(name):
    return f"Hello, {name}!"
```
This function takes a `name` parameter and returns a greeting message. You can call this function by passing the required argument, like `print(greet("Alice"))`, which would output "Hello, Alice!".

### Functions as First-Class Citizens
In Python, functions are first-class citizens, meaning they can be passed as arguments to other functions, returned from functions, and assigned to variables. This flexibility allows for advanced programming techniques, such as higher-order functions and function composition.

### Variable Scopes
Python functions have three types of variable scopes:
* **Local Scope**: Variables declared inside a function are local to it and cannot be accessed outside the function.
* **Global Scope**: Variables declared outside functions are global and can be accessed from anywhere in the code. To modify a global variable inside a function, you need to use the `global` keyword.
* **Enclosing Scope (nonlocal)**: This scope refers to the outer nested functions. You can use the `nonlocal` keyword to modify variables in enclosing scopes.

### Lambda Functions
Lambda functions are small anonymous functions defined with the `lambda` keyword. They can take any number of arguments but can only have one expression. For example:
```python
add_lambda = lambda x, y: x + y
```
This lambda function is equivalent to a regular function defined as:
```python
def add(x, y):
    return x + y
```
### Function Arguments and Parameters
Python functions support various types of arguments and parameters, including:
* Positional arguments: passed in the order they are defined
* Keyword arguments: passed using the parameter name
* Default parameter values: assigned a default value if not provided

For example:
```python
def greet_user(name, message="Welcome"):
    return f"{message}, {name}!"
```
You can call this function using positional or keyword arguments:
```python
greet_user("Alice")                  # "Welcome, Alice!"
greet_user("Bob", message="Hi")       # "Hi, Bob!"
```
### Decorators
Decorators are functions that take another function as an argument, wrap its execution, and return the wrapper. They are often used to extend or modify the behavior of existing functions. For example:
```python
def my_decorator(func):
    def wrapper():
        print("Something before the function runs.")
        func()
        print("Something after the function runs.")
    return wrapper

@my_decorator
def say_hello():
    print("Hello!")

say_hello()
```
This decorator will print messages before and after the `say_hello` function is called.

## Practical Example

Let's consider a real-world scenario where we want to create a simple banking system with functions to deposit and withdraw money. We'll define a function `create_account` that takes an initial balance as an argument and returns another function that manages the account.

```python
def create_account(balance):
    def deposit(amount):
        nonlocal balance
        balance += amount
        return balance

    def withdraw(amount):
        nonlocal balance
        if amount > balance:
            return "Insufficient funds"
        balance -= amount
        return balance

    return deposit, withdraw

# Create a new account with an initial balance of $1000
deposit, withdraw = create_account(1000)

# Deposit $500
new_balance = deposit(500)
print(f"Balance after deposit: ${new_balance}")  # Balance after deposit: $1500

# Withdraw $200
new_balance = withdraw(200)
print(f"Balance after withdrawal: ${new_balance}")  # Balance after withdrawal: $1300
```

In this example, we define a `create_account` function that returns two nested functions: `deposit` and `withdraw`. These functions have access to the `balance` variable in the enclosing scope and can modify it using the `nonlocal` keyword. We then create a new account, deposit $500, and withdraw $200, demonstrating how functions can be used to manage complex logic and state.

This example showcases several key concepts:

*   Functions as first-class citizens: We pass functions as arguments and return them from other functions.
*   Enclosing scope: The `deposit` and `withdraw` functions access and modify the `balance` variable in the enclosing scope.
*   Lambda functions are not used in this example, but we could replace the `deposit` and `withdraw` functions with lambda functions if they only contained a single expression.
*   Default arguments are not used in this example, but we could modify the `create_account` function to have a default initial balance if no argument is provided.
*   Decorators are not used in this example, but we could create a decorator to log transactions or perform other tasks before or after the `deposit` and `withdraw` functions are called.

## Key Principles

* A function is a reusable block of code that runs only when called and is defined using the `def` keyword.
* Functions are first-class citizens, meaning they can be passed as arguments to other functions, returned from functions, and assigned to variables.
* Variables have different scopes: local (inside a function), global (outside functions), and enclosing (outer nested functions).
* The `global` keyword is used to modify a global variable inside a function, while `nonlocal` is used to modify variables in enclosing scopes.
* Lambda functions are small anonymous functions defined with the `lambda` keyword that can take any number of arguments but can only have one expression.
* Functions support positional arguments, keyword arguments, and default parameter values.
* Decorators are functions that take another function as an argument, wrap its execution, and return the wrapper, allowing for modification of the original function's behavior.

## Summary

This lesson covers the fundamentals of defining and using functions in Python. It introduces the concept of functions as reusable blocks of code, defined using the `def` keyword, and explains how they can be passed as arguments, returned from functions, and assigned to variables. The lesson also explores variable scopes, including local, global, and enclosing scopes, and discusses lambda functions as small anonymous functions. Additionally, it delves into function arguments and parameters, including positional, keyword, and default arguments, and touches on decorators as functions that wrap and modify the execution of other functions.
