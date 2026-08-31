from __future__ import annotations

from typing import Any, Mapping

import requests

from config.settings import Settings


class ApiClient:
    """
    Cliente HTTP de la API
    """

    def __init__(
        self,
        settings: Settings,
        session: requests.Session | None = None,
    ) -> None:
        self._settings = settings
        self._session = session or requests.Session()
        self.last_response: requests.Response | None = None

    @property
    def settings(self) -> Settings:
        return self._settings

    def default_headers(self) -> dict[str, str]:
        return {
            "X-Enable-Bugs": self._settings.enable_bugs,
            "X-Candidate-Id": self._settings.candidate_id,
        }

    def get_instruments(
        self,
        *,
        headers: Mapping[str, str] | None = None,
    ) -> requests.Response:
        return self._request("GET", "/instruments", headers=headers)

    def search_instruments(
        self,
        query: str,
        *,
        headers: Mapping[str, str] | None = None,
    ) -> requests.Response:
        return self._request(
            "GET",
            "/search",
            headers=headers,
            params={"query": query},
        )

    def get_portfolio(
        self,
        *,
        headers: Mapping[str, str] | None = None,
    ) -> requests.Response:
        return self._request("GET", "/portfolio", headers=headers)

    def get_orders(
        self,
        *,
        headers: Mapping[str, str] | None = None,
    ) -> requests.Response:
        return self._request("GET", "/orders", headers=headers)

    def create_order(
        self,
        payload: Mapping[str, Any],
        *,
        headers: Mapping[str, str] | None = None,
    ) -> requests.Response:
        return self._request("POST", "/orders", headers=headers, json=dict(payload))

    def reset(
        self,
        *,
        headers: Mapping[str, str] | None = None,
    ) -> requests.Response:
        return self._request("POST", "/reset", headers=headers)

    def _request(
        self,
        method: str,
        path: str,
        *,
        headers: Mapping[str, str] | None = None,
        **kwargs: Any,
    ) -> requests.Response:
        resolved_headers = self.default_headers() if headers is None else dict(headers)
        kwargs.setdefault("timeout", self._settings.timeout_seconds)
        url = f"{self._settings.base_url}{path}"
        self.last_response = self._session.request(
            method, url, headers=resolved_headers, **kwargs
        )
        return self.last_response
