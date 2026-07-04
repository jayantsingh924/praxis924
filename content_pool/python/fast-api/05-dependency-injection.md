---
title: Dependency Injection
technology: Python
framework: FastAPI
level: intermediate
topic: FastAPI
order: 5
summary: Share reusable logic — DB sessions, auth, config — with FastAPI's Depends()
  system.
---

# Dependency Injection

## Main Explanation

Dependency Injection (DI) is one of FastAPI's most powerful features. A **dependency** is just a callable (a function or class) that produces a value your endpoint needs — a database session, the current user, pagination parameters, a settings object. You declare a dependency in a path operation with `Depends(...)`, and FastAPI **calls it for you**, caches its result within the request, and injects the value as an argument.

This solves the problem of sharing logic without duplicating it. Instead of opening a database connection in every endpoint, you write one `get_db` dependency and `Depends(get_db)` everywhere. Dependencies can themselves depend on other dependencies, forming a tree that FastAPI resolves automatically. They can be **sub-dependencies** used purely for side effects (like enforcing authentication) without returning a value to the endpoint.

A very common pattern uses a generator dependency with `yield`: code before `yield` runs as setup, the yielded value is injected, and code after `yield` runs as teardown (even if the endpoint raised) — perfect for opening and reliably closing resources like DB sessions.

## Practical Example

```python
from fastapi import FastAPI, Depends, HTTPException

app = FastAPI()

# A "yield" dependency: setup -> inject -> guaranteed teardown
def get_db():
    db = {"connection": "open"}      # imagine a real session here
    try:
        yield db
    finally:
        db["connection"] = "closed"  # always runs

# A reusable, validated pagination dependency
def pagination(skip: int = 0, limit: int = 10):
    return {"skip": skip, "limit": min(limit, 100)}

@app.get("/items")
def list_items(db=Depends(get_db), page: dict = Depends(pagination)):
    return {"db": db["connection"], "page": page}
```

Here `list_items` never manages the database lifecycle or parses pagination itself — both are injected. The same `pagination` and `get_db` dependencies can be reused across dozens of endpoints, keeping each one focused on its real job.

## Key Principles

* A dependency is any callable; declare it in endpoints with `Depends(...)`.
* FastAPI resolves and injects dependencies automatically, caching within a request.
* Dependencies can depend on other dependencies (a resolved tree).
* `yield` dependencies provide setup/teardown — ideal for DB sessions and resources.
* Use dependencies for cross-cutting concerns: DB access, auth, config, pagination.

## Summary

Dependency injection lets you factor shared logic into small reusable callables and pull them into any endpoint with `Depends()`. FastAPI handles resolution, caching, and (with `yield`) reliable teardown — keeping endpoints clean and your cross-cutting concerns in one place.
