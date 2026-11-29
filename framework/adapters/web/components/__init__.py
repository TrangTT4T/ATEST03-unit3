"""Components: parts that appear on many pages. Page objects are built from them."""

from framework.adapters.web.components.cart_rows import CartRows
from framework.adapters.web.components.header import Header
from framework.adapters.web.components.product_grid import ProductGrid
from framework.adapters.web.components.side_menu import SideMenu

__all__ = ["CartRows", "Header", "ProductGrid", "SideMenu"]
