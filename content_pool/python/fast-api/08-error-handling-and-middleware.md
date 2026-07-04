---
title: Error Handling and Middleware
technology: Python
framework: FastAPI
level: advanced
topic: FastAPI
order: 8
summary: Return clean error responses with HTTPException and custom handlers, and
  run cross-cutting logic with middleware.
---

# Error Handling and Middleware

## Main Explanation

A robust API fails *predictably*. FastAPI gives you two complementary tools for this. The first is **`HTTPException`**: raise it anywhere in your code to immediately return an HTTP error with a status code and a JSON `detail` message — e.g. `raise HTTPException(status_code=404, detail="Item not found")`. FastAPI catches it and produces a proper response, so you never have to manually build error payloads. For domain-specific errors you can register a **custom exception handler** with `@app.exception_handler(MyError)` that turns your own exception classes into tailored responses, keeping error formatting in one place.

The second tool is **middleware**: a function that wraps *every* request and response. Middleware runs before your path operation receives the request and after it produces the response, which makes it ideal for cross-cutting concerns that shouldn't live inside individual endpoints — logging, timing, adding headers, request IDs, or enforcing CORS. You add one with the `@app.middleware("http")` decorator (or `app.add_middleware(...)` for prebuilt ones like `CORSMiddleware`).

The mental model is a layered pipeline: a request flows *inward* through each middleware to your endpoint, and the response flows *outward* back through them. This lets you observe and modify traffic globally without touching business logic.

## Practical Example

```python
import time
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse

app = FastAPI()

# Custom exception + handler: domain errors become consistent JSON responses
class OutOfStock(Exception):
    def __init__(self, sku: str):
        self.sku = sku

@app.exception_handler(OutOfStock)
def out_of_stock_handler(request: Request, exc: OutOfStock):
    return JSONResponse(status_code=409, content={"error": f"{exc.sku} is out of stock"})

# Middleware: time every request and add the duration as a response header
@app.middleware("http")
async def add_timing_header(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)          # run the rest of the pipeline
    response.headers["X-Process-Time"] = f"{time.perf_counter() - start:.4f}"
    return response

@app.get("/buy/{sku}")
def buy(sku: str):
    if sku == "SOLD-OUT":
        raise OutOfStock(sku)                    # -> 409 via the custom handler
    if sku == "UNKNOWN":
        raise HTTPException(status_code=404, detail="No such SKU")
    return {"sku": sku, "status": "purchased"}
```

Every response now carries an `X-Process-Time` header. Buying `SOLD-OUT` returns a `409` from the custom handler, `UNKNOWN` returns a standard `404`, and a valid SKU succeeds — all with consistent, centralized error formatting.

## Key Principles

* Raise **`HTTPException(status_code, detail)`** to return clean HTTP errors from anywhere.
* Register **`@app.exception_handler(ExcType)`** to map custom exceptions to tailored responses.
* **Middleware** (`@app.middleware("http")`) wraps every request/response for cross-cutting logic.
* In middleware, call `await call_next(request)` and then modify the returned response.
* Use `add_middleware(CORSMiddleware, ...)` for prebuilt concerns like CORS.

## Summary

FastAPI separates *what went wrong* from *what happens on every request*. Use `HTTPException` and custom exception handlers to produce consistent, well-formed error responses, and use middleware to apply logging, timing, headers, and CORS across the whole app — keeping endpoints focused purely on their business logic.
