"""Equivalence partitions and BVA for quantity, unit price, SKU, stock, order id.

Invalid orders must raise ValueError and leave inventory and the orders map
unchanged. Exact available stock is a valid order (REQ-INV-EQ).
"""
import pytest

from tests.helpers import snapshot
from tests.oracle import spec_order_total


def test_BVA_Q_0_zero_quantity_rejected(shop):
    """BVA-Q-0 / EP-Q-N / REQ-INV-Q: quantity 0 is invalid; no mutation."""
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place('O1', 'A', 0, 2000)
    assert snapshot(shop) == before


def test_BVA_Q_N1_negative_quantity_rejected(shop):
    """BVA-Q-N1 / EP-Q-N / REQ-INV-Q: quantity -1 is invalid; no mutation."""
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place('O1', 'A', -1, 2000)
    assert snapshot(shop) == before


def test_BVA_Q_1_minimum_positive_quantity(shop):
    """BVA-Q-1 / EP-Q-P / REQ-INV-Q: quantity 1 is valid; stock decreases by 1."""
    total = shop.place('O1', 'A', 1, 2000)
    assert shop.stock['A'] == 4
    assert shop.orders['O1']['status'] == 'PLACED'
    assert shop.orders['O1']['quantity'] == 1
    assert total == spec_order_total(1 * 2000, False, False, False)
    assert shop.orders['O1']['total'] == total


def test_BVA_Q_stock_minus_one(shop):
    """BVA-Q-4 / EP-Q-P: quantity = stock-1 is valid (stock A=5 -> 4)."""
    shop.place('O1', 'A', 4, 2000)
    assert shop.stock['A'] == 1
    assert shop.orders['O1']['status'] == 'PLACED'


def test_BVA_Q_EQ_exact_stock_permitted(shop):
    """BVA-Q-EQ / EP-Q-EQ / REQ-INV-EQ: ordering exactly available stock is permitted."""
    total = shop.place('O1', 'A', 5, 2000)
    assert shop.stock['A'] == 0
    assert shop.orders['O1']['status'] == 'PLACED'
    assert shop.orders['O1']['quantity'] == 5
    assert shop.orders['O1']['sku'] == 'A'
    assert total == spec_order_total(5 * 2000, False, False, False)


def test_BVA_Q_stock_plus_one_insufficient(shop):
    """BVA-Q-6 / EP-Q-O / REQ-INV-STOCK: quantity = stock+1 raises ValueError; no mutation."""
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place('O1', 'A', 6, 2000)
    assert snapshot(shop) == before


def test_EP_STK_0_existing_sku_with_zero_stock(shop):
    """EP-STK-0 / REQ-INV-STOCK: SKU C has stock 0; any positive qty is insufficient."""
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place('O1', 'C', 1, 2000)
    assert snapshot(shop) == before


def test_EP_SKU_M_unknown_sku_rejected(shop):
    """EP-SKU-M / REQ-INV-SKU: missing SKU raises ValueError; no mutation."""
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place('O1', 'Z', 1, 2000)
    assert snapshot(shop) == before


def test_BVA_UP_0_zero_unit_price_rejected(shop):
    """BVA-UP-0 / EP-UP-N / REQ-INV-UP: unit_price 0 is invalid; no mutation."""
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place('O1', 'A', 1, 0)
    assert snapshot(shop) == before


def test_BVA_UP_N1_negative_unit_price_rejected(shop):
    """BVA-UP-N1 / EP-UP-N / REQ-INV-UP: unit_price -1 is invalid; no mutation."""
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place('O1', 'A', 1, -1)
    assert snapshot(shop) == before


def test_BVA_UP_1_minimum_positive_unit_price(shop):
    """BVA-UP-1 / EP-UP-P / REQ-INV-UP: unit_price 1 is valid."""
    total = shop.place('O1', 'A', 1, 1)
    assert shop.stock['A'] == 4
    assert total == spec_order_total(1, False, False, False)
    assert shop.orders['O1']['total'] == total


def test_EP_OID_D_duplicate_order_id_rejected(shop):
    """EP-OID-D / REQ-INV-ID: duplicate order ID raises ValueError; stock/orders unchanged after first."""
    shop.place('O1', 'A', 1, 2000)
    after_first = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place('O1', 'A', 1, 2000)
    assert snapshot(shop) == after_first


def test_EP_OID_U_unique_ids_are_independent(shop):
    """EP-OID-U / REQ-INV-ID: distinct order IDs both succeed; stock decreases by both quantities."""
    shop.place('O1', 'A', 1, 2000)
    shop.place('O2', 'A', 2, 2000)
    assert shop.stock['A'] == 2
    assert set(shop.orders) == {'O1', 'O2'}
    assert shop.orders['O1']['status'] == 'PLACED'
    assert shop.orders['O2']['status'] == 'PLACED'


def test_EP_SKU_E_skus_have_independent_stock(shop):
    """EP-SKU-E / REQ-INV-SKU: placing on A does not change B."""
    shop.place('O1', 'A', 2, 2000)
    assert shop.stock['A'] == 3
    assert shop.stock['B'] == 10
    assert shop.stock['C'] == 0


def test_place_stores_spec_total_with_flags(shop):
    """REQ-INV-TOTAL / REQ-P-TOTAL: stored total matches spec oracle including flags."""
    total = shop.place('O1', 'B', 2, 6000, premium=True, coupon=True, express=True)
    # subtotal 12000: premium 15%, shipping 500 (below 15000, premium beats express)
    assert total == spec_order_total(12000, True, True, True)
    assert shop.orders['O1']['total'] == total
    assert shop.orders['O1']['status'] == 'PLACED'


def test_place_exact_stock_one_item(make_shop):
    """BVA-Q-EQ / REQ-INV-EQ: stock=1, quantity=1 is permitted and leaves stock 0."""
    shop = make_shop({'A': 1})
    shop.place('O1', 'A', 1, 2000)
    assert shop.stock['A'] == 0
    assert shop.orders['O1']['status'] == 'PLACED'


def test_invalid_combination_quantity_ok_unknown_sku(shop):
    """EP-SKU-M: unknown SKU is invalid even when quantity and price are otherwise valid."""
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place('O1', 'missing', 2, 2000)
    assert snapshot(shop) == before
