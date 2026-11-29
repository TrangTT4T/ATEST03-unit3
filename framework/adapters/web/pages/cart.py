"""Cart page: /cart.html. One row per product (Swag Labs holds one of each)."""

from __future__ import annotations

from playwright.sync_api import Locator, Page, expect

from framework.adapters.web.components import CartRows
from framework.adapters.web.pages.base import BasePage
from framework.domain import Cart, Catalogue, Money


class CartPage(BasePage):
    PATH = "/cart.html"

    def __init__(self, page: Page, catalogue: Catalogue) -> None:
        super().__init__(page)
        self._catalogue = catalogue
        self.cart_list = self.find(self._cart_list)
        self.continue_shopping_button = self.find(self._continue_shopping_button)
        self.checkout_button = self.find(self._checkout_button)

    def open(self) -> CartPage:
        return self.open_path(self.PATH)

    def wait_until_loaded(self) -> None:
        expect(self.cart_list).to_be_visible()  # shown for empty and filled carts

    # --- reading -------------------------------------------------------------
    def _rows(self) -> Locator:
        return self.cart_list.locator(self._row)

    def read(self) -> Cart:
        """The lines shown; the page shows no subtotal, so the total is the lines added up."""
        self.wait_until_loaded()
        lines = tuple(CartRows(self._rows()).read(self._catalogue))
        total = sum((line.line_total for line in lines), Money.zero(self._catalogue.currency))
        return Cart(lines, total)

    def is_empty(self) -> bool:
        return self._rows().count() == 0

    def header_count(self) -> int:
        return self.header.cart_count()

    # --- changing ------------------------------------------------------------
    def remove(self, name: str) -> None:
        row = CartRows(self._rows()).the_only_one(name)
        row.locator(self._row_remove_button).click()
        expect(row).to_have_count(0)

    def continue_shopping(self) -> None:
        self.continue_shopping_button.click()
        self.page.wait_for_url("**/inventory.html")

    def check_out(self) -> None:
        self.checkout_button.click()
        self.page.wait_for_url("**/checkout-step-one.html")

    # --- Locators -------------------------------------------------------------
    _cart_list = "[data-test='cart-list']"
    _row = "[data-test='inventory-item']"
    _row_remove_button = "button[data-test^='remove']"
    _continue_shopping_button = "[data-test='continue-shopping']"
    _checkout_button = "[data-test='checkout']"
