from __future__ import annotations

from typing import Any, Mapping


def find_order(orders: list[Mapping[str, Any]], order_id: int) -> Mapping[str, Any]:
    for order in orders:
        if order.get("id") == order_id:
            return order
    raise AssertionError(f"No se encontró la orden {order_id} en el historial")


def find_holding(
    holdings: list[Mapping[str, Any]], ticker: str
) -> Mapping[str, Any]:
    for holding in holdings:
        if holding.get("ticker") == ticker:
            return holding
    raise AssertionError(f"No se encontró la tenencia {ticker} en el portafolio")
