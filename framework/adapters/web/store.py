"""Store adapter for Swag Labs (https://www.saucedemo.com), driven by Playwright.

``WebStore`` only orchestrates: page objects (through ``Shop``) own selectors
and waits, ``CartStorage`` owns the shop's data layer. It also keeps two
cross-layer guarantees:

* set-up goes through the fastest reliable layer (a saved session, the cart in
  localStorage), checks through the layer the requirement is about (the pages);
* every cart read is checked against the cart the shop stores and the header
  badge, so a page that renders the wrong products or prices fails with
  ``CartInconsistencyError``.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping

from playwright.sync_api import Page

from framework.adapters.web.diagnostics import BrowserDiagnostics
from framework.adapters.web.pages import BasePage, CartPage, CheckoutOverviewPage, ProductPage
from framework.adapters.web.session import SessionCache
from framework.adapters.web.shop import Shop
from framework.domain import (
    Cart,
    Catalogue,
    Credentials,
    LoginOutcome,
    Money,
    OrderSummary,
    Product,
    ProductCard,
    SortOrder,
)
from framework.errors import CartInconsistencyError, NotSupportedOnPlatformError
from framework.testdata import new_customer

log = logging.getLogger("shop.web")

MISSING_PATH = "/this-page-does-not-exist"


class WebStore:
    def __init__(
        self, page: Page, catalogue: Catalogue, diagnostics: BrowserDiagnostics, sessions: SessionCache
    ) -> None:
        self.page = page
        self.catalogue = catalogue
        self.diagnostics = diagnostics
        self.sessions = sessions
        self.shop = Shop(page, catalogue)
        self._product_page: ProductPage | None = None
        self._open_product: str | None = None
        self._checkout_step: str | None = None  # None, "information" or "overview"
        self._cart: Cart | None = None  # cached snapshot; None = must re-read

    # --- session ---------------------------------------------------------
    def log_in(self, credentials: Credentials) -> LoginOutcome:
        log.info("log in through the form as %r", credentials.username)
        self._leave_page()
        return self.shop.login().open().log_in(credentials)

    def start_session(self, credentials: Credentials) -> None:
        log.info("start a session as %r", credentials.username)
        self._leave_page()
        self.shop.start_session(credentials, self.sessions)

    def log_out(self) -> None:
        log.info("log out through the side menu")
        self._leave_page()
        BasePage(self.page).menu.log_out()

    def is_logged_in(self) -> bool:
        self._leave_page()
        return self.shop.inventory().visit()

    def visit_products_logged_out(self) -> str:
        self._leave_page()
        self.page.context.clear_cookies()
        if self.shop.inventory().visit():
            return ""  # the page opened without a login: no error to show, the step fails on it
        return self.shop.login().error_text()

    # --- catalogue -------------------------------------------------------
    def open_product(self, name: str) -> Product:
        log.info("open product %r", name)
        self._leave_page()
        self._product_page = self.shop.open_product(name)
        self._open_product = name
        return self._product_page.read()

    def _on_product_page(self, name: str) -> ProductPage:
        if self._open_product != name or self._product_page is None:
            self.open_product(name)
        if self._product_page is None:
            raise RuntimeError(f"open_product({name!r}) did not leave a product page open")
        return self._product_page

    def catalogue_price(self, name: str) -> Money:
        return self.catalogue.by_name(name).price

    def catalogue_data(self) -> Catalogue:
        return self.catalogue

    def catalogue_listing(self) -> list[ProductCard]:
        log.info("read the products page")
        self._leave_page()
        return self.shop.inventory().open().products()

    def sort_catalogue(self, order: SortOrder) -> list[ProductCard]:
        log.info("sort the products by %r", order.value)
        self._leave_page()
        page = self.shop.inventory().open()
        page.sort_by(order)
        return page.products()

    # --- cart ------------------------------------------------------------
    def add(self, name: str, quantity: int = 1) -> None:
        self._one_of_each({name: quantity})
        log.info("add %r through the product page", name)
        self._on_product_page(name).add_to_cart()
        self._cart = None

    def prefill(self, items: Mapping[str, int]) -> None:
        self._one_of_each(items)
        log.info("prefill the cart through localStorage: %s", sorted(items))
        if not self.page.url.startswith("http"):
            self.shop.login().open()  # localStorage belongs to the site: be on one of its pages
        in_cart = [line.name for line in self.shop.storage.cart().lines]
        self.shop.storage.fill([*in_cart, *(name for name in items if name not in in_cart)])
        self._leave_page()
        self.page.reload()
        self._cart = None

    def set_quantity(self, name: str, quantity: int) -> None:
        raise NotSupportedOnPlatformError(f"Swag Labs has no quantity field (asked {quantity} x {name!r})")

    def remove(self, name: str) -> None:
        log.info("remove %r on the cart page", name)
        self._open_cart_page().remove(name)
        self._cart = None

    def cart(self) -> Cart:
        if self._cart is None:
            page = self._open_cart_page()
            ui_cart = page.read()
            self._check_consistent(ui_cart, self.shop.storage.cart(), page.header_count())
            self._cart = ui_cart
        return self._cart

    # --- checkout --------------------------------------------------------
    def go_to_checkout(self) -> str:
        log.info("proceed to checkout")
        self._open_cart_page().check_out()
        information = self.shop.checkout_information()
        information.wait_until_loaded()
        self._checkout_step = "information"
        return information.page_title()

    def checkout_summary(self) -> OrderSummary:
        return self._on_overview().order_summary()

    def complete_order(self) -> str:
        log.info("finish the order")
        self._on_overview().finish()
        self._leave_page()
        self._cart = None
        return self.shop.checkout_complete().confirmation_text()

    def _on_overview(self) -> CheckoutOverviewPage:
        if self._checkout_step != "overview":
            if self._checkout_step != "information":
                self.go_to_checkout()
            information = self.shop.checkout_information()
            information.fill(new_customer())  # made up for every run
            information.continue_to_overview()
            self._checkout_step = "overview"
        return self.shop.checkout_overview()

    # --- side menu and addresses -----------------------------------------
    def reset_app_state(self) -> None:
        log.info("Reset App State through the side menu")
        self._leave_page()
        BasePage(self.page).menu.reset_app_state()
        self._cart = None

    def menu_link_target(self, link: str) -> str:
        menu = BasePage(self.page).menu
        target = menu.link_target(link)
        menu.close()
        return target

    def open_missing_page(self) -> int | None:
        self._leave_page()
        return BasePage(self.page).open_path(MISSING_PATH).last_status

    # --- internals -------------------------------------------------------
    def _open_cart_page(self) -> CartPage:
        self._leave_page()
        return self.shop.cart().open()

    def _leave_page(self) -> None:
        self._product_page = None
        self._open_product = None
        self._checkout_step = None

    @staticmethod
    def _one_of_each(items: Mapping[str, int]) -> None:
        many = {name: quantity for name, quantity in items.items() if quantity != 1}
        if many:
            raise NotSupportedOnPlatformError(
                f"Swag Labs holds exactly one of each product, asked for {many}"
            )

    @staticmethod
    def _check_consistent(ui: Cart, data: Cart, header_count: int) -> None:
        problems = []
        if ui.quantities() != data.quantities():
            problems.append(f"products: page {ui.quantities()} vs stored cart {data.quantities()}")
        if ui.total != data.total:
            problems.append(f"total: page {ui.total} vs catalogue prices {data.total}")
        if header_count != data.item_count:
            problems.append(f"cart badge {header_count} vs stored cart item_count {data.item_count}")
        if problems:
            raise CartInconsistencyError("cart page disagrees with the stored cart: " + "; ".join(problems))
