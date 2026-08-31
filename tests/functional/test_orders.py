from __future__ import annotations

import pytest

from utils.lookups import find_order


pytestmark = pytest.mark.functional


def test_market_buy_fills_immediately_at_last_price(
    clean_account,
    an_instrument,
):
    quantity = 2

    response = clean_account.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "BUY",
            "type": "MARKET",
            "quantity": quantity,
        }
    )

    assert response.status_code == 201, response.text

    body = response.json()

    assert body["status"] == "FILLED"
    assert body["price"] == pytest.approx(an_instrument["last_price"])
    assert body["quantity"] == quantity
    assert body["side"] == "BUY"
    assert body["type"] == "MARKET"


def test_market_sell_fills_immediately_at_last_price(
    clean_account,
    an_instrument,
):
    buy = clean_account.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "BUY",
            "type": "MARKET",
            "quantity": 5,
        }
    )

    assert buy.status_code == 201, buy.text

    response = clean_account.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "SELL",
            "type": "MARKET",
            "quantity": 2,
        }
    )

    assert response.status_code == 201, response.text

    body = response.json()

    assert body["status"] == "FILLED"
    assert body["price"] == pytest.approx(an_instrument["last_price"])


def test_limit_order_is_created_as_pending(
    clean_account,
    an_instrument,
):
    response = clean_account.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "BUY",
            "type": "LIMIT",
            "quantity": 1,
            "price": round(an_instrument["last_price"] * 0.5, 2),
        }
    )

    assert response.status_code == 201, response.text
    assert response.json()["status"] == "PENDING"


def test_filled_order_appears_in_history(
    clean_account,
    an_instrument,
):
    created_response = clean_account.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "BUY",
            "type": "MARKET",
            "quantity": 1,
        }
    )

    assert created_response.status_code == 201, created_response.text

    created = created_response.json()

    history_response = clean_account.get_orders()

    assert history_response.status_code == 200, history_response.text

    stored = find_order(
        history_response.json(),
        created["id"],
    )

    assert stored["status"] == "FILLED"
    assert stored["instrument_id"] == an_instrument["id"]


@pytest.mark.parametrize(
    "quantity",
    [
        0,
        -1,
        1.5,
    ],
    ids=[
        "zero",
        "negative",
        "fractional",
    ],
)
def test_quantity_must_be_a_positive_integer(
    clean_account,
    an_instrument,
    quantity,
):
    response = clean_account.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "BUY",
            "type": "MARKET",
            "quantity": quantity,
        }
    )

    assert response.status_code == 400, response.text


def test_limit_order_requires_price(
    clean_account,
    an_instrument,
):
    response = clean_account.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "BUY",
            "type": "LIMIT",
            "quantity": 1,
        }
    )

    assert response.status_code == 400, response.text


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("side", "HOLD"),
        ("type", "STOP"),
    ],
    ids=[
        "invalid-side",
        "invalid-type",
    ],
)
def test_order_rejects_invalid_enums(
    clean_account,
    an_instrument,
    field,
    value,
):
    payload = {
        "instrument_id": an_instrument["id"],
        "side": "BUY",
        "type": "MARKET",
        "quantity": 1,
    }

    payload[field] = value

    response = clean_account.create_order(payload)

    assert response.status_code == 400, response.text


def test_buy_without_enough_cash_is_rejected(
    clean_account,
    an_instrument,
):
    response = clean_account.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "BUY",
            "type": "MARKET",
            "quantity": 10**9,
        }
    )

    assert response.status_code == 400, response.text


def test_sell_without_holdings_is_rejected(
    clean_account,
    an_instrument,
):
    response = clean_account.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "SELL",
            "type": "MARKET",
            "quantity": 1,
        }
    )

    assert response.status_code == 400, response.text


def test_created_orders_have_unique_ids(clean_account, an_instrument):
    payload = {
        "instrument_id": an_instrument["id"],
        "side": "BUY",
        "type": "MARKET",
        "quantity": 1,
    }
    first = clean_account.create_order(payload)
    second = clean_account.create_order(payload)

    assert first.status_code == 201, first.text
    assert second.status_code == 201, second.text

    ids = [order["id"] for order in clean_account.get_orders().json()]

    assert first.json()["id"] != second.json()["id"]
    assert len(ids) == len(set(ids))
