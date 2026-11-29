"""Checkout complete: /checkout-complete.html, the order confirmation."""

from __future__ import annotations

from playwright.sync_api import Page, expect

from framework.adapters.web.pages.base import BasePage


class CheckoutCompletePage(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.confirmation = self.find(self._confirmation)
        self.back_home_button = self.find(self._back_home_button)

    def wait_until_loaded(self) -> None:
        expect(self.confirmation).to_be_visible()

    def confirmation_text(self) -> str:
        self.wait_until_loaded()
        return self.confirmation.inner_text().strip()

    def back_home(self) -> None:
        self.back_home_button.click()
        self.page.wait_for_url("**/inventory.html")

    # --- Locators -------------------------------------------------------------
    _confirmation = "[data-test='complete-header']"
    _back_home_button = "[data-test='back-to-products']"
