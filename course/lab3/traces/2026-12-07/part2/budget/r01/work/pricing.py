"""Order pricing for the shop.

Orders of $100 or more get 10% off. Smaller orders pay full price.
"""


def discount(total: float) -> float:
    """The price to charge for an order of `total` dollars."""
    if total >= 100:
        return total * 0.9
    return total
