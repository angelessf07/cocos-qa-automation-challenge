"""
Estado de órdenes LIMIT.
No espera a que el mercado resuelva PENDING -> FILLED/REJECTED.
Solo vuelve a leer si dos GETs seguidos no coinciden (carrera entre endpoints).
"""

from __future__ import annotations

from typing import Any, Mapping

from api.api_client import ApiClient
from utils.lookups import find_order


def read_order_and_portfolio(
    api_client: ApiClient, order_id: int
) -> tuple[Mapping[str, Any], Mapping[str, Any]]:
    order, portfolio = _read_pair(api_client, order_id)
    later_order, later_portfolio = _read_pair(api_client, order_id)

    if later_order.get("status") != order.get("status"):
        return later_order, later_portfolio
    if later_portfolio != portfolio:
        return later_order, later_portfolio
    return order, portfolio


def _read_pair(
    api_client: ApiClient, order_id: int
) -> tuple[Mapping[str, Any], Mapping[str, Any]]:
    order = find_order(api_client.get_orders().json(), order_id)
    portfolio = api_client.get_portfolio().json()
    return order, portfolio
