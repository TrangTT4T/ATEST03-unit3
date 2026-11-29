"""Account steps: logging in and out, and pages that need a login."""

from pytest_bdd import then, when

from framework.accounts import Accounts
from framework.domain import LoginOutcome
from framework.ports import Store
from framework.step_types import parsed


@when(parsed('the "{role:Quoted}" customer logs in'), target_fixture="login")
def log_in_as(store: Store, accounts: Accounts, role: str) -> LoginOutcome:
    return store.log_in(accounts.customer(role))  # through the login form, every time


@then("the customer is logged in")
def logged_in(store: Store, login: LoginOutcome) -> None:
    assert login.logged_in, f"the login was refused: {login.error!r}"
    assert store.is_logged_in(), "the products page does not open after the login"


@then("the customer is not logged in")
def not_logged_in(store: Store, login: LoginOutcome) -> None:
    assert not login.logged_in, "the login was accepted"
    assert not store.is_logged_in(), "the products page opens although the login was refused"


@then(parsed('the login error says "{error:Quoted}"'))
def login_error(login: LoginOutcome, error: str) -> None:
    assert login.error == error, f"login error is {login.error!r}, expected {error!r}"


@when("they log out")
def log_out(store: Store) -> None:
    store.log_out()


@then("the customer is logged out")
def logged_out(store: Store) -> None:
    assert not store.is_logged_in(), "the products page still opens after logging out"


@when("a visitor goes straight to the products page without logging in", target_fixture="refusal")
def visit_logged_out(store: Store) -> str:
    return store.visit_products_logged_out()


@then("the visitor is asked to log in first")
def asked_to_log_in(store: Store, refusal: str) -> None:
    assert "when you are logged in" in refusal, f"expected the login page to explain, it says {refusal!r}"
    assert not store.is_logged_in()
