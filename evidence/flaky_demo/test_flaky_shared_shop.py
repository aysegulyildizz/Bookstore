"""Intentionally order-dependent tests — DEMO ONLY, not in the final suite.

A single module-level Bookstore is shared. Each test assumes stock A starts
at 5 (the fixture default). Whichever test runs second sees leftover stock
and fails REQ-INV-EQ / ST-P-OK assertions.

Collected only when this file is passed explicitly to pytest. It lives under
evidence/ so the default suite (testpaths = tests) never picks it up.
"""
from bookstore.orders import Bookstore

SHARED_SHOP = Bookstore({"A": 5, "B": 10, "C": 0})


def test_order_dep_place_two_leaves_three():
    """Assumes A=5. Fails if the sibling already consumed stock."""
    SHARED_SHOP.place("OD-1", "A", 2, 2000)
    assert SHARED_SHOP.stock["A"] == 3
    assert SHARED_SHOP.orders["OD-1"]["status"] == "PLACED"


def test_order_dep_exact_stock_from_five():
    """Assumes A=5 (REQ-INV-EQ). Fails if the sibling ran first."""
    SHARED_SHOP.place("OD-2", "A", 5, 2000)
    assert SHARED_SHOP.stock["A"] == 0
    assert SHARED_SHOP.orders["OD-2"]["status"] == "PLACED"
    assert SHARED_SHOP.orders["OD-2"]["quantity"] == 5
