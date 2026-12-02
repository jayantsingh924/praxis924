# Praxis924 — password strength policy.
# Copyright (c) 2026 Jayant Singh <jayantsingh924@gmail.com>. Licensed under the MIT License; see LICENSE.
#
# One policy, imported by every schema that accepts a password (sign-up, reset,
# admin create, admin edit). Defined here rather than repeated per schema so the
# rules cannot drift — a stricter sign-up rule than reset rule is worthless,
# since an attacker just uses the weaker door.
#
# The bar is deliberately modest. Long composition rules ("one uppercase, one
# symbol, no repeats") push people toward Password1! and a sticky note, and
# defeat password managers. Length plus a blocklist of the passwords that
# actually appear in credential-stuffing lists buys far more than punctuation
# mandates. This pairs with the login throttle (services/login_guard.py) — a
# rate limit is what makes a modest password policy safe.

import re

MIN_LENGTH = 10
MAX_LENGTH = 72  # bcrypt truncates beyond 72 bytes; longer input raises, so cap it.

# Not a dictionary — just the handful that dominate every breach corpus, plus the
# ones this project's own name invites. A real check would use a k-anonymity API
# (Have I Been Pwned) or a full list; that is worth doing and is noted in the plan.
_COMMON = {
    "password", "password1", "password123", "passw0rd", "123456", "1234567",
    "12345678", "123456789", "1234567890", "qwerty", "qwerty123", "abc123",
    "letmein", "welcome", "welcome1", "admin", "admin123", "iloveyou",
    "monkey", "dragon", "sunshine", "princess", "football", "baseball",
    "changeme", "secret", "test1234", "praxis", "praxis924", "praxis1234",
}


def validate_password_strength(password: str) -> str:
    """Raise ValueError with an actionable message, or return the password.

    Used as a Pydantic field validator, so the raised ValueError surfaces as a
    clean 422 rather than a 500.
    """
    if password is None:
        return password

    if len(password) < MIN_LENGTH:
        raise ValueError(f"Password must be at least {MIN_LENGTH} characters long.")
    if len(password.encode("utf-8")) > MAX_LENGTH:
        # Byte length, not character count: bcrypt's limit is bytes, so a short
        # string of multi-byte characters can still overflow it and 500.
        raise ValueError("Password is too long (maximum 72 bytes).")

    normalised = password.strip().lower()
    if normalised in _COMMON:
        raise ValueError("That password is too common. Please choose something less guessable.")
    # Strip trailing digits before re-checking so "password2024" is caught too.
    if re.sub(r"\d+$", "", normalised) in _COMMON:
        raise ValueError("That password is too common. Please choose something less guessable.")

    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        raise ValueError("Password must contain at least one letter and one number.")

    if len(set(password)) < 5:
        # Catches "aaaaaaaaaa1" and "1010101010", which pass a length check but
        # have almost no entropy.
        raise ValueError("Password is too repetitive. Please choose something less predictable.")

    return password
