"""Store adapter for My Demo App (Android), driven by Appium.

Implements the same port as FakeStore and WebStore, so the Unit 1 cart scenarios
run unchanged (features/mobile_cart.feature). The app is a different product from the
web shop (Swag Labs): no login before shopping, no sorting check, no web checkout or side menu;
those port methods raise ``NotSupportedOnPlatformError`` and no mobile scenario uses them.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping

from appium.webdriver.webdriver import WebDriver

from framework.adapters.mobile.screens import CartScreen, CatalogScreen, ProductScreen
from framework.adapters.mobile.screens.base import Screen
from framework.domain import (
    Cart,
    Catalogue,
    Credentials,
    LoginOutcome,
    Money,
    OrderSummary,
    Product,
    ProductCard,
    SortOrder,
)
from framework.errors import CartInconsistencyError, NotSupportedOnPlatformError

log = logging.getLogger("shop.mobile")


class MobileStore:
    def __init__(self, driver: WebDriver, catalogue: Catalogue, timeout: float = 15.0) -> None:
        self.driver = driver
        self.catalogue = catalogue
        self.timeout = timeout
        self._open_product: str | None = None

    # --- navigation helpers -----------------------------------------------------------
    def _to_catalog(self) -> CatalogScreen:
        catalog = CatalogScreen(self.driver, self.timeout)
        cart = CartScreen(self.driver, self.timeout)
        for _ in range(4):
            if catalog.is_current():
                return catalog
            if cart.is_empty():
                cart.go_shopping()
            else:
                Screen(self.driver, self.timeout).back()
        catalog.wait_until_loaded()
        return catalog

    def _on_product(self, name: str) -> ProductScreen:
        if self._open_product != name:
            self.open_product(name)
        return ProductScreen(self.driver, self.timeout)

    def _cart_screen(self) -> CartScreen:
        self._open_product = None
        screen = CartScreen(self.driver, self.timeout)
        screen.open_cart()
        screen.wait_until_loaded()
        return screen

    # --- catalogue -------------------------------------------------------------------
    def open_product(self, name: str) -> Product:
        log.info("open product %r", name)
        self.catalogue.by_name(name)  # fail fast with the list of real names on a typo
        self._to_catalog().open_product(name)
        self._open_product = name
        return ProductScreen(self.driver, self.timeout).read()

    def catalogue_price(self, name: str) -> Money:
        return self.catalogue.by_name(name).price

    def catalogue_data(self) -> Catalogue:
        return self.catalogue

    # --- cart ------------------------------------------------------------------------
    def add(self, name: str, quantity: int = 1) -> None:
        log.info("add %d x %r", quantity, name)
        self._on_product(name).add_to_cart(quantity)

    def prefill(self, items: Mapping[str, int]) -> None:
        """No API in a native app: set up through the UI (slower; Day 9, 4.4)."""
        for name, quantity in items.items():
            self.add(name, quantity)

    def set_quantity(self, name: str, quantity: int) -> None:
        self._cart_screen().set_quantity(name, quantity)

    def remove(self, name: str) -> None:
        self._cart_screen().remove(name)

    def cart(self) -> Cart:
        screen = self._cart_screen()
        cart = screen.read()
        self._check_consistent(
            cart, screen.cart_count(), None if cart.item_count == 0 else screen.items_label()
        )
        return cart

    @staticmethod
    def _check_consistent(cart: Cart, badge: int, items_label: int | None) -> None:
        """Three views of the same cart on one screen must agree (no API to compare with)."""
        problems = []
        lines_total = sum((line.line_total for line in cart.lines), Money.zero(cart.total.currency))
        if cart.lines and lines_total != cart.total:
            problems.append(f"total {cart.total} vs sum of lines {lines_total}")
        if badge != cart.item_count:
            problems.append(f"header badge {badge} vs lines {cart.item_count}")
        if items_label is not None and items_label != cart.item_count:
            problems.append(f"'{items_label} items' label vs lines {cart.item_count}")
        if problems:
            raise CartInconsistencyError("cart screen disagrees with itself: " + "; ".join(problems))

    # --- not in this app ---------------------------------------------------------------
    def _unsupported(self, what: str) -> NotSupportedOnPlatformError:
        return NotSupportedOnPlatformError(f"My Demo App has no {what}")

    def catalogue_listing(self) -> list[ProductCard]:
        raise self._unsupported("catalogue-listing check implemented yet")

    def sort_catalogue(self, order: SortOrder) -> list[ProductCard]:
        raise self._unsupported(f"sorting check implemented yet (asked for {order.value!r})")

    def go_to_checkout(self) -> str:
        raise self._unsupported("web checkout page (see tests/mobile for the app's checkout)")

    def checkout_summary(self) -> OrderSummary:
        raise self._unsupported("web order summary")

    def complete_order(self) -> str:
        raise self._unsupported("web checkout (see tests/mobile for the app's checkout)")

    def log_in(self, credentials: Credentials) -> LoginOutcome:
        raise self._unsupported(
            f"login before shopping (asked for {credentials!r}; see tests/mobile/test_login.py)"
        )

    def start_session(self, credentials: Credentials) -> None:
        raise self._unsupported(f"login before shopping (asked for {credentials!r})")

    def log_out(self) -> None:
        raise self._unsupported("web logout")

    def is_logged_in(self) -> bool:
        raise self._unsupported("web session")

    def visit_products_logged_out(self) -> str:
        raise self._unsupported("pages that need a login")

    def reset_app_state(self) -> None:
        raise self._unsupported("Reset App State menu entry")

    def menu_link_target(self, link: str) -> str:
        raise self._unsupported(f"web side menu (asked for {link!r})")

    def open_missing_page(self) -> int | None:
        raise self._unsupported("web addresses")
