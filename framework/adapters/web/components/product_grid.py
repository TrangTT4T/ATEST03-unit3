"""Product list: the cards on the products page."""

from __future__ import annotations

import re

from playwright.sync_api import Locator, Page, expect

from framework.adapters.web.selectors import quoted
from framework.domain import Money, ProductCard

PRODUCT_PAGE = re.compile(r"/inventory-item\.html\?id=\d+$")


class ProductGrid:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.cards = page.locator(self._card)

    def read(self) -> list[ProductCard]:
        """Every card, in the order shown."""
        expect(self.cards.first).to_be_visible()
        return [
            ProductCard(
                name=card.locator(self._card_name).inner_text().strip(),
                price=Money.parse(card.locator(self._card_price).inner_text()),
                description=card.locator(self._card_description).inner_text().strip(),
            )
            for card in self.cards.all()
        ]

    def names(self) -> list[str]:
        return [card.name for card in self.read()]

    def card(self, name: str) -> Locator:
        """The one card of ``name`` (two would be a strict-mode error, not a silent pick)."""
        return self.cards.filter(has=self.page.locator(self._card_name_exact.format(name=quoted(name))))

    def open(self, name: str) -> None:
        self.card(name).locator(self._card_name).click()
        self.page.wait_for_url(PRODUCT_PAGE)

    def add(self, name: str) -> None:
        self.card(name).locator(self._add_button).click()
        expect(self.card(name).locator(self._remove_button)).to_be_visible()

    def remove(self, name: str) -> None:
        self.card(name).locator(self._remove_button).click()
        expect(self.card(name).locator(self._add_button)).to_be_visible()

    def button(self, name: str) -> Locator:
        """The card's cart button: "Add to cart" or "Remove"."""
        return self.card(name).locator(self._button)

    # --- Locators -------------------------------------------------------------
    _card = "[data-test='inventory-item']"
    # Inside one card:
    _card_name = "[data-test='inventory-item-name']"
    _card_name_exact = "[data-test='inventory-item-name']:text-is({name})"
    _card_price = "[data-test='inventory-item-price']"
    _card_description = "[data-test='inventory-item-desc']"
    _button = "button"
    _add_button = "button[data-test^='add-to-cart']"
    _remove_button = "button[data-test^='remove']"
