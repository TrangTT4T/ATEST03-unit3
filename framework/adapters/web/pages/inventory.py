"""Products page: /inventory.html, the list of every product and the sort box."""

from __future__ import annotations

from playwright.sync_api import Page, expect

from framework.adapters.web.components import ProductGrid
from framework.adapters.web.guard import ensure_not_blocked
from framework.adapters.web.pages.base import BasePage
from framework.domain import ProductCard, SortOrder


class InventoryPage(BasePage):
    PATH = "/inventory.html"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.grid = ProductGrid(page)
        self.sort_box = self.find(self._sort_box)

    def open(self) -> InventoryPage:
        return self.open_path(self.PATH)

    def wait_until_loaded(self) -> None:
        expect(self.header.title).to_have_text("Products")

    def visit(self) -> bool:
        """Go to the products page: True if it opened, False if the shop sent the browser to log in."""
        response = self.page.goto(self.PATH)
        ensure_not_blocked(self.page, response.status if response else None)
        expect(self.header.title.or_(self.find(self._login_button))).to_be_visible()
        return self.header.title.is_visible()

    def products(self) -> list[ProductCard]:
        return self.grid.read()

    def sort_by(self, order: SortOrder) -> None:
        self.sort_box.select_option(label=order.value)
        expect(self.find(self._active_sort)).to_have_text(order.value)

    def open_product(self, name: str) -> None:
        self.grid.open(name)

    # --- Locators -------------------------------------------------------------
    _sort_box = "[data-test='product-sort-container']"
    _active_sort = "[data-test='active-option']"
    _login_button = "[data-test='login-button']"  # where the shop sends a visitor who is not logged in
