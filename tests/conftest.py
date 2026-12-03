import pytest

from bookstore.orders import Bookstore


@pytest.fixture
def make_shop():
    def _make(stock=None):
        if stock is None:
            stock = {'A': 5, 'B': 10, 'C': 0}
        return Bookstore(stock)

    return _make


@pytest.fixture
def shop(make_shop):
    """Fresh bookstore for every test (no shared mutable state)."""
    return make_shop()
