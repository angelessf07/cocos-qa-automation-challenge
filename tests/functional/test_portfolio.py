from __future__ import annotations

import pytest

from utils.calculations import order_notional
from utils.limit_orders import read_order_and_portfolio
from utils.lookups import find_holding


pytestmark = pytest.mark.functional


def test_new_account_has_documented_initial_cash_and_no_holdings(
    clean_account,
    initial_cash,
):
    response = clean_account.get_portfolio()

    assert response.status_code == 200, response.text

    portfolio = response.json()

    assert portfolio["cash"] == pytest.approx(initial_cash)
    assert portfolio["holdings"] == []


def test_market_buy_decreases_cash_by_quantity_times_last_price(
    clean_account,
    an_instrument,
    initial_cash,
):
    quantity = 4
    last_price = an_instrument["last_price"]

    response = clean_account.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "BUY",
            "type": "MARKET",
            "quantity": quantity,
        }
    )

    assert response.status_code == 201, response.text

    portfolio_response = clean_account.get_portfolio()
    assert portfolio_response.status_code == 200, portfolio_response.text

    portfolio = portfolio_response.json()

    expected_cash = initial_cash - order_notional(
        quantity,
        last_price,
    )

    assert portfolio["cash"] == pytest.approx(expected_cash)


def test_market_buy_creates_holding_at_last_price(
    clean_account,
    an_instrument,
):
    quantity = 3

    response = clean_account.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "BUY",
            "type": "MARKET",
            "quantity": quantity,
        }
    )

    assert response.status_code == 201, response.text

    portfolio_response = clean_account.get_portfolio()
    assert portfolio_response.status_code == 200, portfolio_response.text

    holdings = portfolio_response.json()["holdings"]

    holding = find_holding(
        holdings,
        an_instrument["ticker"],
    )

    assert holding["quantity"] == quantity
    assert holding["avg_cost_price"] == pytest.approx(
        an_instrument["last_price"]
    )
    assert holding["last_price"] == pytest.approx(
        an_instrument["last_price"]
    )


def test_repeated_market_buy_aggregates_quantity(
    clean_account,
    an_instrument,
):
    first_qty = 2
    second_qty = 3

    for quantity in (first_qty, second_qty):
        response = clean_account.create_order(
            {
                "instrument_id": an_instrument["id"],
                "side": "BUY",
                "type": "MARKET",
                "quantity": quantity,
            }
        )

        assert response.status_code == 201, response.text

    portfolio_response = clean_account.get_portfolio()
    assert portfolio_response.status_code == 200, portfolio_response.text

    holdings = portfolio_response.json()["holdings"]

    holding = find_holding(
        holdings,
        an_instrument["ticker"],
    )

    matching_holdings = [
        item
        for item in holdings
        if item["ticker"] == an_instrument["ticker"]
    ]

    assert len(matching_holdings) == 1
    assert holding["quantity"] == first_qty + second_qty


def test_market_sell_increases_cash_and_reduces_quantity(
    clean_account,
    an_instrument,
    initial_cash,
):
    buy_qty = 8
    sell_qty = 3
    last_price = an_instrument["last_price"]

    buy = clean_account.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "BUY",
            "type": "MARKET",
            "quantity": buy_qty,
        }
    )

    assert buy.status_code == 201, buy.text

    sell = clean_account.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "SELL",
            "type": "MARKET",
            "quantity": sell_qty,
        }
    )

    assert sell.status_code == 201, sell.text

    portfolio_response = clean_account.get_portfolio()
    assert portfolio_response.status_code == 200, portfolio_response.text

    portfolio = portfolio_response.json()

    expected_quantity = buy_qty - sell_qty
    expected_cash = initial_cash - order_notional(
        expected_quantity,
        last_price,
    )

    assert portfolio["cash"] == pytest.approx(expected_cash)

    holding = find_holding(
        portfolio["holdings"],
        an_instrument["ticker"],
    )

    assert holding["quantity"] == expected_quantity

def test_pending_limit_buy_reserves_cash(
    clean_account,
    an_instrument,
    initial_cash,
):
    quantity = 5
    limit_price = round(
        an_instrument["last_price"] * 0.5,
        2,
    )

    created = clean_account.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "BUY",
            "type": "LIMIT",
            "quantity": quantity,
            "price": limit_price,
        }
    )

    assert created.status_code == 201, created.text
    assert created.json()["status"] == "PENDING"

    order_id = created.json()["id"]
    reserved_cash = order_notional(
        quantity,
        limit_price,
    )

    order, portfolio = read_order_and_portfolio(
        clean_account,
        order_id,
    )

    if (
        order["status"] == "PENDING"
        and portfolio["cash"] == pytest.approx(initial_cash)
    ):
        order, portfolio = read_order_and_portfolio(
            clean_account,
            order_id,
        )

    if order["status"] == "PENDING":
        assert portfolio["cash"] == pytest.approx(
            initial_cash - reserved_cash
        )

    elif order["status"] == "REJECTED":
        assert portfolio["cash"] == pytest.approx(
            initial_cash
        )

    elif order["status"] == "FILLED":
        assert portfolio["cash"] < initial_cash

    else:
        pytest.fail(
            f"status inesperado: {order['status']}"
        )


def test_pending_limit_sell_reserves_shares(
    clean_account,
    an_instrument,
):
    buy_qty = 7
    reserved_qty = 4

    buy = clean_account.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "BUY",
            "type": "MARKET",
            "quantity": buy_qty,
        }
    )

    assert buy.status_code == 201, buy.text

    limit_price = round(
        an_instrument["last_price"] * 10,
        2,
    )

    created = clean_account.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "SELL",
            "type": "LIMIT",
            "quantity": reserved_qty,
            "price": limit_price,
        }
    )

    assert created.status_code == 201, created.text
    assert created.json()["status"] == "PENDING"

    order, portfolio = read_order_and_portfolio(
        clean_account,
        created.json()["id"],
    )

    holdings = portfolio["holdings"]
    available = next(
        (
            item["quantity"]
            for item in holdings
            if item["ticker"] == an_instrument["ticker"]
        ),
        0,
    )

    if order["status"] == "PENDING" and available == buy_qty:
        order, portfolio = read_order_and_portfolio(
            clean_account,
            created.json()["id"],
        )
        holdings = portfolio["holdings"]

    if order["status"] == "PENDING":
        holding = find_holding(
            holdings,
            an_instrument["ticker"],
        )

        assert holding["quantity"] == (
            buy_qty - reserved_qty
        )

        blocked_sell = clean_account.create_order(
            {
                "instrument_id": an_instrument["id"],
                "side": "SELL",
                "type": "MARKET",
                "quantity": buy_qty - reserved_qty + 1,
            }
        )

        assert blocked_sell.status_code == 400, blocked_sell.text

    elif order["status"] == "REJECTED":
        holding = find_holding(
            holdings,
            an_instrument["ticker"],
        )

        assert holding["quantity"] == buy_qty

    elif order["status"] == "FILLED":
        remaining = buy_qty - reserved_qty

        if remaining:
            holding = find_holding(
                holdings,
                an_instrument["ticker"],
            )
            assert holding["quantity"] == remaining
        else:
            assert holdings == []

    else:
        pytest.fail(
            f"status inesperado: {order['status']}"
        )
