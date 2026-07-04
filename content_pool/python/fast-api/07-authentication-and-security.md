---
title: Authentication and Security
technology: Python
framework: FastAPI
level: advanced
topic: FastAPI
order: 7
summary: Secure endpoints with OAuth2 password flow, JWT tokens, and a current-user
  dependency.
---

# Authentication and Security

## Main Explanation

Most real APIs need to know *who* is calling. FastAPI provides security utilities that integrate cleanly with its dependency system. The most common pattern for token-based auth is the **OAuth2 password flow with JWT (JSON Web Tokens)**. The client posts credentials to a `/token` endpoint; the server verifies them and returns a signed, time-limited JWT; the client then sends that token in the `Authorization: Bearer <token>` header on every subsequent request.

FastAPI's `OAuth2PasswordBearer` is a dependency that extracts the bearer token from the header (and powers the "Authorize" button in `/docs`). You then write a `get_current_user` dependency that decodes and verifies the JWT, looks up the user, and returns it — raising `HTTPException(401)` if the token is missing, expired, or invalid. Protecting any endpoint is then as simple as adding `current_user = Depends(get_current_user)`.

Two security essentials: **never store plaintext passwords** — hash them with a strong algorithm (e.g. bcrypt via `passlib`) and compare hashes; and **sign JWTs with a secret key** kept out of source control, with a sensible expiry. These practices, combined with HTTPS in production, form the baseline of a secure API.

## Practical Example

```python
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
import jwt  # pyjwt

app = FastAPI()
SECRET_KEY = "change-me"        # load from env in real code
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

def create_access_token(sub: str) -> str:
    payload = {"sub": sub, "exp": datetime.now(timezone.utc) + timedelta(minutes=30)}
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")

def get_current_user(token: str = Depends(oauth2_scheme)) -> str:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        return payload["sub"]
    except jwt.PyJWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired token")

@app.get("/me")
def read_me(user: str = Depends(get_current_user)):
    return {"user": user}        # only reachable with a valid bearer token
```

Any endpoint that adds `Depends(get_current_user)` is now protected: requests without a valid token receive `401 Unauthorized` automatically, and the resolved user is available inside the function.

## Key Principles

* Use the **OAuth2 password flow + JWT**: login returns a signed, expiring token.
* `OAuth2PasswordBearer` extracts the `Authorization: Bearer` token and enables docs auth.
* A `get_current_user` dependency decodes/validates the JWT and gates protected routes.
* **Hash passwords** (bcrypt/passlib); never store them in plaintext.
* Keep the JWT secret out of source control and always serve over HTTPS in production.

## Summary

FastAPI secures APIs through its dependency system: issue JWTs from a login endpoint, extract them with `OAuth2PasswordBearer`, and verify them in a `get_current_user` dependency that protects routes. Hashing passwords and guarding your signing secret are the non-negotiable foundations.
