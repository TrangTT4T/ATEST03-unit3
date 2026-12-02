"""Network control: what the shop stores and loads, and how it copes with failing requests.

Swag Labs keeps the cart in the browser (localStorage), not on a server: adding a product
sends no request. What can fail on the network are its images and third-party scripts.
"""

from collections import Counter

import pytest
from playwright.sync_api import expect

from framework.adapters.web.network import simulate_failure
from framework.adapters.web.shop import Shop
from framework.adapters.web.steps import business_step
from framework.requirements_marks import covers

pytestmark = pytest.mark.e2e

PRODUCT_IMAGES = "**/static/media/*.jpg"


@pytest.mark.p1
@covers("REQ-03")
def test_the_added_product_is_what_the_shop_stores(shop: Shop) -> None:
    item = shop.catalogue.by_name("Sauce Labs Bike Light")
    product = shop.open_product(item.name)
    product.add_to_cart()
    product.header.expect_cart_count(1)
    assert shop.storage.product_ids() == [item.first_available_variant().id]


@pytest.mark.p2
@covers("REQ-02", "REQ-03")
@pytest.mark.parametrize("status", [500, None], ids=["http-500", "network"])
def test_failing_product_images_do_not_stop_shopping(shop: Shop, status: int | None) -> None:
    item = shop.catalogue.by_name("Sauce Labs Backpack")

    with business_step(shop.page, "Product images fail to load"):
        simulate_failure(shop.page, PRODUCT_IMAGES, status=status)
        product = shop.open_product(item.name)

    with business_step(shop.page, "The details are shown and the product can still be added"):
        shown = product.read()
        assert (shown.name, shown.price, shown.description) == (item.name, item.price, item.description)
        product.add_to_cart()
        product.header.expect_cart_count(1)


@pytest.mark.p2
def test_shop_works_with_third_party_scripts_silenced(shop: Shop, silenced: Counter[str]) -> None:
    product = shop.open_product("Sauce Labs Onesie")
    product.add_to_cart()
    product.header.expect_cart_count(1)
    expect(product.remove_button).to_be_visible()
    assert sum(silenced.values()) > 0, "expected the shop to send telemetry to backtrace.io"
