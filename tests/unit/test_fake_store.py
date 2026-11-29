"""The fake must behave like the real store, or offline runs prove nothing."""

from decimal import Decimal

import pytest

from framework.accounts import Accounts
from framework.adapters.fake import FakeStore
from framework.domain import Money, SortOrder
from framework.errors import AmbiguousTargetError, DataUnavailableError, NotSupportedOnPlatformError
from framework.ports import Store

ACCOUNTS = Accounts.stand_ins()


def _web() -> FakeStore:
    return FakeStore.from_snapshot(accounts=ACCOUNTS)


def test_fake_implements_the_store_port() -> None:
    assert isinstance(_web(), Store)
    assert isinstance(FakeStore.for_mobile(), Store)


@pytest.mark.parametrize(
    ("role", "error"),
    [
        ("locked out", "Epic sadface: Sorry, this user has been locked out."),
        ("unknown", "Epic sadface: Username and password do not match any user in this service"),
        ("wrong password", "Epic sadface: Username and password do not match any user in this service"),
        ("no username", "Epic sadface: Username is required"),
        ("no password", "Epic sadface: Password is required"),
    ],
)
def test_refused_logins_say_why_like_swag_labs(role: str, error: str) -> None:
    store = _web()
    outcome = store.log_in(ACCOUNTS.customer(role))
    assert (outcome.logged_in, outcome.error) == (False, error)
    assert store.is_logged_in() is False


def test_login_logout_and_the_login_rule() -> None:
    store = _web()
    assert store.log_in(ACCOUNTS.customer("standard")).logged_in
    store.log_out()
    assert store.is_logged_in() is False
    assert "when you are logged in" in store.visit_products_logged_out()


def test_a_refused_set_up_login_is_a_data_problem() -> None:
    with pytest.raises(DataUnavailableError, match="locked out"):
        _web().start_session(ACCOUNTS.customer("locked out"))


def test_web_holds_one_of_each_product_and_has_no_quantity_field() -> None:
    store = _web()
    store.add("Sauce Labs Onesie")
    with pytest.raises(NotSupportedOnPlatformError, match="one of each"):
        store.add("Sauce Labs Onesie")
    with pytest.raises(NotSupportedOnPlatformError, match="quantity"):
        store.set_quantity("Sauce Labs Onesie", 2)


def test_cart_total_uses_catalogue_prices() -> None:
    store = _web()
    store.prefill({"Sauce Labs Backpack": 1, "Sauce Labs Bike Light": 1})
    assert store.cart().total == Money(Decimal("39.98"))


def test_sorted_listing_follows_the_order() -> None:
    cards = _web().sort_catalogue(SortOrder.PRICE_HIGH_TO_LOW)
    assert cards[0].name == "Sauce Labs Fleece Jacket"
    assert SortOrder.PRICE_HIGH_TO_LOW.keys(cards) == SortOrder.PRICE_HIGH_TO_LOW.expected_keys(cards)


def test_checkout_adds_8_percent_tax_and_finishing_empties_the_cart() -> None:
    store = _web()
    store.prefill({"Sauce Labs Backpack": 1, "Sauce Labs Onesie": 1})
    assert store.go_to_checkout() == "Checkout: Your Information"
    summary = store.checkout_summary()
    assert summary.quantities() == {"Sauce Labs Backpack": 1, "Sauce Labs Onesie": 1}
    assert (summary.subtotal, summary.tax, summary.total) == (
        Money(Decimal("37.98")),
        Money(Decimal("3.04")),  # observed live for $37.98
        Money(Decimal("41.02")),
    )
    assert store.complete_order() == "Thank you for your order!"
    assert store.cart().item_count == 0


def test_reset_app_state_empties_the_cart() -> None:
    store = _web()
    store.prefill({"Sauce Labs Backpack": 1})
    store.reset_app_state()
    assert store.cart().item_count == 0


def test_side_menu_and_missing_page() -> None:
    store = _web()
    assert store.menu_link_target("About") == "https://saucelabs.com/"
    assert store.open_missing_page() == 404


def test_mobile_fake_keeps_quantities_and_quantity_zero_removes() -> None:
    store = FakeStore.for_mobile()
    store.prefill({"Sauce Labs Backpack": 2})
    store.set_quantity("Sauce Labs Backpack", 3)
    assert store.cart().quantity_of("Sauce Labs Backpack") == 3
    store.set_quantity("Sauce Labs Backpack", 0)
    assert store.cart().quantity_of("Sauce Labs Backpack") == 0


def test_set_quantity_needs_exactly_one_line() -> None:
    """Like every adapter: one name must mean one line, never "whichever comes first"."""
    with pytest.raises(AmbiguousTargetError, match="has 0 lines"):
        FakeStore.for_mobile().set_quantity("Sauce Labs Backpack", 3)
