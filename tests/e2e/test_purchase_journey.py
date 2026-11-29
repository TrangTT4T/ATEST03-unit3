"""P1 · The purchase journey: sorted list → product page → cart → remove → checkout → order."""

import pytest
from playwright.sync_api import expect

from framework.adapters.web.shop import Shop
from framework.adapters.web.steps import business_step
from framework.domain import SortOrder
from framework.requirements_marks import covers
from framework.testdata import new_customer

pytestmark = [pytest.mark.e2e, pytest.mark.p1]


@covers("REQ-01", "REQ-02", "REQ-03", "REQ-04", "REQ-05", "REQ-07")
def test_customer_buys_two_products(shop: Shop) -> None:
    jacket = shop.catalogue.by_name("Sauce Labs Fleece Jacket")
    onesie = shop.catalogue.by_name("Sauce Labs Onesie")
    light = shop.catalogue.by_name("Sauce Labs Bike Light")

    with business_step(shop.page, "Sort by price and open the dearest product"):
        inventory = shop.inventory().open()
        inventory.sort_by(SortOrder.PRICE_HIGH_TO_LOW)
        assert inventory.products()[0].name == jacket.name
        inventory.open_product(jacket.name)
        product = shop.product()
        product.wait_until_loaded()
        expect(product.price).to_have_text(str(jacket.price))

    with business_step(shop.page, "Add the jacket, then the onesie and the bike light from the list"):
        product.add_to_cart()
        product.back_to_products()
        inventory.grid.add(onesie.name)
        inventory.grid.add(light.name)
        inventory.header.expect_cart_count(3)

    with business_step(shop.page, "Review the cart"):
        inventory.header.open_cart()
        cart_page = shop.cart()
        cart = cart_page.read()
        assert cart.quantities() == {jacket.name: 1, onesie.name: 1, light.name: 1}, cart.describe()
        assert cart.total == jacket.price + onesie.price + light.price, cart.describe()
        assert shop.storage.cart().quantities() == cart.quantities(), "cart page and stored cart disagree"

    with business_step(shop.page, "Remove the bike light"):
        cart_page.remove(light.name)
        cart = cart_page.read()
        assert cart.total == jacket.price + onesie.price, cart.describe()

    with business_step(shop.page, "Check out and compare the order summary"):
        cart_page.check_out()
        information = shop.checkout_information()
        information.fill(new_customer())
        information.continue_to_overview()
        overview = shop.checkout_overview()
        summary = overview.order_summary()
        assert summary.quantities() == cart.quantities()
        assert summary.subtotal == cart.total
        assert summary.total == summary.subtotal + summary.tax

    with business_step(shop.page, "Finish the order"):
        overview.finish()
        assert shop.checkout_complete().confirmation_text() == "Thank you for your order!"
        shop.checkout_complete().header.expect_cart_count(0)
