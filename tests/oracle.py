"""Test oracle taken from the student brief, not from bookstore/*.py.

Authoritative rules (integer cents):
- Negative subtotal -> ValueError; zero is valid.
- Premium: 15% if subtotal >= 10000, else 10%. Non-premium: 5% with coupon, else 0%.
- Premium and coupon do not stack.
- Shipping: 0 if subtotal >= 15000; else premium 500, non-premium express 1500, else 1000.
- Discount amount is floored to whole cents. Shipping uses the original subtotal.
- Order total = subtotal - discount + shipping.
"""


def spec_discount_rate(subtotal, premium, coupon):
    if subtotal < 0:
        raise ValueError('negative subtotal')
    if premium:
        return 15 if subtotal >= 10000 else 10
    return 5 if coupon else 0


def spec_shipping_fee(subtotal, premium, express):
    if subtotal < 0:
        raise ValueError('negative subtotal')
    if subtotal >= 15000:
        return 0
    if premium:
        return 500
    if express:
        return 1500
    return 1000


def spec_order_total(subtotal, premium, coupon, express):
    rate = spec_discount_rate(subtotal, premium, coupon)
    discount = subtotal * rate // 100
    return subtotal - discount + spec_shipping_fee(subtotal, premium, express)
