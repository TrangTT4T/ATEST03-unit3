from decimal import Decimal

import pytest

from framework.domain import Cart, CartLine, Catalogue, Money, ProductCard, SortOrder
from framework.errors import DataUnavailableError


def test_snapshot_matches_the_live_store_facts(catalogue_snapshot: Catalogue) -> None:
    backpack = catalogue_snapshot.by_name("Sauce Labs Backpack")
    assert backpack.price == Money(Decimal("29.99"))
    assert backpack.first_available_variant().id == 4  # /inventory-item.html?id=4
    assert backpack.description.startswith("carry.allTheThings()")
    assert len(catalogue_snapshot.names()) == 6
    assert catalogue_snapshot.sold_out() == []


def test_unknown_product_lists_what_exists(catalogue_snapshot: Catalogue) -> None:
    with pytest.raises(DataUnavailableError, match="Sauce Labs Backpack"):
        catalogue_snapshot.by_name("Sauce Labs Hat")


def test_product_found_by_the_id_the_shop_stores(catalogue_snapshot: Catalogue) -> None:
    assert catalogue_snapshot.by_variant_id(2).name == "Sauce Labs Onesie"
    with pytest.raises(DataUnavailableError, match="99"):
        catalogue_snapshot.by_variant_id(99)


def _line(name: str, variant: str, qty: int, total: str) -> CartLine:
    return CartLine(name, variant, qty, Money(Decimal(total)))


def test_cart_adds_up_lines_of_one_product() -> None:
    cart = Cart(
        (
            _line("Sauce Labs Bolt T-Shirt", "Red", 1, "15.99"),
            _line("Sauce Labs Bolt T-Shirt", "Black", 2, "31.98"),
            _line("Sauce Labs Onesie", "Default", 1, "7.99"),
        ),
        Money(Decimal("55.96")),
    )
    assert cart.quantity_of("Sauce Labs Bolt T-Shirt") == 3
    assert cart.item_count == 4
    assert cart.quantities() == {"Sauce Labs Bolt T-Shirt": 3, "Sauce Labs Onesie": 1}
    assert cart.describe() == (
        "1 x Sauce Labs Bolt T-Shirt (Red), 2 x Sauce Labs Bolt T-Shirt (Black), "
        "1 x Sauce Labs Onesie (Default); total $55.96"
    )


def test_empty_cart() -> None:
    assert Cart.empty().item_count == 0
    assert Cart.empty().describe() == "empty cart"


def _cards(*pairs: tuple[str, str]) -> list[ProductCard]:
    return [ProductCard(name, Money(Decimal(price))) for name, price in pairs]


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        ("Name (A to Z)", ["A", "B", "C"]),
        ("Name (Z to A)", ["C", "B", "A"]),
        ("Price (low to high)", [Money(Decimal(1)), Money(Decimal(2)), Money(Decimal(3))]),
        ("Price (high to low)", [Money(Decimal(3)), Money(Decimal(2)), Money(Decimal(1))]),
    ],
)
def test_sort_order_is_its_own_oracle(label: str, expected: list[object]) -> None:
    cards = _cards(("B", "3"), ("A", "2"), ("C", "1"))
    assert SortOrder.from_label(label).expected_keys(cards) == expected


def test_sort_order_compares_prices_not_names_when_prices_tie() -> None:
    cards = _cards(("Z", "15.99"), ("A", "15.99"), ("M", "7.99"))
    order = SortOrder.PRICE_LOW_TO_HIGH
    assert order.keys([cards[2], cards[0], cards[1]]) == order.expected_keys(cards)
    assert order.keys([cards[2], cards[1], cards[0]]) == order.expected_keys(cards)


def test_unknown_sort_label_lists_the_real_ones() -> None:
    with pytest.raises(DataUnavailableError, match=r"Price \(low to high\)"):
        SortOrder.from_label("Cheapest first")
