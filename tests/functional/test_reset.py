from __future__ import annotations

import pytest


pytestmark = pytest.mark.functional


def test_reset_restores_initial_account_state(
    clean_account,
    an_instrument,
    initial_cash,
):
    created = clean_account.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "BUY",
            "type": "MARKET",
            "quantity": 6,
        }
    )

    assert created.status_code == 201, created.text

    portfolio_before_reset = clean_account.get_portfolio()

    assert portfolio_before_reset.status_code == 200, (
        portfolio_before_reset.text
    )
    assert portfolio_before_reset.json()["holdings"]

    reset = clean_account.reset()

    assert reset.status_code == 200, reset.text

    portfolio_response = clean_account.get_portfolio()
    orders_response = clean_account.get_orders()

    assert portfolio_response.status_code == 200, portfolio_response.text
    assert orders_response.status_code == 200, orders_response.text

    portfolio = portfolio_response.json()

    assert portfolio["cash"] == pytest.approx(initial_cash)
    assert portfolio["holdings"] == []
    assert orders_response.json() == []
