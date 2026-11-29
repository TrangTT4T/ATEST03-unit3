"""Catalogue steps: the product list, product pages, sorting."""

from pytest_bdd import then, when

from framework.domain import Product, ProductCard, SortOrder
from framework.ports import Store
from framework.step_types import parsed


@when("the visitor browses the catalogue", target_fixture="listing")
def browse_catalogue(store: Store) -> list[ProductCard]:
    return store.catalogue_listing()


@when(parsed('the visitor sorts the catalogue by "{label:Quoted}"'), target_fixture="sorted_listing")
def sort_catalogue(store: Store, label: str) -> tuple[SortOrder, list[ProductCard]]:
    order = SortOrder.from_label(label)  # a typo fails with the labels the shop has
    return order, store.sort_catalogue(order)


@then("the products are listed in that order")
def listed_in_order(store: Store, sorted_listing: tuple[SortOrder, list[ProductCard]]) -> None:
    order, cards = sorted_listing
    assert sorted(card.name for card in cards) == store.catalogue_data().names(), "products missing"
    shown, expected = order.keys(cards), order.expected_keys(store.catalogue_listing())
    assert shown == expected, f"{order.value}: shown {shown}, expected {expected}"


@then(parsed('the product page shows the name "{name:Quoted}"'))
def shows_name(product: Product, name: str) -> None:
    assert product.name == name


@then("the product page price matches the catalogue price")
def price_matches_catalogue(store: Store, product: Product) -> None:
    expected = store.catalogue_price(product.name)
    assert product.price == expected, f"page shows {product.price}, catalogue says {expected}"


@then("the product page description matches the catalogue description")
def description_matches_catalogue(store: Store, product: Product) -> None:
    expected = store.catalogue_data().by_name(product.name).description
    assert product.description == expected, f"page shows {product.description!r}, catalogue says {expected!r}"


@then("every product in the store is listed with its catalogue price")
def every_product_listed(store: Store, listing: list[ProductCard]) -> None:
    catalogue = store.catalogue_data()
    shown = {card.name: card.price for card in listing}
    expected = {name: catalogue.by_name(name).price for name in catalogue.names()}
    assert shown == expected, f"products page {shown} vs catalogue {expected}"
