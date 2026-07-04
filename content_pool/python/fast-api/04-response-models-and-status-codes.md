---
title: Response Models and Status Codes
technology: Python
framework: FastAPI
level: intermediate
topic: FastAPI
order: 4
summary: Shape and filter API output with response_model and return correct HTTP status
  codes.
---

# Response Models and Status Codes

## Main Explanation

Controlling what your API *returns* is just as important as validating what it receives. FastAPI lets you declare a **`response_model`** on each path operation. It serializes the returned value through that Pydantic model, which means the response is validated, documented, and — crucially — **filtered**: any fields not declared in the response model are stripped out. This is the standard way to avoid leaking sensitive fields (like password hashes) while reusing the same underlying object.

The right **HTTP status code** communicates the result of a request. `200 OK` is the default for successful `GET`s, but a successful resource creation should return `201 Created`, a successful delete with no body should return `204 No Content`, and client/server errors use the `4xx`/`5xx` ranges. You set the success code with `status_code=` on the decorator, ideally using the named constants in `fastapi.status` for readability.

You can also separate "input" and "output" shapes: accept a `UserCreate` model (with a password) and respond with a `UserOut` model (without it). This pattern keeps your API contract clean and intentional.

## Practical Example

```python
from fastapi import FastAPI, status
from pydantic import BaseModel

app = FastAPI()

class UserIn(BaseModel):
    username: str
    password: str          # accepted from the client

class UserOut(BaseModel):
    username: str          # returned to the client (no password)

@app.post("/users", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(user: UserIn):
    # Imagine we save the user here...
    return user  # password is automatically filtered out by UserOut
```

Even though we return the full `user` object (which contains `password`), the `response_model=UserOut` ensures the client only ever sees `{"username": "..."}`, and the response is sent with `201 Created`. For deletes you would use `status_code=status.HTTP_204_NO_CONTENT` and return nothing.

## Key Principles

* `response_model` validates, documents, and **filters** the response to only declared fields.
* Use separate input/output models to avoid leaking sensitive data.
* Default success code is `200`; use `201` for creation and `204` for empty responses.
* Set codes with `status_code=` and the `fastapi.status` constants.
* Response filtering happens regardless of what extra fields the returned object has.

## Summary

`response_model` gives you precise, safe control over output — shaping and filtering responses through a Pydantic model — while `status_code` ensures each endpoint returns a semantically correct HTTP status. Together they make your API's contract explicit and prevent accidental data leaks.
