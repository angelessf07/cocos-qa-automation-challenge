from __future__ import annotations

import pytest

from api.api_client import ApiClient
from utils.lookups import find_order

pytestmark = pytest.mark.non_functional


def test_portfolio_and_orders_are_isolated_by_candidate_id(
    clean_account, settings, an_instrument, initial_cash
):
    buy = clean_account.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "BUY",
            "type": "MARKET",
            "quantity": 4,
        }
    )
    assert buy.status_code == 201, buy.text
    order_id = buy.json()["id"]

    other = ApiClient(
        settings.with_overrides(candidate_id=f"{settings.candidate_id}-other")
    )
    reset = other.reset()
    assert reset.status_code == 200, reset.text

    other_portfolio = other.get_portfolio().json()
    assert other_portfolio["cash"] == pytest.approx(initial_cash)
    assert other_portfolio["holdings"] == []
    assert other.get_orders().json() == []

    ours = clean_account.get_portfolio().json()
    our_orders = clean_account.get_orders().json()

    assert ours["holdings"], "la cuenta propia debería conservar la compra"
    find_order(our_orders, order_id)
