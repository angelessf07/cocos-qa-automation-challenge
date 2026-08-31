from __future__ import annotations

import pytest


pytestmark = pytest.mark.functional


def test_instruments_returns_available_instruments(api_client):
    response = api_client.get_instruments()

    assert response.status_code == 200, response.text
    assert response.json(), "el listado no debería estar vacío"


def test_instrument_prices_are_positive(api_client):
    instruments = api_client.get_instruments().json()

    for instrument in instruments:
        assert instrument["last_price"] > 0
        assert instrument["close_price"] > 0


def test_instruments_have_unique_tickers(api_client):
    instruments = api_client.get_instruments().json()

    tickers = [instrument["ticker"] for instrument in instruments]

    assert len(tickers) == len(set(tickers))


def test_instruments_have_unique_ids(api_client):
    instruments = api_client.get_instruments().json()

    ids = [instrument["id"] for instrument in instruments]

    assert len(ids) == len(set(ids))


def test_instruments_catalog_is_consistent_between_calls(api_client):
    first = api_client.get_instruments().json()
    second = api_client.get_instruments().json()

    assert {item["ticker"] for item in first} == {
        item["ticker"] for item in second
    }
