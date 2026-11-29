"""The Store port: the only API that step definitions may use.

Every adapter implements it: ``FakeStore`` (in memory), ``WebStore``
(Swag Labs in a browser, Playwright) and ``MobileStore`` (My Demo App,
Appium). Steps never see selectors, URLs, waits, or storage keys.
A platform without a feature raises ``NotSupportedOnPlatformError``.
"""

from collections.abc import Mapping
from typing import Protocol, runtime_checkable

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


@runtime_checkable
class Store(Protocol):
    # --- session -----------------------------------------------------------
    def log_in(self, credentials: Credentials) -> LoginOutcome: ...  # through the login form
    # Set-up: be logged in on the products page by the fastest reliable layer (a saved session).
    def start_session(self, credentials: Credentials) -> None: ...
    def log_out(self) -> None: ...
    def is_logged_in(self) -> bool: ...
    def visit_products_logged_out(self) -> str: ...  # the error the login page shows

    # --- catalogue ---------------------------------------------------------
    def open_product(self, name: str) -> Product: ...
    def catalogue_price(self, name: str) -> Money: ...
    def catalogue_data(self) -> Catalogue: ...
    def catalogue_listing(self) -> list[ProductCard]: ...
    def sort_catalogue(self, order: SortOrder) -> list[ProductCard]: ...

    # --- cart --------------------------------------------------------------
    def add(self, name: str, quantity: int = 1) -> None: ...
    def prefill(self, items: Mapping[str, int]) -> None: ...
    # The product must have exactly one cart line, else AmbiguousTargetError (every adapter alike).
    def set_quantity(self, name: str, quantity: int) -> None: ...
    def remove(self, name: str) -> None: ...  # every line of the product
    def cart(self) -> Cart: ...

    # --- checkout ----------------------------------------------------------
    def go_to_checkout(self) -> str: ...  # the title of the first checkout page
    def checkout_summary(self) -> OrderSummary: ...  # fills in a made-up customer, reads the overview
    def complete_order(self) -> str: ...  # the confirmation heading

    # --- side menu and addresses -------------------------------------------
    def reset_app_state(self) -> None: ...
    def menu_link_target(self, link: str) -> str: ...  # where a side-menu link leads (not followed)
    def open_missing_page(self) -> int | None: ...  # the HTTP status of an unknown address
