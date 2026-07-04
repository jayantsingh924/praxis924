---
title: Validate, reask & repair loops
technology: AI Engineering
framework: Structured Outputs & Tool Use
level: intermediate
topic: ''
order: 5
summary: Pydantic, partial-parse recovery, streaming JSON.
---

# Validate, reask & repair loops

## Main Explanation

Validation, reasking, and repair loops are essential concepts in data processing and parsing, particularly when working with structured outputs and tool use. At its core, validation refers to the process of checking if the input data conforms to a set of predefined rules or constraints. This is crucial in ensuring that the data is accurate, consistent, and reliable. 

In the context of Pydantic, a Python library for building robust, scalable, and maintainable data models, validation plays a vital role. Pydantic provides a simple and intuitive way to define data models using Python type hints, and it automatically generates validation logic based on these definitions. This means that when you create a Pydantic model, it will automatically validate the input data against the defined constraints, such as data types, ranges, and relationships.

However, in real-world scenarios, input data is not always perfect, and errors can occur. This is where partial-parse recovery comes into play. Partial-parse recovery refers to the ability to recover from parsing errors and continue processing the remaining data. This is particularly useful when dealing with large datasets or streaming data, where a single error can cause the entire processing pipeline to fail.

Streaming JSON is another important concept in this context. JSON (JavaScript Object Notation) is a lightweight data interchange format that is widely used for exchanging data between systems. Streaming JSON refers to the process of parsing and processing JSON data in a continuous stream, rather than loading the entire dataset into memory. This approach is useful for handling large datasets or real-time data feeds, where the data is constantly being generated or updated.

The concept of reasking is also relevant in this context. Reasking refers to the process of requesting additional information or clarification when the input data is incomplete, ambiguous, or invalid. This can be particularly useful in interactive systems, where the user is prompted to provide additional information or correct errors.

Finally, repair loops refer to the process of repeatedly attempting to validate and parse the input data until it is successful. This can involve reasking for additional information, correcting errors, or applying transformations to the data to make it conform to the expected format. Repair loops can be useful in scenarios where the input data is noisy or unreliable, and multiple attempts are needed to achieve successful parsing and validation.

In advanced scenarios, validation, reasking, and repair loops can be combined with other techniques, such as data normalization, feature engineering, and machine learning, to build robust and resilient data processing pipelines. By leveraging these concepts and techniques, developers can build systems that are capable of handling complex, noisy, and dynamic data, and provide accurate and reliable outputs. 

The key to implementing effective validation, reasking, and repair loops is to understand the specific requirements and constraints of the problem domain, and to design a solution that is tailored to these needs. This may involve defining custom validation rules, implementing partial-parse recovery mechanisms, and developing strategies for reasking and repair. By taking a structured and systematic approach to data processing and parsing, developers can build systems that are robust, scalable, and maintainable, and that provide high-quality outputs even in the presence of errors or uncertainty.

## Practical Example

To demonstrate the concept of validate, reask, and repair loops using Pydantic for structured outputs and tool use, let's consider a real-world example of parsing JSON data from a stream. 

Suppose we have a JSON stream containing user data, and we want to parse it while handling potential errors and inconsistencies. We'll define a Pydantic model for the user data and use it to parse the JSON stream.

```python
from pydantic import BaseModel, ValidationError
import json

# Define the Pydantic model for user data
class User(BaseModel):
    id: int
    name: str
    email: str

# Sample JSON stream
json_stream = '''
[
    {"id": 1, "name": "John Doe", "email": "john@example.com"},
    {"id": 2, "name": "Jane Doe", "email": "jane@example.com"},
    {"id": 3, "name": "Bob Smith", "email": "invalid-email"},  # Invalid email
    {"id": 4, "name": "Alice Johnson", "email": "alice@example.com"}
]
'''

# Parse the JSON stream
users = json.loads(json_stream)

# Validate and parse each user data using Pydantic
for user_data in users:
    try:
        user = User(**user_data)
        print(f"Valid user: {user}")
    except ValidationError as e:
        print(f"Invalid user data: {user_data}")
        print(f"Error: {e}")
        
        # Attempt to repair the invalid data (e.g., by using a default email)
        user_data['email'] = 'default@example.com'
        try:
            user = User(**user_data)
            print(f"Repaired user: {user}")
        except ValidationError as e:
            print(f"Failed to repair user data: {user_data}")
            print(f"Error: {e}")
```

In this example, we define a Pydantic model `User` with fields for `id`, `name`, and `email`. We then parse a sample JSON stream containing user data. For each user data, we attempt to validate and parse it using the `User` model. If the data is invalid (e.g., due to an invalid email), we catch the `ValidationError` exception, print an error message, and attempt to repair the data by setting a default email. We then retry parsing the repaired data. This demonstrates a basic validate, reask, and repair loop using Pydantic for structured outputs and tool use.

## Key Principles

* Validate user input to ensure it conforms to expected formats and structures
* Implement reask loops to handle invalid or incomplete input and prompt users for correction
* Use repair loops to recover from parsing errors and exceptions in JSON data streams
* Leverage Pydantic for building robust and scalable data validation and parsing pipelines
* Apply partial-parse recovery techniques to handle incomplete or corrupted JSON data
* Utilize streaming JSON to efficiently process and validate large datasets
* Ensure error handling and recovery mechanisms are in place to prevent data loss and corruption
* Follow best practices for logging and monitoring to detect and diagnose validation and parsing issues

## Summary

This lesson covers the concepts of validating, reasking, and repairing loops in the context of structured outputs and tool use, with a focus on Pydantic, partial-parse recovery, and streaming JSON, providing a foundation for handling errors and exceptions in data processing pipelines.
