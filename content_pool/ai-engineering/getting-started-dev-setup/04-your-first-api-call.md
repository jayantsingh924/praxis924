---
title: Your first API call
technology: AI Engineering
framework: Getting Started & Dev Setup
level: basic
topic: ''
order: 4
summary: A 'hello LLM' call that works across a provider.
---

# Your first API call

## Main Explanation

To make your first API call, it's essential to understand the basics of APIs and how they work. An API, or Application Programming Interface, is a set of defined rules that enables different applications, systems, or services to communicate with each other. It allows a client, such as a web application, to request resources or services from a server, and receive the response in a structured format.

In the context of the 'hello LLM' call, LLM stands for Large Language Model, which is a type of artificial intelligence model designed to process and generate human-like language. The goal of this call is to send a request to an LLM API, which will respond with a greeting message.

To make this call work across different providers, you need to understand the concept of API endpoints, request methods, and data formats. An API endpoint is a specific URL that defines the resource or service being requested. The request method, such as GET, POST, or PUT, determines the action being performed on the resource. The data format, such as JSON or XML, specifies how the data is structured and exchanged between the client and server.

A 'hello LLM' call typically involves sending a GET request to a predefined API endpoint, which returns a JSON response containing the greeting message. The request may include query parameters or headers that provide additional context or authentication information.

To ensure the call works across different providers, you need to consider factors such as API compatibility, authentication mechanisms, and error handling. API compatibility refers to the ability of the client to communicate with different API implementations, which may vary in terms of endpoint URLs, request methods, or data formats. Authentication mechanisms, such as API keys or tokens, are used to verify the identity of the client and authorize access to the API. Error handling involves catching and handling exceptions that may occur during the API call, such as network errors or invalid responses.

By understanding these concepts and considerations, you can design and implement a 'hello LLM' call that works seamlessly across different providers, enabling you to interact with various LLM APIs and explore their capabilities.

## Practical Example

To make a "hello LLM" API call that works across providers, we'll use a simple Python script that utilizes the `requests` library to send a GET request to a publicly available API endpoint. For this example, we'll use the OpenAI API, but the concept applies to other providers as well.

```python
import requests
import json

def hello_llm(api_url, api_key):
    """
    Makes a 'hello LLM' API call to the specified endpoint.
    
    Args:
    - api_url (str): The URL of the API endpoint.
    - api_key (str): Your API key for authentication.
    
    Returns:
    - response (json): The JSON response from the API.
    """
    headers = {
        'Authorization': f'Bearer {api_key}',
        'Content-Type': 'application/json'
    }
    params = {
        'prompt': 'hello LLM'
    }
    response = requests.get(api_url, headers=headers, params=params)
    
    if response.status_code == 200:
        return response.json()
    else:
        return None

# Example usage
api_url = 'https://api.openai.com/v1/completions'
api_key = 'YOUR_API_KEY_HERE'  # Replace with your actual API key
response = hello_llm(api_url, api_key)

if response:
    print(json.dumps(response, indent=4))
else:
    print("Failed to retrieve response.")
```

### Walkthrough
1. **Import necessary libraries**: We import `requests` for making HTTP requests and `json` for handling JSON data.
2. **Define the `hello_llm` function**: This function takes an `api_url` and an `api_key` as arguments. It constructs a GET request with the necessary headers and parameters.
3. **Set up authentication and parameters**: We use the `api_key` for authentication in the `Authorization` header and specify the prompt as 'hello LLM' in the `params` dictionary.
4. **Send the request and handle the response**: We use `requests.get()` to send the request and check if the response status code is 200 (OK). If successful, we return the JSON response; otherwise, we return `None`.
5. **Example usage**: Replace `YOUR_API_KEY_HERE` with your actual API key and run the script. If the response is successful, it will print the JSON response; otherwise, it will print an error message.

## Key Principles

* Keep API calls simple for initial testing
* Choose a widely supported API endpoint
* Use a consistent data format (e.g., JSON)
* Handle errors and exceptions properly
* Test API calls across different providers
* Validate API responses for expected output
* Follow API documentation and usage guidelines
* Implement authentication and authorization when required
* Monitor and log API call performance and issues

## Summary

In this lesson, you will learn how to make your first API call, a simple 'hello LLM' request that can be used across different providers. By the end of the lesson, you will have a working API call that demonstrates a basic understanding of API interactions, setting the foundation for more complex requests in future lessons.
