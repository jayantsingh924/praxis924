---
title: Dev environment setup
technology: AI Engineering
framework: Getting Started & Dev Setup
level: basic
topic: ''
order: 2
summary: Python, virtualenv, and installing provider SDKs.
---

# Dev environment setup

## Main Explanation

To set up a development environment, it's essential to understand the basics of Python, virtual environments, and installing provider SDKs. 
### Introduction to Python
Python is a high-level, interpreted programming language that is widely used for various purposes such as web development, scientific computing, and data analysis. It's known for its simplicity, readability, and large community of developers who contribute to its ecosystem. Python is the foundation of our development environment, and understanding its basics is crucial for any developer.

### Understanding Virtual Environments
A virtual environment is a self-contained Python environment that allows developers to isolate their dependencies and not pollute the global Python environment. It's a best practice to use virtual environments for each project to ensure that the dependencies are managed correctly and to avoid version conflicts. Virtualenv is a popular tool for creating virtual environments in Python. It creates a separate environment for each project, allowing developers to install specific versions of packages and dependencies without affecting the global environment.

### Creating a Virtual Environment
To create a virtual environment using virtualenv, you can use the following command: `virtualenv myenv`. This will create a new directory called `myenv` containing the virtual environment. To activate the virtual environment, you can use the command `source myenv/bin/activate` on Linux or macOS, or `myenv\Scripts\activate` on Windows. Once activated, you can install packages and dependencies using pip, which is the package installer for Python.

### Installing Provider SDKs
Provider SDKs are software development kits provided by cloud providers such as AWS, Azure, or Google Cloud. These SDKs allow developers to interact with cloud services and manage resources programmatically. To install provider SDKs, you can use pip, which is the package installer for Python. For example, to install the AWS SDK for Python, you can use the command `pip install boto3`. Similarly, to install the Azure SDK for Python, you can use the command `pip install azure-mgmt-compute`.

### Managing Dependencies
Managing dependencies is a critical aspect of setting up a development environment. Dependencies are libraries or packages that your project relies on to function correctly. To manage dependencies, you can use a `requirements.txt` file, which lists all the dependencies required by your project. You can generate this file using the command `pip freeze > requirements.txt`. This file can then be used to install dependencies on another machine or environment using the command `pip install -r requirements.txt`.

### Best Practices
To ensure a smooth development experience, it's essential to follow best practices when setting up a development environment. Some best practices include:
* Using virtual environments for each project
* Managing dependencies using a `requirements.txt` file
* Installing provider SDKs using pip
* Keeping the global Python environment clean and minimal
* Regularly updating dependencies and SDKs to ensure you have the latest security patches and features.

## Practical Example

To demonstrate the setup of a development environment, let's consider a real-world example where we want to create a Python application that interacts with Amazon Web Services (AWS). We'll use `virtualenv` to manage our Python environment and install the AWS SDK for Python (Boto3).

First, ensure you have Python and `virtualenv` installed on your system. You can install `virtualenv` using pip:
```bash
pip install virtualenv
```
Next, create a new virtual environment for your project:
```bash
virtualenv myenv
```
Activate the virtual environment:
```bash
# On Windows
myenv\Scripts\activate

# On Unix or MacOS
source myenv/bin/activate
```
Now, install the Boto3 library using pip:
```bash
pip install boto3
```
With the AWS SDK installed, you can write a Python script to interact with AWS services. For example, to list all S3 buckets, you can use the following code:
```python
import boto3

def list_s3_buckets():
    s3 = boto3.client('s3')
    response = s3.list_buckets()
    print("S3 Buckets:")
    for bucket in response['Buckets']:
        print(bucket['Name'])

if __name__ == "__main__":
    list_s3_buckets()
```
Save this code in a file named `s3_example.py` and run it using Python:
```bash
python s3_example.py
```
This will output a list of your S3 buckets. Make sure to replace the credentials and region with your own when working with AWS services.

To deactivate the virtual environment and return to your system's default Python environment, use:
```bash
deactivate
```

## Key Principles

* Set up a dedicated development environment to isolate project dependencies.
* Install Python as the primary programming language.
* Use `virtualenv` to create and manage isolated Python environments.
* Install provider SDKs to interact with specific services and platforms.
* Keep the development environment organized and up-to-date.
* Use version control systems to track changes and collaborate with others.
* Ensure compatibility with the target deployment environment.
* Follow best practices for security and access control in the development environment.

## Summary

In this lesson, you'll learn how to set up a development environment for Python development, including the installation and configuration of `virtualenv` to manage dependencies and isolate projects. Additionally, you'll discover how to install provider SDKs, laying the foundation for building and deploying applications with popular cloud providers. By the end of this lesson, you'll have a fully functional development environment ready for Python development and be prepared to tackle more advanced topics in AI engineering.
