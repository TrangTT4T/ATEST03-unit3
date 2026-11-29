"""Checkout step two: /checkout-step-two.html, the order summary (read-only until Finish)."""

from __future__ import annotations

from playwright.sync_api import Page, expect

from framework.adapters.web.components import CartRows
from framework.adapters.web.pages.base import BasePage
from framework.domain import Catalogue, Money, OrderSummary


class CheckoutOverviewPage(BasePage):
    def __init__(self, page: Page, catalogue: Catalogue) -> None:
        super().__init__(page)
        self._catalogue = catalogue
        self.cart_list = self.find(self._cart_list)
        self.item_total = self.find(self._item_total)
        self.tax = self.find(self._tax)
        self.total = self.find(self._total)
        self.finish_button = self.find(self._finish_button)

    def wait_until_loaded(self) -> None:
        expect(self.total).to_be_visible()

    def order_summary(self) -> OrderSummary:
        self.wait_until_loaded()
        currency = self._catalogue.currency
        return OrderSummary(
            lines=tuple(CartRows(self.cart_list.locator(self._row)).read(self._catalogue)),
            subtotal=Money.parse(self.item_total.inner_text(), currency),
            tax=Money.parse(self.tax.inner_text(), currency),
            total=Money.parse(self.total.inner_text(), currency),
        )

    def finish(self) -> None:
        self.finish_button.click()
        self.page.wait_for_url("**/checkout-complete.html")

    # --- Locators -------------------------------------------------------------
    _cart_list = "[data-test='cart-list']"
    _row = "[data-test='inventory-item']"
    _item_total = "[data-test='subtotal-label']"
    _tax = "[data-test='tax-label']"
    _total = "[data-test='total-label']"
    _finish_button = "[data-test='finish']"
