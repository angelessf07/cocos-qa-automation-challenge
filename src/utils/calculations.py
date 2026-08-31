"""
Cálculos documentados en el challenge.

El valor de mercado de una posición es quantity * last_price.
El nocional de una orden es quantity * price (MARKET usa last_price).
"""


def order_notional(quantity: float, price: float) -> float:
    return quantity * price


def market_value(quantity: float, last_price: float) -> float:
    return quantity * last_price
