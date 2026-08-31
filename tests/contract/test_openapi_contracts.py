from __future__ import annotations

import pytest

from contracts.openapi_validator import assert_matches_openapi

pytestmark = pytest.mark.contract


def test_instruments_contract(api_client):
    response = api_client.get_instruments()
    assert response.status_code == 200, response.text
    assert_matches_openapi(response, "/instruments", "get", 200)


def test_search_contract(api_client, an_instrument):
    response = api_client.search_instruments(an_instrument["ticker"])
    assert response.status_code == 200, response.text
    assert_matches_openapi(response, "/search", "get", 200)


def test_empty_portfolio_contract(clean_account):
    response = clean_account.get_portfolio()
    assert response.status_code == 200, response.text
    assert_matches_openapi(response, "/portfolio", "get", 200)


def test_empty_orders_list_contract(clean_account):
    response = clean_account.get_orders()
    assert response.status_code == 200, response.text
    assert_matches_openapi(response, "/orders", "get", 200)


def test_create_order_contract(clean_account, an_instrument):
    response = clean_account.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "BUY",
            "type": "MARKET",
            "quantity": 1,
        }
    )
    assert response.status_code == 201, response.text
    assert_matches_openapi(response, "/orders", "post", 201)


def test_portfolio_with_holding_matches_openapi(clean_account, an_instrument):
    created = clean_account.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "BUY",
            "type": "MARKET",
            "quantity": 1,
        }
    )
    assert created.status_code == 201, created.text

    response = clean_account.get_portfolio()
    assert response.status_code == 200, response.text
    assert_matches_openapi(response, "/portfolio", "get", 200)


def test_orders_list_with_order_matches_openapi(clean_account, an_instrument):
    created = clean_account.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "BUY",
            "type": "MARKET",
            "quantity": 1,
        }
    )
    assert created.status_code == 201, created.text

    response = clean_account.get_orders()
    assert response.status_code == 200, response.text
    assert_matches_openapi(response, "/orders", "get", 200)


def test_reset_contract(api_client):
    response = api_client.reset()
    assert response.status_code == 200, response.text
    assert_matches_openapi(response, "/reset", "post", 200)
