"""P2 · Finding products, the login rule, and shopper isolation."""

from collections.abc import Callable

import pytest
from playwright.sync_api import expect

from framework.adapters.web.network import silence_third_parties
from framework.adapters.web.shop import Shop
from framework.adapters.web.steps import business_step
from framework.domain import SortOrder
from framework.requirements_marks import covers

pytestmark = [pytest.mark.e2e, pytest.mark.p2]


@covers("REQ-01", "REQ-02")
def test_customer_sorts_by_name_and_sees_catalogue_details(shop: Shop) -> None:
    with business_step(shop.page, "Sort the list from Z to A"):
        inventory = shop.inventory().open()
        inventory.sort_by(SortOrder.NAME_Z_TO_A)
        cards = inventory.products()
        assert [card.name for card in cards] == sorted(shop.catalogue.names(), reverse=True)
        for card in cards:  # every card shows the catalogue price
            assert card.price == shop.catalogue.by_name(card.name).price, card

    with business_step(shop.page, "Open the first product"):
        first = shop.catalogue.by_name(cards[0].name)
        inventory.open_product(first.name)
        product = shop.product()
        product.wait_until_loaded()
        shown = product.read()
        assert (shown.name, shown.price, shown.description) == (first.name, first.price, first.description)


@covers("REQ-06")
def test_visitor_cannot_skip_the_login(visitor_shop: Shop) -> None:
    with business_step(visitor_shop.page, "Go straight to the products page"):
        assert visitor_shop.inventory().visit() is False

    with business_step(visitor_shop.page, "The login page says why"):
        expect(visitor_shop.login().error).to_contain_text("'/inventory.html' when you are logged in")


@covers("REQ-04")
def test_two_shoppers_have_separate_carts(new_shop: Callable[..., Shop]) -> None:
    alice, bob = new_shop(), new_shop()
    for shopper in (alice, bob):
        silence_third_parties(shopper.page.context)

    with business_step(alice.page, "Alice adds a backpack"):
        product = alice.open_product("Sauce Labs Backpack")
        product.add_to_cart()
        product.header.expect_cart_count(1)

    with business_step(bob.page, "Bob's cart is still empty"):
        assert bob.cart().open().is_empty()
        assert bob.storage.cart().item_count == 0
