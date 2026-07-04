---
title: Calculating Discounts in Python
technology: Grounding Test
framework: Python Arithmetic
level: basic
topic: arithmetic operators, discounts
order: 3
summary: ''
---

# Calculating Discounts in Python

## Main Explanation

Arithmetic operators in Python are fundamental tools for performing calculations and can be effectively applied to solve real-world problems such as calculating discounts. Here’s how you can use them for this purpose:

### Example Problem: Calculating Discounts

Suppose you have a retail scenario where you want to apply a discount to a product's price. Let's say the original price of a product is $100, and you want to apply a 20% discount.

### Steps to Calculate the Discount

1. **Determine the Discount Amount**: 
   - Use multiplication (`*`) to calculate the discount amount by multiplying the original price by the discount rate.
   
2. **Calculate the Discounted Price**:
   - Use subtraction (`-`) to subtract the discount amount from the original price to get the discounted price.

### Python Code Example

Here’s a simple Python script that demonstrates these calculations:

```python
# Define the original price and discount rate
original_price = 100.0  # Original price of the product
discount_rate = 0.20    # Discount rate (20%)

# Calculate the discount amount
discount_amount = original_price * discount_rate

# Calculate the discounted price
discounted_price = original_price - discount_amount

# Print the results
print(f"Original Price: ${original_price:.2f}")
print(f"Discount Rate: {discount_rate * 100:.0f}%")
print(f"Discount Amount: ${discount_amount:.2f}")
print(f"Discounted Price: ${discounted_price:.2f}")
```

### Explanation

- **Multiplication (`*`)**: Used to calculate the `discount_amount` by multiplying `original_price` with `discount_rate`.
- **Subtraction (`-`)**: Used to find the `discounted_price` by subtracting `discount_amount` from `original_price`.

### Real-World Application

Such calculations are useful in various real-world applications, such as:

- **Retail and E-commerce**: Automatically calculate discounts during sales or promotions.

In Python, the basic arithmetic operators are used to perform mathematical operations. Here is a list of these operators and their functions:

1. **Addition (`+`)**:
   - Adds two operands.
   - Example: `result = a + b` adds `a` and `b`.

2. **Subtraction (`-`)**:
   - Subtracts the second operand from the first.
   - Example: `result = a - b` subtracts `b` from `a`.

3. **Multiplication (`*`)**:
   - Multiplies two operands.
   - Example: `result = a * b` multiplies `a` and `b`.

4. **Division (`/`)**:
   - Divides the first operand by the second and returns a float result.
   - Example: `result = a / b` divides `a` by `b`.

5. **Floor Division (`//`)**:
   - Divides the first operand by the second and returns the largest integer less than or equal to the result.
   - Example: `result = a // b` performs floor division on `a` by `b`.

6. **Modulus (`%`)**:
   - Returns the remainder of the division of the first operand by the second.
   - Example: `result = a % b` returns the remainder of `a` divided by `b`.

## Practical Example

Suppose you have a retail scenario where you want to apply a discount to a product's price. Let's say the original price of a product is $100, and you want to apply a 20% discount. Here's how you can calculate the discount using Python:

```python
# Define the original price and discount rate
original_price = 100.0  # Original price of the product
discount_rate = 0.20    # Discount rate (20%)

# Calculate the discount amount
discount_amount = original_price * discount_rate

# Calculate the discounted price
discounted_price = original_price - discount_amount

# Print the results
print(f"Original Price: ${original_price:.2f}")
print(f"Discount Rate: {discount_rate * 100:.0f}%")
print(f"Discount Amount: ${discount_amount:.2f}")
print(f"Discounted Price: ${discounted_price:.2f}")
```

To walk through this example:
1. **Determine the Discount Amount**: The code uses multiplication (`*`) to calculate the `discount_amount` by multiplying `original_price` with `discount_rate`.
2. **Calculate the Discounted Price**: It then uses subtraction (`-`) to find the `discounted_price` by subtracting `discount_amount` from `original_price`.
3. **Print the Results**: Finally, it prints out the original price, discount rate, discount amount, and the discounted price, providing a clear overview of the calculation process. This example demonstrates how basic arithmetic operators in Python can be applied to solve real-world problems like calculating discounts in a retail scenario.

## Key Principles

* Determine the discount amount by multiplying the original price by the discount rate using multiplication (`*`).
* Calculate the discounted price by subtracting the discount amount from the original price using subtraction (`-`).
* Use basic arithmetic operators in Python, including addition (`+`), subtraction (`-`), multiplication (`*`), division (`/`), floor division (`//`), and modulus (`%`), to perform mathematical operations.
* Apply arithmetic operators to real-world problems, such as calculating discounts in retail and e-commerce applications.
* Use variables to store values, such as original price and discount rate, and perform calculations on these values to obtain the discount amount and discounted price.
* Format output using string formatting to display results, such as original price, discount rate, discount amount, and discounted price.

## Summary

This lesson covers how to apply arithmetic operators in Python to calculate discounts. It explains how to use multiplication to determine the discount amount and subtraction to find the discounted price. The lesson provides a Python code example that demonstrates these calculations, using variables for the original price and discount rate. By the end of this lesson, learners will understand how to use arithmetic operators to solve real-world problems like calculating discounts in retail and e-commerce applications.
