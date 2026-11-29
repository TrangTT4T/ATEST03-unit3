"""Products page, product page, sorting, and the side menu."""

import re

import pytest
from playwright.sync_api import expect

from framework.adapters.web.shop import Shop
from framework.domain import SortOrder

pytestmark = pytest.mark.web


def test_products_page_matches_the_catalogue(shop: Shop) -> None:
    cards = {card.name: card for card in shop.inventory().open().products()}
    assert sorted(cards) == shop.catalogue.names()
    for name, card in cards.items():
        item = shop.catalogue.by_name(name)
        assert (card.price, card.description) == (item.price, item.description), name


def test_product_card_opens_its_product_page(shop: Shop) -> None:
    shop.inventory().open().open_product("Sauce Labs Onesie")
    product = shop.product()
    product.wait_until_loaded()
    assert product.read().name == "Sauce Labs Onesie"
    product_id = shop.catalogue.by_name("Sauce Labs Onesie").first_available_variant().id
    expect(shop.page).to_have_url(re.compile(rf"/inventory-item\.html\?id={product_id}$"))


def test_product_page_adds_and_removes_the_product(shop: Shop) -> None:
    product = shop.open_product("Sauce Labs Backpack")
    product.add_to_cart()
    product.header.expect_cart_count(1)
    product.remove_from_cart()
    product.header.expect_cart_count(0)
    product.back_to_products()


@pytest.mark.parametrize("order", list(SortOrder), ids=lambda order: order.name.lower())
def test_sort_box_orders_the_list(shop: Shop, order: SortOrder) -> None:
    page = shop.inventory().open()
    page.sort_by(order)
    cards = page.products()
    assert order.keys(cards) == order.expected_keys(cards)


def test_side_menu_shows_its_links(shop: Shop) -> None:
    menu = shop.inventory().open().menu
    menu.open()
    for name in ("All Items", "About", "Logout", "Reset App State"):
        expect(menu.link(name)).to_be_visible()
    menu.close()
