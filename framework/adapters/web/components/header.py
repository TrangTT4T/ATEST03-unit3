"""Header: page title and the cart icon with its badge. Present on every page after login."""

from __future__ import annotations

from playwright.sync_api import Page, expect


class Header:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.title = page.locator(self._title)
        self.cart_link = page.locator(self._cart_link)
        self.cart_badge = page.locator(self._cart_badge)

    def cart_count(self) -> int:
        """The number on the cart icon now (0 when the badge is absent). After a change use
        ``expect_cart_count``."""
        if self.cart_badge.count() == 0:
            return 0
        return int(self.cart_badge.inner_text())

    def expect_cart_count(self, count: int) -> None:
        """Wait until the cart icon shows ``count`` (0: no badge)."""
        if count == 0:
            expect(self.cart_badge).to_have_count(0)
        else:
            expect(self.cart_badge).to_have_text(str(count))

    def open_cart(self) -> None:
        self.cart_link.click()
        self.page.wait_for_url("**/cart.html")

    # --- Locators -------------------------------------------------------------
    _title = "[data-test='title']"
    _cart_link = "[data-test='shopping-cart-link']"
    _cart_badge = "[data-test='shopping-cart-badge']"
