"""Navigation steps: checkout, the side menu, and unknown addresses."""

from decimal import Decimal

from pytest_bdd import then, when

from framework.domain import OrderSummary
from framework.ports import Store
from framework.step_types import parsed


# --- checkout ------------------------------------------------------------------
@when("they proceed to checkout", target_fixture="page_title")
def proceed_to_checkout(store: Store) -> str:
    return store.go_to_checkout()


@then("the checkout page is shown")
def checkout_shown(page_title: str) -> None:
    assert page_title.startswith("Checkout"), f"expected the checkout page, got {page_title!r}"


@then("the order summary lists the same products and quantities as the cart", target_fixture="summary")
def summary_matches_cart(store: Store) -> OrderSummary:
    cart = store.cart()  # read before the summary: reading the cart leaves the checkout
    summary = store.checkout_summary()
    assert summary.quantities() == cart.quantities(), (
        f"checkout {summary.quantities()} vs cart {cart.quantities()}"
    )
    return summary


@then("the item total equals the cart subtotal")
def item_total_matches_cart(store: Store, summary: OrderSummary) -> None:
    cart_total = store.cart().total
    assert summary.subtotal == cart_total, f"item total {summary.subtotal} vs cart {cart_total}"


@then(parsed("the tax is {rate:d} percent of the item total"))
def tax_is_rate(summary: OrderSummary, rate: int) -> None:
    expected = summary.subtotal.percent(Decimal(rate))
    assert summary.tax == expected, f"tax {summary.tax}, expected {rate} % of {summary.subtotal} = {expected}"


@then("the order total equals the item total plus the tax")
def total_is_subtotal_plus_tax(summary: OrderSummary) -> None:
    expected = summary.subtotal + summary.tax
    assert summary.total == expected, f"total {summary.total}, expected {summary.subtotal} + {summary.tax}"


@when("they complete the order", target_fixture="confirmation")
def complete_order(store: Store) -> str:
    return store.complete_order()


@then(parsed('the confirmation "{text:Quoted}" is shown'))
def confirmation_shown(confirmation: str, text: str) -> None:
    assert confirmation == text, f"confirmation is {confirmation!r}, expected {text!r}"


# --- side menu and addresses -----------------------------------------------------
@when("they reset the app state")
def reset_app_state(store: Store) -> None:
    store.reset_app_state()


@when(parsed('the visitor looks at "{link:Quoted}" in the side menu'), target_fixture="link_target")
def look_at_menu_link(store: Store, link: str) -> str:
    return store.menu_link_target(link)


@then("the link leads to the Sauce Labs website")
def leads_to_sauce_labs(link_target: str) -> None:
    assert link_target.rstrip("/") == "https://saucelabs.com", f"the link leads to {link_target!r}"


@when("the visitor opens an address that does not exist", target_fixture="missing_status")
def open_missing(store: Store) -> int | None:
    return store.open_missing_page()


@then("the visitor sees the not-found page")
def not_found_shown(missing_status: int | None) -> None:
    # HTTP status belongs in the step, not in business-facing Gherkin.
    assert missing_status == 404, f"expected HTTP 404, got {missing_status}"
