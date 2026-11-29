"""Domain model: the shop's concepts as immutable, typed values.

Steps and assertions work with these objects, never with raw HTML text or
JSON dictionaries. Every adapter (fake, web, later mobile) returns them.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any

from framework.errors import DataUnavailableError

_CENT = Decimal("0.01")
_SYMBOLS = {"GBP": "£", "USD": "$", "EUR": "€"}
DEFAULT_CURRENCY = "USD"  # Swag Labs (web) and My Demo App (mobile) both price in US dollars


@dataclass(frozen=True, order=True)
class Money:
    """An exact amount of money. Never use float for money."""

    amount: Decimal
    currency: str = DEFAULT_CURRENCY

    def __post_init__(self) -> None:
        object.__setattr__(self, "amount", Decimal(self.amount).quantize(_CENT))

    @classmethod
    def parse(cls, text: str, currency: str = DEFAULT_CURRENCY) -> Money:
        """'$1,055.00' or 'Item total: $29.99' -> Money(1055.00) / Money(29.99)."""
        digits = re.sub(r"[^\d.]", "", text)
        if not digits:
            raise ValueError(f"no amount found in {text!r}")
        return cls(Decimal(digits), currency)

    @classmethod
    def zero(cls, currency: str = DEFAULT_CURRENCY) -> Money:
        return cls(Decimal(0), currency)

    def __add__(self, other: Money) -> Money:
        self._same_currency(other)
        return Money(self.amount + other.amount, self.currency)

    def __mul__(self, quantity: int) -> Money:
        return Money(self.amount * quantity, self.currency)

    __rmul__ = __mul__

    def percent(self, rate: Decimal | int) -> Money:
        """``rate`` percent of this amount, rounded to the cent: $37.98 .percent(8) -> $3.04."""
        return Money(self.amount * rate / 100, self.currency)

    def _same_currency(self, other: Money) -> None:
        if other.currency != self.currency:
            raise ValueError(f"cannot combine {self.currency} and {other.currency}")

    def __str__(self) -> str:
        symbol = _SYMBOLS.get(self.currency)
        return f"{symbol}{self.amount}" if symbol else f"{self.amount} {self.currency}"


@dataclass(frozen=True)
class Variant:
    id: int
    title: str
    price: Money
    available: bool


@dataclass(frozen=True)
class CatalogueItem:
    name: str
    handle: str
    variants: tuple[Variant, ...]
    description: str = ""

    @property
    def available(self) -> bool:
        return any(v.available for v in self.variants)

    @property
    def price(self) -> Money:
        return self.variants[0].price

    def variant(self, title: str) -> Variant:
        for variant in self.variants:
            if variant.title == title:
                return variant
        raise DataUnavailableError(
            f"{self.name!r} has no variant {title!r}; it has: {[v.title for v in self.variants]}"
        )

    def first_available_variant(self) -> Variant:
        for variant in self.variants:
            if variant.available:
                return variant
        raise DataUnavailableError(f"{self.name!r} has no available variant")


class Catalogue:
    """The products a shop should show: the oracle the pages are checked against.

    Swag Labs has no product API, so its catalogue is a recorded snapshot
    (tests/data/catalogue_snapshot.json); the app's comes from its source code.
    """

    def __init__(self, items: Iterable[CatalogueItem], currency: str = DEFAULT_CURRENCY) -> None:
        self.currency = currency  # every price in this catalogue uses it
        self._by_name = {item.name: item for item in items}
        self._by_variant_id = {v.id: item for item in self._by_name.values() for v in item.variants}

    @classmethod
    def from_products_json(cls, data: Mapping[str, Any]) -> Catalogue:
        """A snapshot: {"currency", "products": [{"title", "handle", "description", "variants": [...]}]}."""
        currency = str(data.get("currency", DEFAULT_CURRENCY))
        items = (
            CatalogueItem(
                name=p["title"],
                handle=p["handle"],
                variants=tuple(
                    Variant(v["id"], v["title"], Money(Decimal(v["price"]), currency), bool(v["available"]))
                    for v in p["variants"]
                ),
                description=str(p.get("description", "")),
            )
            for p in data["products"]
        )
        return cls(items, currency=currency)

    def by_name(self, name: str) -> CatalogueItem:
        try:
            return self._by_name[name]
        except KeyError:
            raise DataUnavailableError(
                f"no product named {name!r}; the store has: {sorted(self._by_name)}"
            ) from None

    def by_variant_id(self, variant_id: int) -> CatalogueItem:
        """The product one of whose variants has this id (Swag Labs' cart stores product ids)."""
        try:
            return self._by_variant_id[variant_id]
        except KeyError:
            raise DataUnavailableError(f"no product with id {variant_id!r}") from None

    def sold_out(self) -> list[CatalogueItem]:
        return [item for item in self._by_name.values() if not item.available]

    def names(self) -> list[str]:
        return sorted(self._by_name)


@dataclass(frozen=True)
class Product:
    """What a visitor sees on a product page."""

    name: str
    price: Money
    available: bool
    description: str = ""


@dataclass(frozen=True)
class CartLine:
    name: str
    variant: str
    quantity: int
    line_total: Money


@dataclass(frozen=True)
class Cart:
    """An immutable snapshot of the cart at one moment."""

    lines: tuple[CartLine, ...]
    total: Money

    @classmethod
    def empty(cls, currency: str = DEFAULT_CURRENCY) -> Cart:
        return cls((), Money.zero(currency))

    @property
    def item_count(self) -> int:
        return sum(line.quantity for line in self.lines)

    def quantity_of(self, name: str) -> int:
        """Total quantity of one product across all its variants."""
        return sum(line.quantity for line in self.lines if line.name == name)

    def quantities(self) -> dict[str, int]:
        result: dict[str, int] = {}
        for line in self.lines:
            result[line.name] = result.get(line.name, 0) + line.quantity
        return result

    def describe(self) -> str:
        """Human-readable summary for assertion messages."""
        if not self.lines:
            return "empty cart"
        items = ", ".join(f"{l.quantity} x {l.name} ({l.variant})" for l in self.lines)
        return f"{items}; total {self.total}"


@dataclass(frozen=True)
class ProductCard:
    """One tile in the product list."""

    name: str
    price: Money
    description: str = ""


class SortOrder(Enum):
    """The sort options of the product list, by their visible label; each knows its own oracle."""

    NAME_A_TO_Z = "Name (A to Z)"
    NAME_Z_TO_A = "Name (Z to A)"
    PRICE_LOW_TO_HIGH = "Price (low to high)"
    PRICE_HIGH_TO_LOW = "Price (high to low)"

    @classmethod
    def from_label(cls, label: str) -> SortOrder:
        for order in cls:
            if order.value == label:
                return order
        raise DataUnavailableError(f"no sort order {label!r}; the shop has: {[o.value for o in cls]}")

    @property
    def by_price(self) -> bool:
        return self in {SortOrder.PRICE_LOW_TO_HIGH, SortOrder.PRICE_HIGH_TO_LOW}

    @property
    def descending(self) -> bool:
        return self in {SortOrder.NAME_Z_TO_A, SortOrder.PRICE_HIGH_TO_LOW}

    def keys(self, cards: Iterable[ProductCard]) -> list[str] | list[Money]:
        """What this order sorts by, card by card: prices compared, not names (two share a price)."""
        if self.by_price:
            return [card.price for card in cards]
        return [card.name for card in cards]

    def expected_keys(self, cards: Iterable[ProductCard]) -> list[str] | list[Money]:
        """The keys of ``cards`` in this order: the oracle for the sorted list."""
        if self.by_price:
            return sorted((card.price for card in cards), reverse=self.descending)
        return sorted((card.name for card in cards), reverse=self.descending)


@dataclass(frozen=True)
class OrderSummary:
    """The checkout overview: lines, item total, tax added on top, total."""

    lines: tuple[CartLine, ...]
    subtotal: Money
    tax: Money
    total: Money

    def quantities(self) -> dict[str, int]:
        return Cart(self.lines, self.subtotal).quantities()


@dataclass(frozen=True)
class Customer:
    """The details the checkout form asks for."""

    first_name: str
    last_name: str
    postal_code: str


@dataclass(frozen=True)
class Credentials:
    """A login. The password never appears in a repr, a log line, or an assertion message."""

    username: str
    password: str = field(repr=False)


@dataclass(frozen=True)
class LoginOutcome:
    """What the login form did: logged the customer in, or showed ``error``."""

    logged_in: bool
    error: str = ""
