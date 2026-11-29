"""Login page: the site root. Every other page needs a logged-in customer."""

from __future__ import annotations

from playwright.sync_api import Page, expect

from framework.adapters.web.pages.base import BasePage
from framework.domain import Credentials, LoginOutcome


class LoginPage(BasePage):
    PATH = "/"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.username = self.find(self._username)
        self.password = self.find(self._password)
        self.login_button = self.find(self._login_button)
        self.error = self.find(self._error)

    def open(self) -> LoginPage:
        return self.open_path(self.PATH)

    def wait_until_loaded(self) -> None:
        expect(self.login_button).to_be_visible()

    def fill_credentials(self, credentials: Credentials) -> None:
        self.username.fill(credentials.username)
        self.password.fill(credentials.password)

    def log_in(self, credentials: Credentials) -> LoginOutcome:
        """Submit the form; wait for either the products page or an error, and say which."""
        self.fill_credentials(credentials)
        self.login_button.click()
        expect(self.error.or_(self.header.title)).to_be_visible()
        if self.error.is_visible():
            return LoginOutcome(logged_in=False, error=self.error_text())
        self.page.wait_for_url("**/inventory.html")
        return LoginOutcome(logged_in=True)

    def error_text(self) -> str:
        """The red message above the button, e.g. "Epic sadface: Username is required"."""
        expect(self.error).to_be_visible()
        return self.error.inner_text().strip()

    def is_shown(self) -> bool:
        return self.login_button.is_visible()

    # --- Locators -------------------------------------------------------------
    _username = "[data-test='username']"
    _password = "[data-test='password']"
    _login_button = "[data-test='login-button']"
    _error = "[data-test='error']"
