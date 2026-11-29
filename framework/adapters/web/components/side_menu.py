"""Side menu (the burger button): All Items, About, Logout, Reset App State."""

from __future__ import annotations

import re
from types import MappingProxyType

from playwright.sync_api import Locator, Page, expect

SITE_ROOT = re.compile(r"^https?://[^/]+/?$")  # the login page


class SideMenu:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.open_button = page.locator(self._open_button)
        self.close_button = page.locator(self._close_button)
        self.panel = page.locator(self._panel)

    def open(self) -> None:
        """Open the menu and wait until its links can be clicked (it slides in)."""
        self.open_button.click()
        expect(self.panel).to_have_attribute("aria-hidden", "false")

    def close(self) -> None:
        self.close_button.click()
        expect(self.panel).to_have_attribute("aria-hidden", "true")

    def link(self, name: str) -> Locator:
        """One menu link by its visible name, e.g. "Reset App State"."""
        return self.panel.locator(self._link.format(test_id=self._link_ids[name]))

    def link_target(self, name: str) -> str:
        """Where a link leads, read from the menu without following it."""
        self.open()
        return self.link(name).get_attribute("href") or ""

    def log_out(self) -> None:
        self.open()
        self.link("Logout").click()
        self.page.wait_for_url(SITE_ROOT)

    def reset_app_state(self) -> None:
        self.open()
        self.link("Reset App State").click()
        self.close()

    # --- Locators -------------------------------------------------------------
    _open_button = "#react-burger-menu-btn"
    _close_button = "#react-burger-cross-btn"
    _panel = ".bm-menu-wrap"
    _link = "[data-test='{test_id}']"
    _link_ids = MappingProxyType(
        {
            "All Items": "inventory-sidebar-link",
            "About": "about-sidebar-link",
            "Logout": "logout-sidebar-link",
            "Reset App State": "reset-sidebar-link",
        }
    )
