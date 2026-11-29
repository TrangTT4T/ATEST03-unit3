"""Cart rows, shared by the cart page and the checkout overview, which use the same row markup."""

from __future__ import annotations

from playwright.sync_api import Locator

from framework.adapters.web.selectors import quoted
from framework.domain import CartLine, Catalogue, Money
from framework.errors import AmbiguousTargetError


class CartRows:
    """The product rows of one cart view; the caller scopes ``rows``."""

    def __init__(self, rows: Locator) -> None:
        self.rows = rows

    def read(self, catalogue: Catalogue) -> list[CartLine]:
        lines = []
        for row in self.rows.all():
            name = row.locator(self._name).inner_text().strip()
            quantity = int(row.locator(self._quantity).inner_text())
            variant = catalogue.by_name(name).first_available_variant().title  # one variant per product
            price = Money.parse(row.locator(self._price).inner_text(), catalogue.currency)
            lines.append(CartLine(name, variant, quantity, price * quantity))
        return lines

    def the_only_one(self, name: str) -> Locator:
        """The single row of ``name``; several rows or none make the request ambiguous."""
        row = self.rows.filter(has=self.rows.page.locator(self._name_exact.format(name=quoted(name))))
        count = row.count()
        if count != 1:
            raise AmbiguousTargetError(
                f"{name!r} has {count} lines in the cart; this action needs exactly one"
            )
        return row

    # --- Locators (inside one cart row) -----------------------------------------
    _name = "[data-test='inventory-item-name']"
    _name_exact = "[data-test='inventory-item-name']:text-is({name})"
    _quantity = "[data-test='item-quantity']"
    _price = "[data-test='inventory-item-price']"
