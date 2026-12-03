"""State-transition tests for the order lifecycle, including invalid transitions.

States: (no order) --place--> PLACED --ship--> SHIPPED
                              PLACED --cancel--> CANCELLED
SHIPPED and CANCELLED are terminal. Unknown IDs raise KeyError.
"""
import pytest

from tests.helpers import snapshot
from tests.oracle import spec_order_total


def test_ST_P_OK_place_enters_placed(shop):
    """ST-P-OK / REQ-LC-PLACE: valid place -> PLACED, stock decreased, total stored."""
    before_stock = shop.stock['A']
    total = shop.place('O1', 'A', 2, 2000)
    assert shop.orders['O1']['status'] == 'PLACED'
    assert shop.stock['A'] == before_stock - 2
    assert shop.orders['O1']['total'] == total == spec_order_total(4000, False, False, False)


def test_ST_SH_OK_placed_to_shipped_stock_unchanged(shop):
    """ST-SH-OK / REQ-LC-SHIP: PLACED --ship--> SHIPPED; stock does not change."""
    shop.place('O1', 'A', 2, 2000)
    stock_after_place = snapshot(shop)['stock']
    shop.ship('O1')
    assert shop.orders['O1']['status'] == 'SHIPPED'
    assert shop.stock == stock_after_place


def test_ST_CA_OK_placed_to_cancelled_restores_stock_once(shop):
    """ST-CA-OK / REQ-LC-CANCEL: PLACED --cancel--> CANCELLED; reserved stock restored once."""
    initial = shop.stock['A']
    shop.place('O1', 'A', 2, 2000)
    assert shop.stock['A'] == initial - 2
    shop.cancel('O1')
    assert shop.orders['O1']['status'] == 'CANCELLED'
    assert shop.stock['A'] == initial


def test_ST_SH_SH_shipped_cannot_ship_again(shop):
    """ST-SH-SH / REQ-LC-TERM: SHIPPED --ship--> ValueError; state and stock unchanged."""
    shop.place('O1', 'A', 2, 2000)
    shop.ship('O1')
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.ship('O1')
    assert snapshot(shop) == before
    assert shop.orders['O1']['status'] == 'SHIPPED'


def test_ST_SH_CA_shipped_cannot_cancel(shop):
    """ST-SH-CA / REQ-LC-TERM: SHIPPED --cancel--> ValueError; no stock restore.

    SHIPPED is terminal. Cancellation must not restore stock or change status.
    """
    shop.place('O1', 'A', 2, 2000)
    shop.ship('O1')
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.cancel('O1')
    assert snapshot(shop) == before
    assert shop.orders['O1']['status'] == 'SHIPPED'


def test_ST_CA_SH_cancelled_cannot_ship(shop):
    """ST-CA-SH / REQ-LC-TERM: CANCELLED --ship--> ValueError; stock stays restored-once."""
    initial_a = shop.stock['A']
    shop.place('O1', 'A', 2, 2000)
    shop.cancel('O1')
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.ship('O1')
    assert snapshot(shop) == before
    assert shop.orders['O1']['status'] == 'CANCELLED'
    assert shop.stock['A'] == initial_a


def test_ST_CA_CA_cancelled_cannot_cancel_again(shop):
    """ST-CA-CA / REQ-LC-TERM / REQ-LC-ONCE: second cancel raises ValueError; stock not restored twice."""
    initial_a = shop.stock['A']
    shop.place('O1', 'A', 2, 2000)
    shop.cancel('O1')
    assert shop.stock['A'] == initial_a
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.cancel('O1')
    assert snapshot(shop) == before
    assert shop.stock['A'] == initial_a
    assert shop.orders['O1']['status'] == 'CANCELLED'


def test_ST_UNK_SH_unknown_order_ship_keyerror(shop):
    """ST-UNK-SH / REQ-LC-UNK: shipping an unknown order ID raises KeyError; no mutation."""
    before = snapshot(shop)
    with pytest.raises(KeyError):
        shop.ship('missing')
    assert snapshot(shop) == before


def test_ST_UNK_CA_unknown_order_cancel_keyerror(shop):
    """ST-UNK-CA / REQ-LC-UNK: cancelling an unknown order ID raises KeyError; no mutation."""
    before = snapshot(shop)
    with pytest.raises(KeyError):
        shop.cancel('missing')
    assert snapshot(shop) == before


def test_ST_P_DUP_place_does_not_replace_existing(shop):
    """ST-P-DUP / REQ-INV-ID: place with an existing ID is ValueError; first order untouched."""
    shop.place('O1', 'A', 2, 2000)
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place('O1', 'B', 1, 2000)
    assert snapshot(shop) == before
    assert shop.orders['O1']['sku'] == 'A'


def test_ST_TWO_ORDERS_independent_lifecycles(shop):
    """ST-IND / REQ-LC-PLACE: one order may ship while another remains PLACED."""
    shop.place('O1', 'A', 1, 2000)
    shop.place('O2', 'B', 2, 2000)
    shop.ship('O1')
    assert shop.orders['O1']['status'] == 'SHIPPED'
    assert shop.orders['O2']['status'] == 'PLACED'
    shop.cancel('O2')
    assert shop.orders['O2']['status'] == 'CANCELLED'
    assert shop.orders['O1']['status'] == 'SHIPPED'


def test_ST_P_INV_invalid_place_creates_no_order(shop):
    """ST-P-INV / REQ-INV-NOMUT: invalid place does not create an order or change stock."""
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place('O1', 'A', 0, 2000)
    assert snapshot(shop) == before
    assert 'O1' not in shop.orders
