---
title: Function calling / tool use
technology: AI Engineering
framework: Structured Outputs & Tool Use
level: intermediate
topic: ''
order: 4
summary: Tools as JSON-schema definitions.
---

# Function calling / tool use

## Main Explanation

Function calling and tool use are fundamental concepts in programming that enable developers to reuse code, promote modularity, and increase efficiency. In the context of the Structured Outputs & Tool Use module, tools are defined as JSON-schema definitions, which provide a standardized way of describing and validating the structure of data.

At its core, a function is a self-contained block of code that performs a specific task, taking in inputs, processing them, and returning outputs. Function calling refers to the act of invoking a function, passing in the required inputs, and receiving the resulting outputs. This concept allows developers to break down complex problems into smaller, manageable components, and reuse these components throughout their codebase.

JSON-schema definitions, on the other hand, provide a way to describe the structure and constraints of data. In the context of tool use, these definitions serve as a blueprint for tools, outlining the expected inputs, outputs, and behavior of a tool. By using JSON-schema definitions, developers can create tools that are highly configurable, flexible, and interoperable.

The use of JSON-schema definitions as tools enables a range of benefits, including:

* **Standardization**: JSON-schema definitions provide a standardized way of describing data structures, making it easier for developers to understand and work with different tools and systems.
* **Validation**: JSON-schema definitions can be used to validate data, ensuring that it conforms to the expected structure and constraints, and reducing the risk of errors and inconsistencies.
* **Reusability**: Tools defined as JSON-schema definitions can be reused across different applications and contexts, promoting modularity and reducing code duplication.
* **Flexibility**: JSON-schema definitions can be easily extended or modified, allowing developers to adapt tools to changing requirements and use cases.

To illustrate this concept, consider a simple example of a tool that takes in a JSON object as input and returns a transformed version of that object. The JSON-schema definition for this tool might specify the expected structure of the input object, including the required fields and data types. The tool itself would then be implemented as a function that takes in the input object, validates it against the JSON-schema definition, and returns the transformed output.

As developers progress from basic to advanced topics, they can explore more complex scenarios, such as:

* **Nested tools**: Tools that take in other tools as inputs or outputs, enabling the creation of complex workflows and pipelines.
* **Tool composition**: Combining multiple tools to create new, higher-level tools, promoting modularity and reuse.
* **Dynamic tool generation**: Generating tools dynamically based on user input or changing requirements, enabling highly flexible and adaptive systems.

By mastering the concept of function calling and tool use, developers can create highly modular, flexible, and efficient systems that leverage the power of JSON-schema definitions to describe and validate data structures.

## Practical Example

To illustrate the concept of function calling and tool use, let's consider a real-world example of a simple calculator tool. This tool will take in basic arithmetic operations like addition, subtraction, multiplication, and division as JSON-schema definitions.

Here's a Python code snippet that demonstrates how to define and use such a tool:
```python
import json

# Define the calculator tool as a JSON-schema definition
calculator_tool = {
    "type": "object",
    "properties": {
        "operation": {"type": "string", "enum": ["add", "subtract", "multiply", "divide"]},
        "num1": {"type": "number"},
        "num2": {"type": "number"}
    },
    "required": ["operation", "num1", "num2"]
}

# Define a function to perform the calculator operations
def calculator(operation, num1, num2):
    if operation == "add":
        return num1 + num2
    elif operation == "subtract":
        return num1 - num2
    elif operation == "multiply":
        return num1 * num2
    elif operation == "divide":
        if num2 != 0:
            return num1 / num2
        else:
            raise ZeroDivisionError("Cannot divide by zero")

# Example usage of the calculator tool
input_data = {
    "operation": "add",
    "num1": 10,
    "num2": 5
}

# Validate the input data against the calculator tool schema
def validate_input(data, schema):
    if not isinstance(data, dict):
        raise ValueError("Invalid input data")
    for key, value in schema["properties"].items():
        if key not in data:
            raise ValueError(f"Missing required property: {key}")
        if value["type"] == "string" and not isinstance(data[key], str):
            raise ValueError(f"Invalid type for property: {key}")
        elif value["type"] == "number" and not isinstance(data[key], (int, float)):
            raise ValueError(f"Invalid type for property: {key}")

# Validate and use the calculator tool
validate_input(input_data, calculator_tool)
result = calculator(input_data["operation"], input_data["num1"], input_data["num2"])
print(f"Result: {result}")
```
In this example, we define a calculator tool as a JSON-schema definition, which specifies the structure of the input data. We then define a `calculator` function that performs the actual arithmetic operations based on the input data. The `validate_input` function checks if the input data conforms to the calculator tool schema before calling the `calculator` function. This demonstrates how to use tools as JSON-schema definitions and perform function calling with validated input data.

## Key Principles

* Tools are defined using JSON-schema definitions for structured outputs.
* Each tool has a unique identifier and a set of input parameters.
* Input parameters are validated against the tool's JSON-schema definition.
* Tools can be composed together to create complex workflows.
* Function calling is used to invoke tools and pass input parameters.
* Output from one tool can be used as input to another tool.
* Tools can be reused across different workflows and applications.
* JSON-schema definitions are used to document and validate tool interfaces.
* Tools can be extended or modified by updating their JSON-schema definitions.

## Summary

This lesson covers the fundamentals of function calling and tool use, focusing on representing tools as JSON-schema definitions to create structured outputs. Learners will understand how to work with tools in a standardized format, enabling efficient and organized development practices. By the end of this lesson, developers will be able to apply JSON-schema definitions to define and use tools effectively in their projects.
