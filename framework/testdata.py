"""Test data builders: unique, valid data on demand, never shared between tests."""

from __future__ import annotations

import secrets

from framework.domain import Credentials, Customer


def new_customer(**overrides: str) -> Customer:
    """A made-up customer for the checkout form; unique per call, clearly marked as test data."""
    values = {
        "first_name": "Test",
        "last_name": f"Customer-{secrets.token_hex(3)}",
        "postal_code": f"{secrets.randbelow(90000) + 10000}",
    }
    values.update(overrides)
    return Customer(**values)


def unknown_login() -> Credentials:
    """A username no shop has, with a random password: a login that must be refused."""
    return Credentials(f"nobody-{secrets.token_hex(4)}", random_password())


def random_password() -> str:
    return f"Pw-{secrets.token_urlsafe(12)}"
