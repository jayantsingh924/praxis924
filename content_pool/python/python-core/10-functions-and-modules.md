---
title: Functions and Modules
technology: Python
framework: Python Core
level: intermediate
topic: Functions
order: 10
summary: ''
---

# Functions and Modules

## Main Explanation

A function is a reusable block of code that runs only when called, defined using the `def` keyword. It can take arguments and return values, making it a fundamental building block of programming. In Python, functions can be defined with the `def` keyword, as seen in the example `def greet(name): return f"Hello, {name}!"`. This function takes a `name` argument and returns a greeting message.

In addition to regular functions, Python also supports **lambda functions**, which are small anonymous functions defined with the `lambda` keyword. Lambda functions can take any number of arguments but can only have one expression. They are often used for simple, one-time use cases, such as `add_lambda = lambda x, y: x + y`.

Functions in Python have their own scope, which determines the accessibility of variables. There are three types of scopes: **local scope**, **global scope**, and **enclosing scope (nonlocal)**. Local scope refers to variables declared inside a function, which are only accessible within that function. Global scope refers to variables declared outside functions, which can be accessed from anywhere. The `global` keyword can be used to modify global variables from within a function. Enclosing scope refers to the scope of outer nested functions, which can be accessed using the `nonlocal` keyword.

Python functions are also **first-class citizens**, meaning they can be passed as arguments to other functions, returned from functions, and assigned to variables. This feature enables advanced programming techniques, such as higher-order functions and function composition.

Functions in Python support various types of arguments, including **positional arguments**, **keyword arguments**, and **default parameter values**. Positional arguments are passed in the order they are defined, while keyword arguments are passed using the parameter name. Default parameter values can be specified using the `=` syntax, as seen in the example `def greet_user(name, message="Welcome"): return f"{message}, {name}!"`.

Another important concept in Python functions is **closures**, which refer to nested functions that remember and access variables defined in their outer enclosing scope, even after the outer function has finished executing. Closures are created when a nested function is returned from the outer function, allowing it to maintain a reference to the outer scope's variables. An example of a closure is `def outer(msg): def inner(): print(msg); return inner`, where the `inner` function accesses the `msg` variable from the outer scope.

## Practical Example

Let's consider a real-world scenario where we want to create a simple banking system. We can define a function `create_account` that takes in the account holder's name and initial balance. This function will return another function `account_manager` that allows us to perform operations on the account.

```python
def create_account(name, balance):
    def account_manager():
        print(f"Account Holder: {name}, Balance: {balance}")
    
    def deposit(amount):
        nonlocal balance
        balance += amount
        print(f"Deposited {amount}, New Balance: {balance}")
    
    def withdraw(amount):
        nonlocal balance
        if amount > balance:
            print("Insufficient funds")
        else:
            balance -= amount
            print(f"Withdrew {amount}, New Balance: {balance}")
    
    return account_manager, deposit, withdraw

account_manager, deposit, withdraw = create_account("Alice", 1000)

account_manager()  # Account Holder: Alice, Balance: 1000
deposit(500)        # Deposited 500, New Balance: 1500
withdraw(200)       # Withdrew 200, New Balance: 1300
account_manager()   # Account Holder: Alice, Balance: 1300
```

In this example, we define a function `create_account` that returns three functions: `account_manager`, `deposit`, and `withdraw`. The `account_manager` function prints the current account balance, while the `deposit` and `withdraw` functions modify the balance. The `nonlocal` keyword is used to access and modify the `balance` variable from the outer scope. This demonstrates how functions can be used to create closures and manage variable scopes in Python.

## Key Principles

* A function is a reusable block of code that runs only when called and is defined using the `def` keyword.
* Lambda functions are small anonymous functions defined with the `lambda` keyword that can take any number of arguments but can only have one expression.
* Variables have different scopes: local (inside a function), global (outside functions), and enclosing (outer nested functions).
* Functions are first-class citizens and can be passed as arguments to other functions, returned from functions, and assigned to variables.
* Functions support positional arguments, keyword arguments, and default parameter values.
* Closures are nested functions that remember and access variables defined in their outer enclosing scope, even after the outer function has finished executing.

## Summary

* A function is a reusable block of code defined using the `def` keyword that runs only when called.
* Functions can be defined with or without arguments and can return values.
* Lambda functions are small anonymous functions defined with the `lambda` keyword that can take any number of arguments but can only have one expression.
* Functions have their own scope, with variables declared inside a function being local to it, while variables declared outside functions are global.
* Functions are first-class citizens in Python, meaning they can be passed as arguments to other functions, returned from functions, and assigned to variables.
* Functions support various types of arguments, including positional, keyword, and default parameter values.
* Closures are nested functions that remember and access variables defined in their outer enclosing scope, even after the outer function has finished executing.
