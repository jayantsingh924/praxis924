---
title: Async and Concurrency
technology: Python
framework: FastAPI
level: intermediate
topic: FastAPI
order: 6
summary: When to use async def vs def, how FastAPI runs them, and how to avoid blocking
  the event loop.
---

# Async and Concurrency

## Main Explanation

FastAPI is an ASGI framework, so it runs on an **event loop** that can interleave many requests on a single thread while they wait on I/O (database calls, HTTP requests, file reads). You opt into this concurrency by declaring a path operation as `async def` and using `await` on asynchronous libraries. While one request is `await`ing a slow network call, the loop is free to make progress on others — this is what gives async frameworks their high throughput under I/O-bound load.

A key rule: **never call blocking code inside an `async def` function**. A blocking call (a synchronous DB driver, `time.sleep`, heavy CPU work) freezes the entire event loop and stalls every concurrent request. If you must use blocking libraries, either keep the endpoint a plain `def` (see below) or offload the work with `run_in_threadpool` / `asyncio.to_thread`.

FastAPI is smart about plain `def` endpoints: it runs them in an **external threadpool** so a blocking call there does not block the event loop. So the practical guidance is: use `async def` with `await` for async libraries; use ordinary `def` when your dependencies are synchronous. Both are valid — the wrong move is mixing blocking calls *inside* `async def`.

## Practical Example

```python
import asyncio
from fastapi import FastAPI

app = FastAPI()

# Async endpoint: awaits non-blocking I/O, lets other requests proceed
@app.get("/async-data")
async def get_async_data():
    await asyncio.sleep(1)          # simulates awaiting a fast async I/O call
    return {"mode": "async", "ok": True}

# Sync endpoint: FastAPI runs it in a threadpool, so blocking is safe here
@app.get("/sync-data")
def get_sync_data():
    import time
    time.sleep(1)                   # blocking, but isolated in a worker thread
    return {"mode": "sync", "ok": True}
```

Both endpoints handle many concurrent clients without one slow request starving the others. The danger would be putting `time.sleep(1)` inside the `async def` version — that would block the loop and serialize all traffic.

## Key Principles

* FastAPI runs on an event loop; `async def` + `await` enables high I/O concurrency.
* **Never** run blocking calls inside `async def` — it freezes the whole event loop.
* Plain `def` endpoints are run in a threadpool, so blocking there is safe.
* Offload unavoidable blocking work with `run_in_threadpool` / `asyncio.to_thread`.
* Choose `async def` for async libraries, `def` for synchronous ones.

## Summary

Async lets FastAPI serve many I/O-bound requests concurrently. Use `async def` with awaitable libraries, keep blocking code in plain `def` endpoints (which run in a threadpool), and never block inside `async def`. Getting this distinction right is the key to FastAPI's performance.
