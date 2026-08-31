from __future__ import annotations

import os
from pathlib import Path

import allure
import pytest

from api.api_client import ApiClient
from config.settings import Settings, load_settings
from testdata.constants import INITIAL_CASH
from collections.abc import Generator


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--enable-bugs",
        action="store",
        default=None,
        choices=("off", "easy", "medium", "hard"),
        help="Nivel de X-Enable-Bugs. Pisa la variable ENABLE_BUGS.",
    )


def pytest_configure(config: pytest.Config) -> None:
    enable_bugs = config.getoption("--enable-bugs")
    if enable_bugs:
        os.environ["ENABLE_BUGS"] = enable_bugs


def pytest_sessionstart(session: pytest.Session) -> None:
    alluredir = getattr(session.config.option, "allure_report_dir", None)
    if not alluredir:
        return
    results_dir = Path(alluredir)
    results_dir.mkdir(parents=True, exist_ok=True)
    settings = load_settings()
    (results_dir / "environment.properties").write_text(
        f"ENABLE_BUGS={settings.enable_bugs}\nBASE_URL={settings.base_url}\n",
        encoding="utf-8",
    )


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_setup(item: pytest.Item) -> None:
    path = Path(str(item.fspath))
    if "functional" in path.parts:
        allure.dynamic.parent_suite("Functional")
    elif "contract" in path.parts:
        allure.dynamic.parent_suite("Contract")
    elif "non_functional" in path.parts:
        allure.dynamic.parent_suite("Non-functional")
    allure.dynamic.suite(path.stem.replace("test_", "").replace("_", " "))


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo) -> Generator[None, object, None]:
    outcome = yield
    report = outcome.get_result()
    if call.when != "call" or not report.failed:
        return
    client = item.funcargs.get("clean_account") or item.funcargs.get("api_client")
    response = getattr(client, "last_response", None) if client else None
    if response is None:
        return
    allure.attach(
        f"{response.request.method} {response.request.url}\n"
        f"status: {response.status_code}\n\n{response.text}",
        name="last HTTP response",
        attachment_type=allure.attachment_type.TEXT,
    )


@pytest.fixture(scope="session")
def settings() -> Settings:
    loaded = load_settings()
    if not loaded.candidate_id:
        pytest.fail(
            "CANDIDATE_ID es obligatorio. Copiá .env.example a .env y poné un id propio."
        )
    return loaded


@pytest.fixture(scope="session")
def candidate_id(settings: Settings) -> str:
    return settings.candidate_id


@pytest.fixture(scope="session")
def enable_bugs(settings: Settings) -> str:
    return settings.enable_bugs


@pytest.fixture(scope="session")
def api_client(settings: Settings) -> ApiClient:
    return ApiClient(settings)


@pytest.fixture
def reset_account(api_client: ApiClient) -> None:
    response = api_client.reset()
    assert response.status_code == 200, response.text


@pytest.fixture
def clean_account(api_client: ApiClient, reset_account: None) -> ApiClient:
    """
    Cuenta en estado inicial documentado, lista para armar un escenario.
    """
    return api_client


@pytest.fixture(scope="session")
def an_instrument(api_client: ApiClient) -> dict:
    response = api_client.get_instruments()
    assert response.status_code == 200, response.text
    instruments = response.json()
    assert instruments, "GET /instruments no devolvió instrumentos"
    for instrument in instruments:
        if instrument.get("last_price"):
            return instrument
    return instruments[0]


@pytest.fixture
def initial_cash() -> float:
    return float(INITIAL_CASH)
