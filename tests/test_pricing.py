"""Equivalence partitions and BVA for pricing (discount, shipping, order total).

Traceability IDs map to /cursor/stores/self/docs/week1-test-design.md.
Oracle: student brief section 4, encoded in tests/oracle.py — not bookstore/*.py.
"""
import pytest

from bookstore.pricing import discount_rate, order_total, shipping_fee
from tests.oracle import spec_discount_rate, spec_order_total, spec_shipping_fee


# --- Invalid / valid subtotal (EP-SUB, BVA-SUB) ---

@pytest.mark.parametrize(
    'subtotal',
    [-1, -100, -15000],
    ids=['BVA-SUB-N1', 'EP-SUB-N-100', 'EP-SUB-N-15000'],
)
@pytest.mark.parametrize(
    'premium,coupon',
    [(False, False), (True, False), (False, True), (True, True)],
    ids=['std', 'premium', 'coupon', 'both'],
)
def test_EP_SUB_N_discount_rejects_negative(subtotal, premium, coupon):
    """EP-SUB-N / REQ-P-NEG: negative subtotal raises ValueError for any flags."""
    with pytest.raises(ValueError):
        discount_rate(subtotal, premium, coupon)


@pytest.mark.parametrize(
    'subtotal',
    [-1, -100, -15000],
    ids=['BVA-SUB-N1', 'EP-SUB-N-100', 'EP-SUB-N-15000'],
)
@pytest.mark.parametrize(
    'premium,express',
    [(False, False), (True, False), (False, True), (True, True)],
    ids=['std', 'premium', 'express', 'both'],
)
def test_EP_SUB_N_shipping_rejects_negative(subtotal, premium, express):
    """EP-SUB-N / REQ-P-NEG: negative subtotal raises ValueError for any flags."""
    with pytest.raises(ValueError):
        shipping_fee(subtotal, premium, express)


@pytest.mark.parametrize('subtotal', [-1, -100])
def test_EP_SUB_N_order_total_rejects_negative(subtotal):
    """EP-SUB-N / REQ-P-NEG: order_total raises ValueError for negative subtotal."""
    with pytest.raises(ValueError):
        order_total(subtotal, False, False, False)


def test_BVA_SUB_0_zero_is_valid_subtotal():
    """BVA-SUB-0 / REQ-P-ZERO: zero is a valid subtotal (no discount, paid shipping)."""
    assert discount_rate(0, False, False) == 0
    assert shipping_fee(0, False, False) == 1000
    assert order_total(0, False, False, False) == 1000


def test_BVA_SUB_1_smallest_positive_subtotal():
    """BVA-SUB-1 / EP-SUB-L: subtotal 1 is valid; 10% of 1 floors to 0."""
    assert discount_rate(1, True, False) == 10
    assert order_total(1, True, False, False) == spec_order_total(1, True, False, False)


# --- Premium discount threshold 10_000 (BVA-SUB-9999/10000/10001) ---

def test_BVA_SUB_9999_premium_ten_percent():
    """BVA-SUB-9999 / REQ-P-PREM: just below 10000 -> 10% for premium."""
    assert discount_rate(9999, True, False) == 10
    assert discount_rate(9999, True, True) == 10


def test_BVA_SUB_10000_premium_fifteen_percent():
    """BVA-SUB-10000 / REQ-P-PREM: at least 10000 -> 15% for premium.

    On-point of the closed lower bound. Coupon must not stack.
    """
    assert discount_rate(10000, True, False) == 15
    assert discount_rate(10000, True, True) == 15
    assert order_total(10000, True, False, False) == spec_order_total(
        10000, True, False, False
    )


def test_BVA_SUB_10001_premium_fifteen_percent():
    """BVA-SUB-10001 / REQ-P-PREM: just above 10000 -> 15% for premium."""
    assert discount_rate(10001, True, False) == 15
    assert order_total(10001, True, False, False) == spec_order_total(
        10001, True, False, False
    )


# --- Shipping threshold 15_000 ---

def test_BVA_SUB_14999_shipping_still_charged():
    """BVA-SUB-14999 / REQ-P-SHIP: just below 15000 is not free."""
    assert shipping_fee(14999, False, False) == 1000
    assert shipping_fee(14999, True, False) == 500
    assert shipping_fee(14999, False, True) == 1500
    assert shipping_fee(14999, True, True) == 500


def test_BVA_SUB_15000_shipping_free():
    """BVA-SUB-15000 / REQ-P-SHIP: at least 15000 -> free, flags do not matter."""
    assert shipping_fee(15000, False, False) == 0
    assert shipping_fee(15000, True, False) == 0
    assert shipping_fee(15000, False, True) == 0
    assert shipping_fee(15000, True, True) == 0


def test_BVA_SUB_15001_shipping_free():
    """BVA-SUB-15001 / REQ-P-SHIP: just above 15000 -> free."""
    assert shipping_fee(15001, False, False) == 0


# --- Discount amount is floored; shipping uses original subtotal ---

@pytest.mark.parametrize(
    'subtotal,premium,coupon',
    [
        (1, True, False),      # 10% of 1 -> 0
        (19, True, False),     # 10% of 19 -> 1
        (99, False, True),     # 5% of 99 -> 4
        (10001, True, False),  # 15% of 10001 -> 1500
    ],
    ids=['OT-FLOOR-1', 'OT-FLOOR-19', 'OT-FLOOR-99', 'OT-FLOOR-10001'],
)
def test_OT_FLOOR_discount_rounded_down(subtotal, premium, coupon):
    """OT-FLOOR / REQ-P-FLOOR: discount amount uses integer division (floor)."""
    rate = spec_discount_rate(subtotal, premium, coupon)
    expected_discount = subtotal * rate // 100
    actual_total = order_total(subtotal, premium, coupon, False)
    expected_total = spec_order_total(subtotal, premium, coupon, False)
    assert actual_total == expected_total
    assert expected_discount == subtotal * rate // 100


def test_OT_SHIP_ORIG_shipping_uses_original_subtotal():
    """OT-SHIP-ORIG / REQ-P-SHIP-ORIG: free-shipping check uses original subtotal.

    15000 premium: after 15% discount the remaining 12750 would not qualify
    if shipping were computed on the discounted amount.
    """
    assert order_total(15000, True, False, False) == spec_order_total(
        15000, True, False, False
    )
    assert spec_order_total(15000, True, False, False) == 15000 - 2250 + 0


def test_OT_COMPOSITION_matches_spec_formula():
    """OT-COMP / REQ-P-TOTAL: total = subtotal - floor(subtotal*rate/100) + shipping."""
    cases = [
        (5000, False, False, False),
        (5000, False, True, False),
        (5000, False, False, True),
        (12000, True, False, False),
        (12000, True, True, True),
        (20000, False, True, True),
    ]
    for subtotal, premium, coupon, express in cases:
        assert order_total(subtotal, premium, coupon, express) == spec_order_total(
            subtotal, premium, coupon, express
        )


def test_EP_SUB_interior_points_match_spec():
    """EP-SUB-L/M/H interior representatives against the spec oracle."""
    assert discount_rate(5000, False, False) == spec_discount_rate(5000, False, False)
    assert discount_rate(12000, True, False) == spec_discount_rate(12000, True, False)
    assert shipping_fee(20000, False, True) == spec_shipping_fee(20000, False, True)
    assert shipping_fee(5000, True, True) == spec_shipping_fee(5000, True, True)
    assert shipping_fee(5000, False, False) == spec_shipping_fee(5000, False, False)
