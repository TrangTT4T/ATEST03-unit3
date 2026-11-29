"""In-memory Store adapter: fast, offline, deterministic.

It is fed by the same recorded catalogue the web checks use, so fake and live
runs use the same product names, prices and descriptions. What the catalogue
does not contain (login errors, titles, the tax rate, the About link) mirrors
what was observed on Swag Labs on 2026-11-29.

``for_web`` behaves like Swag Labs: one of each product at most, no quantity
field, a login. ``for_mobile`` behaves like My Demo App: quantities, no login.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from decimal import Decimal
from pathlib import Path
from types import MappingProxyType
from typing import ClassVar

from framework.accounts import Accounts
from framework.domain import (
    Cart,
    CartLine,
    Catalogue,
    Credentials,
    LoginOutcome,
    Money,
    OrderSummary,
    Product,
    ProductCard,
    SortOrder,
)
from framework.errors import AmbiguousTargetError, DataUnavailableError, NotSupportedOnPlatformError

DATA = Path(__file__).resolve().parents[2] / "tests" / "data"
DEFAULT_SNAPSHOT = DATA / "catalogue_snapshot.json"  # Swag Labs (USD)
MOBILE_SNAPSHOT = DATA / "mobile_catalogue.json"  # My Demo App (USD), extracted from its source


class FakeStore:
    TAX_PERCENT = Decimal(8)  # Swag Labs adds 8 % tax on the item total
    CHECKOUT_TITLE = "Checkout: Your Information"
    CONFIRMATION = "Thank you for your order!"
    MENU_LINKS: ClassVar[Mapping[str, str]] = MappingProxyType({"About": "https://saucelabs.com/"})
    LOGIN_ERRORS: ClassVar[Mapping[str, str]] = MappingProxyType(
        {
            "username": "Epic sadface: Username is required",
            "password": "Epic sadface: Password is required",
            "locked": "Epic sadface: Sorry, this user has been locked out.",
            "no match": "Epic sadface: Username and password do not match any user in this service",
            "logged out": "Epic sadface: You can only access '/inventory.html' when you are logged in.",
        }
    )

    def __init__(
        self, catalogue: Catalogue, accounts: Accounts | None = None, *, one_of_each: bool = False
    ) -> None:
        self._catalogue = catalogue
        self._accounts = accounts or Accounts.stand_ins()
        self._one_of_each = one_of_each  # Swag Labs: a product is in the cart or not
        self._lines: dict[tuple[str, str], int] = {}  # (product, variant) -> quantity
        self._logged_in = False

    @classmethod
    def from_snapshot(cls, path: Path = DEFAULT_SNAPSHOT, accounts: Accounts | None = None) -> FakeStore:
        """The web shop (one of each product, with a login) from ``path``."""
        return cls(_read(path), accounts, one_of_each=True)

    @classmethod
    def for_mobile(cls, path: Path = MOBILE_SNAPSHOT) -> FakeStore:
        """The mobile app: quantities per product, no login."""
        return cls(_read(path))

    # --- session ---------------------------------------------------------
    def log_in(self, credentials: Credentials) -> LoginOutcome:
        error = self._login_error(credentials)
        self._logged_in = not error
        return LoginOutcome(self._logged_in, error)

    def _login_error(self, credentials: Credentials) -> str:
        if not credentials.username:
            return self.LOGIN_ERRORS["username"]
        if not credentials.password:
            return self.LOGIN_ERRORS["password"]
        if credentials == self._accounts.registered.get("locked out"):
            return self.LOGIN_ERRORS["locked"]
        if credentials == self._accounts.registered.get("standard"):
            return ""
        return self.LOGIN_ERRORS["no match"]

    def start_session(self, credentials: Credentials) -> None:
        outcome = self.log_in(credentials)
        if not outcome.logged_in:
            raise DataUnavailableError(f"set-up login refused: {outcome.error}")

    def log_out(self) -> None:
        self._logged_in = False  # like Swag Labs, the cart is kept

    def is_logged_in(self) -> bool:
        return self._logged_in

    def visit_products_logged_out(self) -> str:
        self._logged_in = False
        return self.LOGIN_ERRORS["logged out"]

    # --- catalogue -------------------------------------------------------
    def open_product(self, name: str) -> Product:
        item = self._catalogue.by_name(name)
        return Product(item.name, item.price, item.available, item.description)

    def catalogue_price(self, name: str) -> Money:
        return self._catalogue.by_name(name).price

    def catalogue_data(self) -> Catalogue:
        return self._catalogue

    def catalogue_listing(self) -> list[ProductCard]:
        return [
            ProductCard(item.name, item.price, item.description)
            for item in (self._catalogue.by_name(n) for n in self._catalogue.names())
        ]

    def sort_catalogue(self, order: SortOrder) -> list[ProductCard]:
        cards = self.catalogue_listing()
        if order.by_price:
            return sorted(cards, key=lambda card: card.price, reverse=order.descending)
        return sorted(cards, key=lambda card: card.name, reverse=order.descending)

    # --- cart ------------------------------------------------------------
    def add(self, name: str, quantity: int = 1) -> None:
        variant = self._catalogue.by_name(name).first_available_variant()
        key = (name, variant.title)
        new_quantity = self._lines.get(key, 0) + quantity
        if self._one_of_each and new_quantity > 1:
            raise NotSupportedOnPlatformError(
                f"Swag Labs holds at most one of each product (asked for {new_quantity} x {name!r})"
            )
        self._lines[key] = new_quantity

    def prefill(self, items: Mapping[str, int]) -> None:
        for name, quantity in items.items():
            self.add(name, quantity)

    def set_quantity(self, name: str, quantity: int) -> None:
        if self._one_of_each:
            raise NotSupportedOnPlatformError(
                f"Swag Labs has no quantity field (asked {quantity} x {name!r})"
            )
        keys = [key for key in self._lines if key[0] == name]
        if len(keys) != 1:  # same rule as every adapter: one line, or the request is ambiguous
            raise AmbiguousTargetError(
                f"{name!r} has {len(keys)} lines in the cart; this action needs exactly one"
            )
        if quantity <= 0:  # quantity 0 removes the line
            del self._lines[keys[0]]
        else:
            self._lines[keys[0]] = quantity

    def remove(self, name: str) -> None:
        for key in [key for key in self._lines if key[0] == name]:
            del self._lines[key]

    def cart(self) -> Cart:
        lines = tuple(
            CartLine(name, variant, qty, self._catalogue.by_name(name).variant(variant).price * qty)
            for (name, variant), qty in self._lines.items()
        )
        return Cart(lines, sum((line.line_total for line in lines), Money.zero(self._catalogue.currency)))

    # --- checkout --------------------------------------------------------
    def go_to_checkout(self) -> str:
        return self.CHECKOUT_TITLE  # like Swag Labs, also with an empty cart

    def checkout_summary(self) -> OrderSummary:
        cart = self.cart()
        tax = cart.total.percent(self.TAX_PERCENT)
        return OrderSummary(cart.lines, cart.total, tax, cart.total + tax)

    def complete_order(self) -> str:
        self._lines.clear()
        return self.CONFIRMATION

    # --- side menu and addresses -----------------------------------------
    def reset_app_state(self) -> None:
        self._lines.clear()

    def menu_link_target(self, link: str) -> str:
        return self.MENU_LINKS[link]

    def open_missing_page(self) -> int | None:
        return 404


def _read(path: Path) -> Catalogue:
    return Catalogue.from_products_json(json.loads(path.read_text(encoding="utf-8")))
