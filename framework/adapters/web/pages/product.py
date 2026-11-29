"""Product page: /inventory-item.html?id=<product id>."""

from __future__ import annotations

from playwright.sync_api import Page, expect

from framework.adapters.web.pages.base import BasePage
from framework.domain import CatalogueItem, Money, Product


class ProductPage(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.name = self.find(self._name)
        self.description = self.find(self._description)
        self.price = self.find(self._price)
        self.add_button = self.find(self._add_button)
        self.remove_button = self.find(self._remove_button)
        self.back_button = self.find(self._back_button)

    def open_for(self, item: CatalogueItem) -> ProductPage:
        """Open the page by the product's id from the catalogue (the address has no name in it)."""
        self.open_path(f"/inventory-item.html?id={item.first_available_variant().id}")
        expect(self.name).to_have_text(item.name)
        return self

    def wait_until_loaded(self) -> None:
        # The address changes before the page is drawn: until then the product LIST is still shown
        # (with six names). The back button exists only on a product page.
        expect(self.back_button).to_be_visible()
        expect(self.name).to_be_visible()

    def read(self) -> Product:
        return Product(
            name=self.name.inner_text().strip(),
            price=Money.parse(self.price.inner_text()),
            available=self.add_button.is_visible() or self.remove_button.is_visible(),
            description=self.description.inner_text().strip(),
        )

    def add_to_cart(self) -> None:
        """Add the product; its button turns into Remove."""
        self.add_button.click()
        expect(self.remove_button).to_be_visible()

    def remove_from_cart(self) -> None:
        self.remove_button.click()
        expect(self.add_button).to_be_visible()

    def back_to_products(self) -> None:
        self.back_button.click()
        self.page.wait_for_url("**/inventory.html")

    # --- Locators -------------------------------------------------------------
    _name = "[data-test='inventory-item-name']"
    _description = "[data-test='inventory-item-desc']"
    _price = "[data-test='inventory-item-price']"
    _add_button = "[data-test='add-to-cart']"
    _remove_button = "[data-test='remove']"
    _back_button = "[data-test='back-to-products']"
