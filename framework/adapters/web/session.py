"""Log in once, then reuse the session: Swag Labs keeps the login in a cookie.

The cookie ``session-username`` lasts 10 minutes. The first set-up login of an account
goes through the login form; the cookies it leaves are kept here (one cache per test
worker) and put into the next scenarios' new browser contexts, renewed after 9 minutes.
The login scenarios themselves always use the form.
"""

from __future__ import annotations

import time
from typing import Any

from playwright.sync_api import BrowserContext

MAX_AGE_SECONDS = 540


class SessionCache:
    def __init__(self) -> None:
        self._saved: dict[str, tuple[float, list[Any]]] = {}  # username -> (saved at, cookies)
        self.form_logins = 0
        self.reused = 0

    def remember(self, username: str, context: BrowserContext) -> None:
        self._saved[username] = (time.monotonic(), list(context.cookies()))
        self.form_logins += 1

    def restore(self, username: str, context: BrowserContext) -> bool:
        """Put the saved cookies of ``username`` into ``context``; False when none are fresh."""
        saved = self._saved.get(username)
        if saved is None or time.monotonic() - saved[0] > MAX_AGE_SECONDS:
            return False
        context.add_cookies(saved[1])
        self.reused += 1
        return True

    def forget(self, username: str) -> None:
        self._saved.pop(username, None)
