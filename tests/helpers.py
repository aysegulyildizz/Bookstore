import copy


def snapshot(shop):
    return {
        'stock': dict(shop.stock),
        'orders': {oid: copy.deepcopy(order) for oid, order in shop.orders.items()},
    }
