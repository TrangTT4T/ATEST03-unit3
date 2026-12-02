"""Cart page, checkout pages, and Reset App State."""

import pytest
from playwright.sync_api import expect

from framework.adapters.web.shop import Shop
from framework.domain import Money
from framework.testdata import new_customer

pytestmark = pytest.mark.web

TAX_PERCENT = 8


def _prefill(shop: Shop, *names: str) -> None:
    """Set-up through the shop's data layer, then reload so the page shows it."""
    shop.storage.fill(names)
    shop.page.reload()


def test_empty_cart_page_and_continue_shopping(shop: Shop) -> None:
    cart = shop.cart().open()
    assert cart.is_empty()
    assert cart.read().item_count == 0
    cart.continue_shopping()
    shop.inventory().wait_until_loaded()


def test_cart_page_reads_lines_and_total(shop: Shop) -> None:
    _prefill(shop, "Sauce Labs Backpack", "Sauce Labs Onesie")
    cart = shop.cart().open().read()
    assert cart.quantities() == {"Sauce Labs Backpack": 1, "Sauce Labs Onesie": 1}
    assert (
        cart.total
        == shop.catalogue.by_name("Sauce Labs Backpack").price
        + shop.catalogue.by_name("Sauce Labs Onesie").price
    )


def test_cart_page_removes_a_product(shop: Shop) -> None:
    _prefill(shop, "Sauce Labs Backpack", "Sauce Labs Onesie")
    page = shop.cart().open()
    page.remove("Sauce Labs Backpack")
    page.header.expect_cart_count(1)
    assert page.read().quantities() == {"Sauce Labs Onesie": 1}
    assert shop.storage.cart().quantities() == {"Sauce Labs Onesie": 1}


def test_checkout_overview_matches_the_cart(shop: Shop) -> None:
    _prefill(shop, "Sauce Labs Backpack", "Sauce Labs Bike Light")
    cart_page = shop.cart().open()
    cart = cart_page.read()
    cart_page.check_out()
    information = shop.checkout_information()
    information.fill(new_customer())
    information.continue_to_overview()
    summary = shop.checkout_overview().order_summary()
    assert summary.quantities() == cart.quantities()
    assert summary.subtotal == cart.total
    assert summary.tax == summary.subtotal.percent(TAX_PERCENT)
    assert summary.total == summary.subtotal + summary.tax


def test_checkout_needs_the_customer_details(shop: Shop) -> None:
    _prefill(shop, "Sauce Labs Onesie")
    shop.cart().open().check_out()
    information = shop.checkout_information()
    information.continue_button.click()
    expect(information.error).to_have_text("Error: First Name is required")


def test_finishing_the_order_empties_the_cart(shop: Shop) -> None:
    _prefill(shop, "Sauce Labs Onesie")
    shop.cart().open().check_out()
    information = shop.checkout_information()
    information.fill(new_customer())
    information.continue_to_overview()
    shop.checkout_overview().finish()
    complete = shop.checkout_complete()
    assert complete.confirmation_text() == "Thank you for your order!"
    complete.header.expect_cart_count(0)
    assert shop.storage.product_ids() == []
    complete.back_home()


def test_reset_app_state_empties_the_cart(shop: Shop) -> None:
    _prefill(shop, "Sauce Labs Backpack")
    page = shop.inventory().open()
    page.menu.reset_app_state()
    page.header.expect_cart_count(0)
    assert shop.storage.cart().item_count == 0
    assert shop.cart().open().read().total == Money.zero()


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,  # only a failed check is the known defect; anything else must surface
    reason="Known shop defect F1 (2026-11-27): after Reset App State the cart is empty but the "
    "product's button still says 'Remove'. strict=True: when Swag Labs fixes it, this test XPASSes.",
)
def test_reset_app_state_resets_the_product_buttons(shop: Shop) -> None:
    page = shop.inventory().open()
    page.grid.add("Sauce Labs Backpack")
    page.menu.reset_app_state()
    page.header.expect_cart_count(0)
    expect(page.grid.button("Sauce Labs Backpack")).to_have_text("Add to cart", timeout=3000)
