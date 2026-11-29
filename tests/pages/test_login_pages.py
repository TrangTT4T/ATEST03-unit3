"""Login page, logout, the login rule for shop pages, and unknown addresses."""

import pytest
from playwright.sync_api import expect

from framework.accounts import Accounts
from framework.adapters.web.pages import BasePage
from framework.adapters.web.shop import Shop

pytestmark = pytest.mark.web


def test_login_form_logs_in(visitor_shop: Shop, accounts: Accounts) -> None:
    outcome = visitor_shop.login().open().log_in(accounts.customer("standard"))
    assert outcome.logged_in, outcome.error
    visitor_shop.inventory().wait_until_loaded()


@pytest.mark.parametrize(
    ("role", "error"),
    [
        ("locked out", "Epic sadface: Sorry, this user has been locked out."),
        ("unknown", "Epic sadface: Username and password do not match any user in this service"),
        ("no username", "Epic sadface: Username is required"),
        ("no password", "Epic sadface: Password is required"),
    ],
)
def test_login_page_explains_a_refused_login(
    visitor_shop: Shop, accounts: Accounts, role: str, error: str
) -> None:
    page = visitor_shop.login().open()
    outcome = page.log_in(accounts.customer(role))
    assert outcome.logged_in is False
    expect(page.error).to_have_text(error)


def test_visitor_who_is_not_logged_in_is_sent_to_the_login_page(visitor_shop: Shop) -> None:
    assert visitor_shop.inventory().visit() is False
    expect(visitor_shop.login().error).to_contain_text("when you are logged in")


def test_logout_returns_to_the_login_page(shop: Shop) -> None:
    shop.inventory().open().menu.log_out()
    shop.login().wait_until_loaded()
    assert shop.inventory().visit() is False


def test_unknown_address_answers_not_found(visitor_shop: Shop) -> None:
    assert BasePage(visitor_shop.page).open_path("/this-page-does-not-exist").last_status == 404
