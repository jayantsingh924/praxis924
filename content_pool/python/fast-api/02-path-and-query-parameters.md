---
title: Path and Query Parameters
technology: Python
framework: FastAPI
level: basic
topic: FastAPI
order: 2
summary: Capture values from the URL path and query string, with automatic type conversion
  and validation.
---

# Path and Query Parameters

## Main Explanation

FastAPI lets you read dynamic values directly from the request URL using ordinary function parameters. There are two kinds. **Path parameters** are part of the URL path itself — declared with curly braces in the route, e.g. `/items/{item_id}`. **Query parameters** are the optional `key=value` pairs after the `?`, e.g. `/items?skip=0&limit=10`.

The rule FastAPI follows is simple: if a function parameter name **matches a name in the path**, it is a path parameter; otherwise it is a query parameter. The type annotation on each parameter drives automatic conversion and validation. If you annotate `item_id: int` and a client sends `/items/abc`, FastAPI returns a clear `422 Unprocessable Entity` error instead of letting a bad value reach your code.

Query parameters become **optional** when you give them a default value (`limit: int = 10`) and **required** when you do not. You can also use `Query()` and `Path()` to attach extra validation and metadata such as minimum/maximum values, string length, regex patterns, and descriptions that show up in the docs.

## Practical Example

```python
from fastapi import FastAPI, Query, Path

app = FastAPI()

# /items/42  -> item_id is a path parameter (required, must be int)
# ?q=phone&limit=5  -> q and limit are query parameters
@app.get("/items/{item_id}")
def read_item(
    item_id: int = Path(..., gt=0, description="Positive item id"),
    q: str | None = Query(None, max_length=50),
    limit: int = Query(10, ge=1, le=100),
):
    result = {"item_id": item_id, "limit": limit}
    if q:
        result["q"] = q
    return result
```

Calling `GET /items/42?q=phone&limit=5` returns `{"item_id": 42, "q": "phone", "limit": 5}`. Calling `GET /items/0` fails validation because of `gt=0`, and `GET /items/abc` fails because `item_id` must be an `int`. The constraints (`gt`, `ge`, `le`, `max_length`) are also reflected in the `/docs` page.

## Key Principles

* A parameter whose name appears in the route path is a **path parameter**; otherwise it is a **query parameter**.
* Type annotations cause automatic conversion and a `422` error on invalid input.
* A default value makes a query parameter **optional**; no default makes it **required**.
* Use `Path(...)` and `Query(...)` to add constraints like `gt`, `ge`, `le`, `max_length`, and regex.
* Validation metadata automatically enriches the interactive documentation.

## Summary

Path parameters capture required segments of the URL, while query parameters capture optional filters after the `?`. FastAPI decides which is which by matching names against the route, and uses your type hints plus `Path()`/`Query()` constraints to validate and document everything automatically.
