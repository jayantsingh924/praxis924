---
title: Request Body and Pydantic Models
technology: Python
framework: FastAPI
level: basic
topic: FastAPI
order: 3
summary: Accept and validate JSON request bodies using Pydantic models with typed,
  constrained fields.
---

# Request Body and Pydantic Models

## Main Explanation

When a client needs to send structured data (typically with `POST`, `PUT`, or `PATCH`), it sends a **request body** — usually JSON. In FastAPI you describe the expected shape of that body with a **Pydantic model**: a class that inherits from `BaseModel` and declares typed fields. When you add a parameter annotated with that model to a path operation, FastAPI reads the JSON body, validates it against the model, and hands you a fully-typed Python object.

This gives you a lot for free. Required vs optional fields are inferred from whether a field has a default. Types are coerced and checked. You can attach constraints with `Field()` (e.g. `min_length`, `max_length`, `gt`, `default`). Nested models and lists of models are supported, so complex payloads validate recursively. If validation fails, the client gets a precise `422` response describing exactly which field was wrong and why.

Pydantic models also work in reverse for responses: returning a model (or letting FastAPI coerce a dict into one) serializes it to JSON. Modern FastAPI uses **Pydantic v2**, where you configure models via `model_config` and call methods like `model_dump()` to convert to dicts.

## Practical Example

```python
from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI()

class Item(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    price: float = Field(..., gt=0)
    description: str | None = None
    tags: list[str] = []

@app.post("/items")
def create_item(item: Item):
    # `item` is a validated Item instance, fully typed.
    total = item.price * 1.18  # add 18% tax
    return {"name": item.name, "price_with_tax": round(total, 2), "tags": item.tags}
```

A request body like `{"name": "Keyboard", "price": 100}` returns `{"name": "Keyboard", "price_with_tax": 118.0, "tags": []}`. Sending `{"name": "Keyboard", "price": -5}` fails with a `422` because `price` must be greater than 0. You can combine a body with path and query parameters in the same function — FastAPI figures out where each value comes from.

## Key Principles

* Describe JSON request bodies with **Pydantic `BaseModel`** subclasses.
* Field defaults decide **required vs optional**; `Field()` adds constraints and metadata.
* Invalid bodies produce a detailed `422` error pointing at the offending field.
* Nested models and `list[Model]` validate recursively.
* The same model can validate input and serialize output (Pydantic v2: `model_dump()`).

## Summary

Pydantic models are how FastAPI understands request bodies. By declaring a `BaseModel` with typed, constrained fields and using it as a parameter, you get automatic JSON parsing, validation, helpful errors, and a typed object to work with — eliminating most manual input-checking code.
