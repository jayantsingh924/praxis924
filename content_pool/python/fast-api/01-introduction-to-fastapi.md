---
title: Introduction to FastAPI
technology: Python
framework: FastAPI
level: basic
topic: FastAPI
order: 1
summary: What FastAPI is, why it is fast, and how to build and run your first API
  endpoint.
---

# Introduction to FastAPI

## Main Explanation

FastAPI is a modern, high-performance web framework for building APIs with Python 3.8+ based on standard Python type hints. It sits on top of two foundational libraries: **Starlette** (which handles the web/ASGI layer — routing, requests, responses, websockets) and **Pydantic** (which handles data validation and serialization). Because it is built on the ASGI standard, FastAPI supports asynchronous request handling out of the box, which lets a single worker handle many concurrent connections efficiently.

What makes FastAPI distinctive is that it uses your **type annotations** as the single source of truth. When you declare that a parameter is an `int` or that a request body matches a Pydantic model, FastAPI automatically validates incoming data, converts it to the right Python type, serializes responses, and generates interactive API documentation — all without extra code.

The "fast" in FastAPI refers to two things: **runtime performance** (comparable to NodeJS and Go thanks to Starlette + async) and **developer speed** (less boilerplate, fewer bugs, and editor autocompletion driven by types). It is one of the most popular choices for building REST and microservice backends in Python.

## Practical Example

Every FastAPI app starts with an `app` instance and one or more *path operation* functions decorated with an HTTP method. Save the following as `main.py`:

```python
from fastapi import FastAPI

app = FastAPI(title="My First API")

@app.get("/")
def read_root():
    return {"message": "Hello, FastAPI!"}

@app.get("/health")
def health_check():
    return {"status": "ok"}
```

Run it with an ASGI server such as Uvicorn:

```bash
uvicorn main:app --reload
```

Now visit `http://127.0.0.1:8000` to see the JSON response, and `http://127.0.0.1:8000/docs` to see the **automatically generated Swagger UI** — interactive documentation you never had to write. A second docs UI (ReDoc) is available at `/redoc`.

## Key Principles

* FastAPI is built on **Starlette** (web layer) and **Pydantic** (validation layer).
* It uses Python **type hints** to validate input, serialize output, and document the API.
* It is asynchronous by design (ASGI), giving high concurrency and throughput.
* Run FastAPI apps with an ASGI server like **Uvicorn** (`uvicorn main:app --reload`).
* Interactive docs are generated automatically at `/docs` (Swagger) and `/redoc`.

## Summary

FastAPI is a type-driven, async-capable Python framework for building fast APIs with minimal boilerplate. You define endpoints as decorated functions, return Python data structures, and the framework handles validation, serialization, and documentation. Running `uvicorn main:app --reload` is enough to get a live server with auto-generated interactive docs.
