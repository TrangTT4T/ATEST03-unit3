"""``Shop``: one entry point to every page object, for BDD adapters and plain Playwright tests.

    def test_the_list_shows_six_products(shop: Shop) -> None:
        assert len(shop.inventory().open().products()) == 6

Each method returns a fresh page object bound to the same browser page;
nothing is opened until you call its ``open...`` method.
"""

from __future__ import annotations

from playwright.sync_api import Page

from framework.adapters.web.cart_storage import CartStorage
from framework.adapters.web.pages import (
    CartPage,
    CheckoutCompletePage,
    CheckoutInformationPage,
    CheckoutOverviewPage,
    InventoryPage,
    LoginPage,
    ProductPage,
)
from framework.adapters.web.session import SessionCache
from framework.domain import Catalogue, Credentials
from framework.errors import DataUnavailableError


class Shop:
    def __init__(self, page: Page, catalogue: Catalogue) -> None:
        self.page = page
        self.catalogue = catalogue
        self.storage = CartStorage(page, catalogue)  # the cart as the shop stores it; fast set-up

    def start_session(self, credentials: Credentials, sessions: SessionCache) -> None:
        """Be logged in on the products page: the saved session when it is fresh, else the form."""
        if sessions.restore(credentials.username, self.page.context):
            if self.inventory().visit():
                return
            sessions.forget(credentials.username)  # not accepted any more: log in again
        outcome = self.login().open().log_in(credentials)
        if not outcome.logged_in:
            raise DataUnavailableError(f"set-up login as {credentials.username!r} refused: {outcome.error}")
        sessions.remember(credentials.username, self.page.context)

    def login(self) -> LoginPage:
        return LoginPage(self.page)

    def inventory(self) -> InventoryPage:
        return InventoryPage(self.page)

    def product(self) -> ProductPage:
        return ProductPage(self.page)

    def open_product(self, name: str) -> ProductPage:
        return ProductPage(self.page).open_for(self.catalogue.by_name(name))

    def cart(self) -> CartPage:
        return CartPage(self.page, self.catalogue)

    def checkout_information(self) -> CheckoutInformationPage:
        return CheckoutInformationPage(self.page)

    def checkout_overview(self) -> CheckoutOverviewPage:
        return CheckoutOverviewPage(self.page, self.catalogue)

    def checkout_complete(self) -> CheckoutCompletePage:
        return CheckoutCompletePage(self.page)
