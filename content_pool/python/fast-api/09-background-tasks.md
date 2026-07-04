---
title: Background Tasks
technology: Python
framework: FastAPI
level: intermediate
topic: FastAPI
order: 9
summary: Run work after returning a response using BackgroundTasks, and know when
  to reach for a real task queue.
---

# Background Tasks

## Main Explanation

Sometimes an endpoint needs to do work that the client does not have to wait for — sending a confirmation email, writing an audit log, invalidating a cache, or kicking off a notification. Making the client wait for that work slows the response down for no benefit. FastAPI's **`BackgroundTasks`** lets you return the response *immediately* and run that extra work *afterwards*, in the same process.

You use it by declaring a parameter of type `BackgroundTasks` in your path operation. FastAPI injects an instance, and you schedule work with `background_tasks.add_task(func, *args, **kwargs)`. The function is **not** called right away — FastAPI runs it after the response has been sent. You can queue multiple tasks; they run in order. Both regular `def` and `async def` functions are supported.

The important caveat: background tasks run **inside your web server process**, so they are best for short, lightweight work. They are not durable — if the server restarts, queued tasks are lost — and heavy CPU work will still compete with request handling. For long-running, retryable, or distributed jobs (video processing, large emails in bulk, scheduled work), reach for a dedicated task queue like Celery, RQ, or Dramatiq instead. `BackgroundTasks` is the right tool for quick, fire-and-forget follow-ups.

## Practical Example

```python
from fastapi import FastAPI, BackgroundTasks

app = FastAPI()

def write_log(message: str):
    # Imagine this appends to a file or ships to a logging service.
    with open("audit.log", "a", encoding="utf-8") as f:
        f.write(message + "\n")

def send_welcome_email(email: str):
    print(f"Pretending to send a welcome email to {email}")

@app.post("/signup")
def signup(email: str, background_tasks: BackgroundTasks):
    # Respond immediately; the slow follow-ups run after the response is sent.
    background_tasks.add_task(write_log, f"signup: {email}")
    background_tasks.add_task(send_welcome_email, email)
    return {"status": "ok", "email": email}
```

The client gets `{"status": "ok", ...}` right away, and only *then* does FastAPI write the audit line and "send" the email. The two tasks run in the order they were added. Because they happen after the response, the user never waits on them — but remember they live and die with this server process.

## Key Principles

* Declare a `BackgroundTasks` parameter and schedule work with `add_task(func, *args)`.
* Tasks run **after** the response is sent, in the order they were added.
* Both `def` and `async def` task functions are supported.
* Tasks run **in-process** and are **not durable** — lost on restart; keep them short.
* For heavy, retryable, or distributed jobs use a real queue (Celery, RQ, Dramatiq).

## Summary

`BackgroundTasks` lets an endpoint return its response immediately while deferring quick follow-up work — logging, emails, cache busting — to run right after. It is perfect for lightweight, fire-and-forget tasks in the same process, but for durable or long-running work you should graduate to a dedicated task queue.
