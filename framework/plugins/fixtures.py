"""pytest plugin: options, settings, catalogue, and the ``store`` fixture."""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from dotenv import load_dotenv
from playwright.sync_api import BrowserContext, Page, expect

from framework.accounts import Accounts
from framework.adapters.fake import DEFAULT_SNAPSHOT, FakeStore
from framework.adapters.mobile.store import MobileStore
from framework.adapters.web.diagnostics import BrowserDiagnostics
from framework.adapters.web.session import SessionCache
from framework.adapters.web.shop import Shop
from framework.adapters.web.store import WebStore
from framework.config import Settings, add_options
from framework.domain import Catalogue
from framework.errors import DataUnavailableError
from framework.plugins.trace_steps import remember_page
from framework.ports import Store

ROOT = Path(__file__).resolve().parents[2]


def pytest_addoption(parser: pytest.Parser) -> None:
    add_options(parser)


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args: dict[str, Any]) -> dict[str, Any]:
    """Defaults for every browser context (extends pytest-playwright's own).

    The shop prices in US dollars: pinning locale and time zone makes dates, number formats,
    and Accept-Language identical on every machine and in CI.
    Override per test with ``@pytest.mark.browser_context_args(...)``.
    """
    return {**browser_context_args, "locale": "en-US", "timezone_id": "America/New_York"}


def configure_page(page: Page, settings: Settings) -> Page:
    """One place for browser-page defaults: every action and navigation waits up to --ui-timeout."""
    page.set_default_timeout(settings.ui_timeout_ms)
    return page


@pytest.fixture(scope="session", autouse=True)
def _expect_timeout(settings: Settings) -> None:
    """``expect(...)`` has its own default (5 s), separate from the page's: align it with --ui-timeout.

    Without this, page objects' "loaded" checks would ignore --ui-timeout and fail after 5 s on a
    slow environment while every click still waited the configured time.
    """
    expect.set_options(timeout=settings.ui_timeout_ms)


@pytest.fixture(scope="session")
def settings(pytestconfig: pytest.Config) -> Settings:
    return Settings.from_pytest(pytestconfig)


@pytest.fixture(scope="session")
def catalogue_snapshot() -> Catalogue:
    """The recorded Swag Labs catalogue: what the shop should show (it has no product API)."""
    return Catalogue.from_products_json(json.loads(DEFAULT_SNAPSHOT.read_text(encoding="utf-8")))


@pytest.fixture(scope="session")
def live_catalogue(catalogue_snapshot: Catalogue) -> Catalogue:
    """The catalogue the live checks compare the pages with: the recorded snapshot."""
    return catalogue_snapshot


@pytest.fixture(scope="session")
def accounts(settings: Settings) -> Accounts:
    """Customer logins by role. Live: the demo accounts from .env (git ignores it); offline: made up."""
    if settings.store == "fake":
        return Accounts.stand_ins()
    load_dotenv(ROOT / ".env")
    try:
        return Accounts.from_environment(os.environ)
    except DataUnavailableError as error:
        pytest.skip(f"no Swag Labs accounts: {error}")


@pytest.fixture(scope="session")
def session_cache() -> SessionCache:
    """Saved logins of this worker: the form once per account, then its cookie (10-minute session)."""
    return SessionCache()


@pytest.fixture
def store(request: pytest.FixtureRequest, settings: Settings) -> Iterator[Store]:
    """The Store adapter for this scenario. A new one (and a new cart) every time."""
    mobile_scenario = request.node.get_closest_marker("mobile") is not None
    if settings.store == "fake":
        if mobile_scenario:
            yield FakeStore.for_mobile()
        else:
            yield FakeStore.from_snapshot(accounts=request.getfixturevalue("accounts"))
        return
    if settings.store == "mobile":
        driver = request.getfixturevalue("mobile_app")
        yield MobileStore(driver, request.getfixturevalue("mobile_catalogue"), settings.ui_timeout_ms / 1000)
        return

    page = configure_page(request.getfixturevalue("page"), settings)  # fresh browser context per test
    diagnostics = BrowserDiagnostics(settings.base_url)
    diagnostics.attach(page)
    remember_page(request.node, page)  # each Gherkin step becomes a group in the trace
    yield WebStore(
        page,
        request.getfixturevalue("live_catalogue"),
        diagnostics,
        request.getfixturevalue("session_cache"),
    )
    # No clean-up request: the browser context (and its cart) is discarded by pytest-playwright.


@pytest.fixture
def visitor_shop(page: Page, live_catalogue: Catalogue, settings: Settings) -> Shop:
    """Every page object for a visitor who has not logged in (login page tests)."""
    return Shop(configure_page(page, settings), live_catalogue)


@pytest.fixture
def shop(visitor_shop: Shop, accounts: Accounts, session_cache: SessionCache) -> Shop:
    """Every page object, logged in as the standard customer, for plain Playwright tests (Unit 2):
    ``shop.inventory().open()``."""
    visitor_shop.start_session(accounts.customer("standard"), session_cache)
    return visitor_shop


@pytest.fixture
def new_shop(
    new_context: Callable[..., BrowserContext],
    live_catalogue: Catalogue,
    settings: Settings,
    accounts: Accounts,
    session_cache: SessionCache,
) -> Callable[..., Shop]:
    """Factory: a new, isolated, logged-in shopper (own browser context, own cart) per call.

    ``alice, bob = new_shop(), new_shop()``; context options pass through, e.g.
    ``new_shop(storage_state=path)``. pytest-playwright closes every context afterwards.
    """

    def make(**context_args: Any) -> Shop:
        shopper = Shop(configure_page(new_context(**context_args).new_page(), settings), live_catalogue)
        shopper.start_session(accounts.customer("standard"), session_cache)
        return shopper

    return make
