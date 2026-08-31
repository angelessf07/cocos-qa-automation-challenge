from __future__ import annotations

import pytest


pytestmark = pytest.mark.functional


def test_search_by_ticker_returns_instrument(
    api_client,
    an_instrument,
):
    ticker = an_instrument["ticker"]

    response = api_client.search_instruments(ticker)

    assert response.status_code == 200, response.text

    results = response.json()

    assert results, f"no hubo resultados para ticker {ticker}"
    assert any(
        item["ticker"] == ticker
        for item in results
    )


def test_search_results_belong_to_instruments_catalog(
    api_client,
    an_instrument,
):
    ticker = an_instrument["ticker"]

    catalog = {
        item["ticker"]
        for item in api_client.get_instruments().json()
    }

    response = api_client.search_instruments(ticker)

    assert response.status_code == 200, response.text

    results = response.json()

    result_tickers = {
        item["ticker"]
        for item in results
    }

    assert result_tickers <= catalog
