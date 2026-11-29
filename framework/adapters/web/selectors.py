"""Selector conventions for the web page objects (Unit 2; locator style aligned with the team's).

Every page object and component declares its selectors as STRING CONSTANTS in a
``# --- Locators ---`` section at the bottom of the class, and its methods only use
those names. Dynamic selectors are templates filled with ``.format(...)``.

Swag Labs gives its elements ``data-test`` attributes made for test automation, so
most selectors are CSS on them. Playwright selector strings used here:

| Form | Example | Matches |
|---|---|---|
| CSS | ``[data-test='title']`` | standard CSS |
| CSS + ``:text-is()`` | ``[data-test='title']:text-is("Products")`` | the text, exactly |
| ``role=`` | ``role=button[name='Add to cart']`` | role + accessible name |
| chain ``>>`` | ``[data-test='cart-list'] >> button`` | the right part inside the left |
"""

from __future__ import annotations

import json


def quoted(text: str) -> str:
    """Quote a value (from data, e.g. a product name) for a selector argument, escaping quotes."""
    return json.dumps(text)
