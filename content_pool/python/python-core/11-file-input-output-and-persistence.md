---
title: File Input/Output and Persistence
technology: Python
framework: Python Core
level: intermediate
topic: Files
order: 11
summary: ''
---

# File Input/Output and Persistence

## Main Explanation

File input/output and persistence in Python involve reading, writing, and manipulating files using simple APIs. At its core, file handling consists of opening a file, performing operations on it, and then closing it to free up operating system resources. 

### File Modes
Python supports various file modes that determine how a file is opened. These modes include:
- **`"r"`**: Read mode, which is the default. If the file does not exist, it fails.
- **`"w"`**: Write mode, which overwrites the file contents if the file exists or creates a new file if it does not.
- **`"a"`**: Append mode, which writes new data at the end of the file.
- **`"b"`**: Binary mode, often used for files like images or PDFs (e.g., `"rb"`, `"wb"`).
- **`"+"`**: Update mode, which allows for both reading and writing.

### Opening and Closing Files
To work with files, you must open them using the `open()` function. It is crucial to close files after use to release system resources. A basic example of opening, writing to, and closing a file is:
```python
f = open("sample.txt", "w")
f.write("Hello, World!")
f.close()
```
However, this approach can lead to issues if exceptions occur before the `close()` method is called, potentially leaving the file open.

### Context Managers and the `with` Statement
The recommended way to handle files in Python is by using context managers with the `with` statement. This approach automatically closes the file once you are done with it, even if exceptions are raised:
```python
with open("test.txt", "w") as f:
    f.write("Hello World")
# File is automatically closed here, even if an exception occurs
```
This method ensures that resources are properly released after use, making it a standard practice for file handling.

### Exception Handling
When working with files, exception handling is crucial. Python's `try`, `else`, and `finally` blocks can be used to manage exceptions and ensure that files are properly closed. The `else` block runs only if no exceptions were raised in the `try` block, while the `finally` block always runs, making it ideal for cleanup tasks:
```python
try:
    f = open("data.txt", "r")
except FileNotFoundError:
    print("File not found.")
else:
    print("Read content successfully.")
    f.close()
finally:
    print("Execution completed.")
```
However, using the `with` statement is generally preferred over manual exception handling for file operations because it inherently includes the cleanup process.

## Practical Example

Let's consider a real-world scenario where we want to maintain a simple diary using Python. We'll create a program that allows users to write, read, and append diary entries to a file named `diary.txt`.

```python
def write_diary_entry():
    """Write a new diary entry to the file."""
    with open("diary.txt", "a") as f:
        entry = input("Enter your diary entry: ")
        f.write(entry + "\n")

def read_diary_entries():
    """Read and display all diary entries from the file."""
    try:
        with open("diary.txt", "r") as f:
            content = f.read()
            print(content)
    except FileNotFoundError:
        print("No diary entries yet.")

def main():
    while True:
        print("1. Write a diary entry")
        print("2. Read diary entries")
        print("3. Quit")
        choice = input("Choose an option: ")
        
        if choice == "1":
            write_diary_entry()
        elif choice == "2":
            read_diary_entries()
        elif choice == "3":
            break
        else:
            print("Invalid option. Please choose again.")

if __name__ == "__main__":
    main()
```

In this example, we use the `with` statement to ensure that the file is properly closed after we're done with it, regardless of whether an exception occurs or not. The `write_diary_entry` function appends new entries to the file using the `"a"` mode, while the `read_diary_entries` function reads the entire file using the `"r"` mode. The `main` function provides a simple menu-driven interface for users to interact with their diary.

## Key Principles

* Always open files using the `open()` function to access them.
* Use the correct file mode: `"r"` for read, `"w"` for write, `"a"` for append, `"b"` for binary, and `"+"` for update.
* Close files after use to free up operating system resources.
* Use the `with` statement as a context manager to automatically close files.
* The `with` statement ensures files are closed even if exceptions occur.
* Use `try`-`except`-`else`-`finally` blocks for exception handling and cleanup.
* The `finally` block is ideal for cleanup tasks, such as closing files.
* The `else` block runs only if no exceptions were raised in the `try` block.

## Summary

This lesson covers the basics of file input/output and persistence in Python, including common file modes, opening and closing files using the `open()` function, and the best practice of using context managers with the `with` statement to automatically close files. It also touches on exception handling using `try`, `else`, and `finally` blocks to ensure proper cleanup and error management when working with files. By the end of this lesson, learners will understand how to read, write, and manipulate files in Python, as well as how to handle potential exceptions and errors that may occur during file operations.
