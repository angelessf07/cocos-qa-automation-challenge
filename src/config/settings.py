from __future__ import annotations

import os
from dataclasses import dataclass, replace

from dotenv import load_dotenv

_DEFAULT_BASE_URL = "https://dummy-api-topaz.vercel.app"
_DEFAULT_ENABLE_BUGS = "off"
_DEFAULT_TIMEOUT_SECONDS = 10.0


@dataclass(frozen=True)
class Settings:
    """
    Configuración de la suite. Solo se lee del entorno.
    """

    base_url: str
    candidate_id: str
    enable_bugs: str
    timeout_seconds: float

    def with_overrides(self, **changes: object) -> Settings:
        return replace(self, **changes)


def load_settings() -> Settings:
    """
    Carga .env si existe. Las variables de entorno reales tienen prioridad.
    """
    load_dotenv(override=False)

    timeout_raw = os.getenv("REQUEST_TIMEOUT_SECONDS")
    timeout_seconds = (
        float(timeout_raw) if timeout_raw else _DEFAULT_TIMEOUT_SECONDS
    )

    return Settings(
        base_url=os.getenv("BASE_URL", _DEFAULT_BASE_URL).rstrip("/"),
        candidate_id=os.getenv("CANDIDATE_ID", "").strip(),
        enable_bugs=os.getenv("ENABLE_BUGS", _DEFAULT_ENABLE_BUGS).strip(),
        timeout_seconds=timeout_seconds,
    )
