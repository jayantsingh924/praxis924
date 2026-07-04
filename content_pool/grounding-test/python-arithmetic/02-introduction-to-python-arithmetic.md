---
title: Introduction to Python Arithmetic
technology: Grounding Test
framework: Python Arithmetic
level: basic
topic: Basics
order: 2
summary: ''
---

# Introduction to Python Arithmetic

## Main Explanation

In Python, arithmetic operators are used to perform mathematical operations on numeric values. The basic arithmetic operators include:
* **Addition (`+`)**: Adds two numbers together. For example:
  ```python
  a = 5
  b = 3
  result = a + b  # result is 8
  ```
* **Subtraction (`-`)**: Subtracts the second number from the first. For example:
  ```python
  a = 5
  b = 3
  result = a - b  # result is 2
  ```
* **Multiplication (`*`)**: Multiplies two numbers. For example:
  ```python
  a = 5
  b = 3
  result = a * b  # result is 15
  ```
* **Division (`/`)**: Divides the first number by the second. The result is always a floating-point number. For example:
  ```python
  a = 5
  b = 2
  result = a / b  # result is 2.5
  ```
* **Floor Division (`//`)**: Divides the first number by the second and rounds down to the nearest whole number. For example:
  ```python
  a = 5
  b = 2
  result = a // b  # result is 2
  ```
* **Modulus (`%`)**: Returns the remainder of the division of the first number by the second. For example:
  ```python
  a = 5
  b = 2
  result = a % b  # result is 1
  ```
* **Exponentiation (`**`)**: Raises the first number to the power of the second number. For example:
  ```python
  a = 5
  b = 3
  result = a ** b  # result is 125
  ```
These operators can be used with integers and floating-point numbers. Additionally, Python allows arithmetic operations on complex numbers and supports arithmetic with more advanced data types through operator overloading, but the fundamental behavior of these operators remains consistent across different numeric types.

## Practical Example

Let's consider a real-world scenario where we need to calculate the total cost of items in a shopping cart. We have the prices of two items: $5 and $3. We want to calculate the total cost, the cost after applying a 20% discount, and the remaining amount after paying $8.

```python
# Define the prices of the items
price_item1 = 5
price_item2 = 3

# Calculate the total cost using addition
total_cost = price_item1 + price_item2
print("Total cost:", total_cost)

# Calculate the discount amount using multiplication
discount_percentage = 0.2
discount_amount = total_cost * discount_percentage
print("Discount amount:", discount_amount)

# Calculate the cost after discount using subtraction
cost_after_discount = total_cost - discount_amount
print("Cost after discount:", cost_after_discount)

# Calculate the remaining amount using subtraction
amount_paid = 8
remaining_amount = cost_after_discount - amount_paid
print("Remaining amount:", remaining_amount)

# Calculate the number of whole dollars in the remaining amount using floor division
whole_dollars = remaining_amount // 1
print("Whole dollars:", whole_dollars)

# Calculate the remaining cents using modulus
remaining_cents = int(remaining_amount % 1 * 100)
print("Remaining cents:", remaining_cents)
```

In this example, we use various arithmetic operators to perform calculations. The `+` operator is used to calculate the total cost, the `*` operator is used to calculate the discount amount, the `-` operator is used to calculate the cost after discount and the remaining amount, the `//` operator is used to calculate the whole dollars, and the `%` operator is used to calculate the remaining cents.

## Key Principles

* Addition (`+`) adds two numbers together.
* Subtraction (`-`) subtracts the second number from the first.
* Multiplication (`*`) multiplies two numbers.
* Division (`/`) divides the first number by the second and returns a floating-point number.
* Floor Division (`//`) divides the first number by the second and rounds down to the nearest whole number.
* Modulus (`%`) returns the remainder of the division of the first number by the second.
* Exponentiation (`**`) raises the first number to the power of the second number.
* Arithmetic operators work with integers, floating-point numbers, and complex numbers.
* Python supports arithmetic operations on advanced data types through operator overloading.

## Summary

This lesson covers the basics of Python arithmetic operators, including addition (`+`), subtraction (`-`), multiplication (`*`), division (`/`), floor division (`//`), modulus (`%`), and exponentiation (`**`). Each operator is explained with examples, demonstrating how to perform mathematical operations on numeric values in Python. The lesson highlights that these operators work with integers, floating-point numbers, and can be extended to more advanced data types.
