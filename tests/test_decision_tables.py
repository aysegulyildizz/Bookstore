"""Complete and reduced decision tables for discount and shipping.

Each case carries the full-table rule id (DT-D-Fn / DT-S-Fn) and the reduced
rule it collapses into (DT-D-Rn / DT-S-Rn). Negative subtotals are separate
(DT-D-NEG / DT-S-NEG): flags are don't-care once the subtotal is invalid.

See week1-test-design.md for the tables and reduction justification.
"""
import pytest

from bookstore.pricing import discount_rate, shipping_fee


# Full discount table (threshold subtotal >= 10000, flags premium & coupon).
# On-point 10000 for True; off-point 9999 for False — BVA of the threshold.
DISCOUNT_FULL = [
    # id, subtotal, premium, coupon, expected_rate, reduced_rule
    pytest.param(10000, True, True, 15, 'DT-D-R1', id='DT-D-F1'),
    pytest.param(10000, True, False, 15, 'DT-D-R1', id='DT-D-F2'),
    pytest.param(10000, False, True, 5, 'DT-D-R3', id='DT-D-F3'),
    pytest.param(10000, False, False, 0, 'DT-D-R4', id='DT-D-F4'),
    pytest.param(9999, True, True, 10, 'DT-D-R2', id='DT-D-F5'),
    pytest.param(9999, True, False, 10, 'DT-D-R2', id='DT-D-F6'),
    pytest.param(9999, False, True, 5, 'DT-D-R3', id='DT-D-F7'),
    pytest.param(9999, False, False, 0, 'DT-D-R4', id='DT-D-F8'),
]


@pytest.mark.parametrize('subtotal,premium,coupon,expected,reduced', DISCOUNT_FULL)
def test_discount_full_decision_table(subtotal, premium, coupon, expected, reduced):
    """DT-D-Fn / REQ-P-DISC: full discount decision table (maps to reduced)."""
    assert reduced.startswith('DT-D-R')
    assert discount_rate(subtotal, premium, coupon) == expected


# Reduced discount representatives: one row per collapsed rule, with a
# don't-care flag set to the opposite of the paired full-table on-point where
# that still distinguishes the rule.
DISCOUNT_REDUCED = [
    pytest.param(10000, True, False, 15, id='DT-D-R1'),  # coupon DC
    pytest.param(9999, True, True, 10, id='DT-D-R2'),    # coupon DC
    pytest.param(5000, False, True, 5, id='DT-D-R3'),    # threshold DC (interior)
    pytest.param(20000, False, False, 0, id='DT-D-R4'),  # threshold DC (interior)
]


@pytest.mark.parametrize('subtotal,premium,coupon,expected', DISCOUNT_REDUCED)
def test_discount_reduced_decision_table(subtotal, premium, coupon, expected):
    """DT-D-Rn / REQ-P-DISC: reduced discount table (don't-care collapsed)."""
    assert discount_rate(subtotal, premium, coupon) == expected


@pytest.mark.parametrize('premium', [False, True])
@pytest.mark.parametrize('coupon', [False, True])
def test_DT_D_NEG_negative_subtotal_dont_care_flags(premium, coupon):
    """DT-D-NEG / REQ-P-NEG: negative subtotal is ValueError; flags are DC."""
    with pytest.raises(ValueError):
        discount_rate(-1, premium, coupon)


# Full shipping table (threshold subtotal >= 15000, flags premium & express).
SHIPPING_FULL = [
    pytest.param(15000, True, True, 0, 'DT-S-R1', id='DT-S-F1'),
    pytest.param(15000, True, False, 0, 'DT-S-R1', id='DT-S-F2'),
    pytest.param(15000, False, True, 0, 'DT-S-R1', id='DT-S-F3'),
    pytest.param(15000, False, False, 0, 'DT-S-R1', id='DT-S-F4'),
    pytest.param(14999, True, True, 500, 'DT-S-R2', id='DT-S-F5'),
    pytest.param(14999, True, False, 500, 'DT-S-R2', id='DT-S-F6'),
    pytest.param(14999, False, True, 1500, 'DT-S-R3', id='DT-S-F7'),
    pytest.param(14999, False, False, 1000, 'DT-S-R4', id='DT-S-F8'),
]


@pytest.mark.parametrize('subtotal,premium,express,expected,reduced', SHIPPING_FULL)
def test_shipping_full_decision_table(subtotal, premium, express, expected, reduced):
    """DT-S-Fn / REQ-P-SHIP: full shipping decision table (maps to reduced)."""
    assert reduced.startswith('DT-S-R')
    assert shipping_fee(subtotal, premium, express) == expected


SHIPPING_REDUCED = [
    pytest.param(15000, False, True, 0, id='DT-S-R1'),   # flags DC
    pytest.param(5000, True, True, 500, id='DT-S-R2'),   # express DC
    pytest.param(5000, False, True, 1500, id='DT-S-R3'),
    pytest.param(5000, False, False, 1000, id='DT-S-R4'),
]


@pytest.mark.parametrize('subtotal,premium,express,expected', SHIPPING_REDUCED)
def test_shipping_reduced_decision_table(subtotal, premium, express, expected):
    """DT-S-Rn / REQ-P-SHIP: reduced shipping table (don't-care collapsed)."""
    assert shipping_fee(subtotal, premium, express) == expected


@pytest.mark.parametrize('premium', [False, True])
@pytest.mark.parametrize('express', [False, True])
def test_DT_S_NEG_negative_subtotal_dont_care_flags(premium, express):
    """DT-S-NEG / REQ-P-NEG: negative subtotal is ValueError; flags are DC."""
    with pytest.raises(ValueError):
        shipping_fee(-1, premium, express)
