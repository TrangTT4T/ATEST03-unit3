"""Network control helpers: isolate tests from third parties, simulate failures.

Observed on Swag Labs (2026-11-29): besides its own files, a page sends error telemetry
to backtrace.io and loads fonts from Google. Telemetry is answered with an empty 204
(aborting it can make scripts retry); fonts stay, they are part of what the customer
sees. Silenced requests are counted, so a report can show what the test did not depend on.
"""

from __future__ import annotations

import re
from collections import Counter
from urllib.parse import urlsplit

from playwright.sync_api import BrowserContext, Page, Route

THIRD_PARTY = re.compile(r"backtrace\.io")


def silence_third_parties(target: BrowserContext | Page) -> Counter[str]:
    """Answer telemetry with an empty 204. Returns a live count per host."""
    silenced: Counter[str] = Counter()

    def answer(route: Route) -> None:
        silenced[urlsplit(route.request.url).netloc] += 1
        route.fulfill(status=204, body="")

    target.route(THIRD_PARTY, answer)
    return silenced


def simulate_failure(target: BrowserContext | Page, url: str, status: int | None = 500) -> None:
    """Make matching requests fail: with an HTTP ``status``, or (``status=None``) like a broken network."""

    def fail(route: Route) -> None:
        if status is None:
            route.abort()
        else:
            route.fulfill(status=status, body="")

    target.route(url, fail)
