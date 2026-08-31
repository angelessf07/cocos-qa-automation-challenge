from __future__ import annotations

import pytest

from testdata.constants import BUG_LEVELS


pytestmark = pytest.mark.functional


STATEFUL_ENDPOINTS = (
    "get_portfolio",
    "get_orders",
    "reset",
)

@pytest.mark.parametrize(
    "headers", [{"X-Enable-Bugs": "invalid"}, {}],
    ids=["invalid-value", "missing-header"],
)
def test_invalid_or_missing_enable_bugs_returns_400_on_instruments(api_client, headers):
    response = api_client.get_instruments(headers=headers)

    assert response.status_code == 400, response.text



@pytest.mark.parametrize("level", BUG_LEVELS)
def test_documented_bug_levels_are_accepted_on_instruments(api_client, level):
    response = api_client.get_instruments(
        headers={"X-Enable-Bugs": level}
    )

    assert response.status_code == 200, response.text


@pytest.mark.parametrize("level", ["OFF", "Easy", "MEDIUM", "HaRd"])
def test_enable_bugs_is_case_insensitive(api_client, level):
    response = api_client.get_instruments(
        headers={"X-Enable-Bugs": level}
    )

    assert response.status_code == 200, response.text


def test_search_does_not_require_candidate_id(
    api_client,
    enable_bugs,
    an_instrument,
):
    response = api_client.search_instruments(
        an_instrument["ticker"],
        headers={"X-Enable-Bugs": enable_bugs},
    )

    assert response.status_code == 200, response.text


@pytest.mark.parametrize("method_name", STATEFUL_ENDPOINTS)
def test_stateful_endpoints_require_candidate_id(
    api_client,
    enable_bugs,
    method_name,
):
    method = getattr(api_client, method_name)

    response = method(
        headers={"X-Enable-Bugs": enable_bugs}
    )

    assert response.status_code == 400, response.text

def test_create_order_requires_candidate_id(
    api_client,
    enable_bugs,
    an_instrument,
):
    response = api_client.create_order(
        {
            "instrument_id": an_instrument["id"],
            "side": "BUY",
            "type": "MARKET",
            "quantity": 1,
        },
        headers={"X-Enable-Bugs": enable_bugs},
    )

    assert response.status_code == 400, response.text
