import re
from decimal import Decimal

import pytest

from framework.adapters.web.store import WebStore
from framework.domain import Cart, CartLine, Money
from framework.errors import CartInconsistencyError


def _cart(qty: int, total: str) -> Cart:
    return Cart(
        (CartLine("Sauce Labs Backpack", "Default", qty, Money(Decimal(total))),), Money(Decimal(total))
    )


def test_matching_layers_pass() -> None:
    WebStore._check_consistent(_cart(1, "29.99"), _cart(1, "29.99"), header_count=1)


@pytest.mark.parametrize(
    ("ui", "data", "header", "message"),
    [
        (_cart(1, "29.99"), Cart.empty(), 0, "products"),
        (_cart(1, "19.99"), _cart(1, "29.99"), 1, "total"),
        (_cart(1, "29.99"), _cart(1, "29.99"), 2, "cart badge 2"),
    ],
)
def test_disagreement_is_a_product_defect(ui: Cart, data: Cart, header: int, message: str) -> None:
    with pytest.raises(CartInconsistencyError, match=re.escape(message)):
        WebStore._check_consistent(ui, data, header)
