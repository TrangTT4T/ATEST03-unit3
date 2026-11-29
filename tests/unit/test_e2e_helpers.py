import pytest

from framework.adapters.web.network import THIRD_PARTY
from framework.requirements_marks import covers

SHOP = "https://www.saucedemo.com"


@pytest.mark.parametrize(
    "url",
    [
        "https://submit.backtrace.io/UNIVERSE/token/json",
        "https://events.backtrace.io/api/summed-events/submit",
    ],
)
def test_third_party_traffic_is_recognised(url: str) -> None:
    assert THIRD_PARTY.search(url)


@pytest.mark.parametrize(
    "url",
    [
        f"{SHOP}/",
        f"{SHOP}/inventory.html",
        f"{SHOP}/static/js/main.js",
        f"{SHOP}/static/media/sauce-backpack-1200x1500.jpg",
        "https://fonts.googleapis.com/css?family=DM+Mono",
    ],
)
def test_the_shops_own_requests_and_fonts_are_never_silenced(url: str) -> None:
    assert not THIRD_PARTY.search(url)


def test_covers_adds_one_marker_per_requirement() -> None:
    @covers("REQ-03", "REQ-04")
    def test_example() -> None: ...

    assert sorted(mark.name for mark in test_example.pytestmark) == ["REQ-03", "REQ-04"]  # type: ignore[attr-defined]
