---
title: Object-Oriented Programming
technology: Python
framework: Python Core
level: intermediate
topic: OOP
order: 15
summary: Model real-world things with classes, instances, attributes, methods, and
  inheritance.
---

# Object-Oriented Programming

## Main Explanation

**Object-oriented programming (OOP)** organizes code around **objects** — bundles of data (attributes) and behaviour (methods). A **class** is the blueprint; an **instance** is a concrete object built from it.

```python
class Dog:
    species = "Canis familiaris"      # class attribute (shared by all)

    def __init__(self, name, age):     # constructor
        self.name = name               # instance attributes
        self.age = age

    def bark(self):                    # instance method
        return f"{self.name} says woof!"

rex = Dog("Rex", 3)
rex.bark()        # 'Rex says woof!'
rex.species       # 'Canis familiaris'
```

- `__init__` runs when the object is created and sets up instance state.
- `self` is the instance the method is called on — always the first parameter.
- **Inheritance** lets a class reuse and extend another:

```python
class Puppy(Dog):
    def bark(self):
        return f"{self.name} says yip!"   # overrides Dog.bark
```

## Practical Example

```python
class Account:
    def __init__(self, owner, balance=0):
        self.owner = owner
        self._balance = balance          # leading _ signals "internal"

    def deposit(self, amount):
        if amount <= 0:
            raise ValueError("amount must be positive")
        self._balance += amount
        return self._balance

    def __repr__(self):                  # readable debug string
        return f"Account({self.owner!r}, {self._balance})"

a = Account("Ana", 100)
a.deposit(50)     # 150
print(a)          # Account('Ana', 150)
```

## Key Principles

- **Encapsulation**: keep related data and behaviour together; prefix internal attributes with `_` by convention.
- **Inheritance**: subclass to reuse behaviour; override methods to specialize. Call `super().__init__(...)` to run the parent's setup.
- **Polymorphism**: different classes can implement the same method name (e.g. `bark`) and be used interchangeably.
- Implement **dunder methods** like `__init__`, `__repr__`, `__eq__` to integrate with Python's built-ins.

## Summary

Classes bundle state (attributes) and behaviour (methods); instances are objects created from them, with `self` referring to the instance and `__init__` initializing it. Inheritance and method overriding enable reuse and polymorphism, while encapsulation keeps each object's data and logic together.
