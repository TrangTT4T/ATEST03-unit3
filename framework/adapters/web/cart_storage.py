"""Swag Labs' data layer: the cart lives in the browser's localStorage, not on a server.

``cart-contents`` holds the ids of the products in the cart, e.g. ``[4,2]``. Reading it
gives a second view of the cart to check the page against; writing it is the fast set-up
(the shop has no API). It needs a page of the shop to be open (same origin).
"""

from __future__ import annotations

import json
from collections.abc import Iterable

from playwright.sync_api import Page

from framework.domain import Cart, CartLine, Catalogue, Money

CART_KEY = "cart-contents"


class CartStorage:
    def __init__(self, page: Page, catalogue: Catalogue) -> None:
        self._page = page
        self._catalogue = catalogue

    def product_ids(self) -> list[int]:
        raw = self._page.evaluate("key => window.localStorage.getItem(key)", CART_KEY)
        return [int(product_id) for product_id in json.loads(raw)] if raw else []

    def cart(self) -> Cart:
        """The cart as the shop stores it, priced from the catalogue."""
        lines = []
        for product_id in self.product_ids():
            item = self._catalogue.by_variant_id(product_id)
            variant = next(v for v in item.variants if v.id == product_id)
            lines.append(CartLine(item.name, variant.title, 1, variant.price))
        total = sum((line.line_total for line in lines), Money.zero(self._catalogue.currency))
        return Cart(tuple(lines), total)

    def fill(self, names: Iterable[str]) -> None:
        """Put these products in the cart (one of each); the page must be reloaded to show them."""
        ids = [self._catalogue.by_name(name).first_available_variant().id for name in names]
        self._page.evaluate(
            "([key, value]) => window.localStorage.setItem(key, value)", [CART_KEY, json.dumps(ids)]
        )
