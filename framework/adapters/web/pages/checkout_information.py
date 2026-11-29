"""Checkout step one: /checkout-step-one.html, the customer's details."""

from __future__ import annotations

from playwright.sync_api import Page, expect

from framework.adapters.web.pages.base import BasePage
from framework.domain import Customer


class CheckoutInformationPage(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.first_name = self.find(self._first_name)
        self.last_name = self.find(self._last_name)
        self.postal_code = self.find(self._postal_code)
        self.continue_button = self.find(self._continue_button)
        self.error = self.find(self._error)

    def wait_until_loaded(self) -> None:
        expect(self.continue_button).to_be_visible()

    def fill(self, customer: Customer) -> None:
        self.first_name.fill(customer.first_name)
        self.last_name.fill(customer.last_name)
        self.postal_code.fill(customer.postal_code)

    def continue_to_overview(self) -> None:
        self.continue_button.click()
        self.page.wait_for_url("**/checkout-step-two.html")

    # --- Locators -------------------------------------------------------------
    _first_name = "[data-test='firstName']"
    _last_name = "[data-test='lastName']"
    _postal_code = "[data-test='postalCode']"
    _continue_button = "[data-test='continue']"
    _error = "[data-test='error']"
