"""Repaired counterparts of the order-dependent demo (Phase C).

Cause of the flake: a module-level Bookstore mutated by two tests that each
assumed stock A started at 5. Repair: the shared `shop` fixture builds a
fresh Bookstore per test (see tests/conftest.py). Assertions still check
status, remaining stock, quantity, and the brief oracle total — not weakened.
"""
from tests.oracle import spec_order_total


def test_isolated_place_two_leaves_three(shop):
    """ST-P-OK on a fresh shop: qty 2 from A=5 leaves 3, independent of sibling order."""
    total = shop.place("OD-1", "A", 2, 2000)
    assert shop.stock["A"] == 3
    assert shop.orders["OD-1"]["status"] == "PLACED"
    assert shop.orders["OD-1"]["quantity"] == 2
    assert total == spec_order_total(4000, False, False, False)
    assert shop.orders["OD-1"]["total"] == total


def test_isolated_exact_stock_from_five(shop):
    """REQ-INV-EQ on a fresh shop: qty 5 from A=5 is permitted even if a sibling also places."""
    total = shop.place("OD-2", "A", 5, 2000)
    assert shop.stock["A"] == 0
    assert shop.orders["OD-2"]["status"] == "PLACED"
    assert shop.orders["OD-2"]["quantity"] == 5
    assert total == spec_order_total(10000, False, False, False)
    assert shop.orders["OD-2"]["total"] == total
