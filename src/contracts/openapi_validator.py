from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft7Validator
from jsonschema.validators import RefResolver

SPEC_PATH = Path(__file__).resolve().parents[2] / "cocos-challenge-openapi.yaml"


def load_openapi_spec() -> dict[str, Any]:
    with SPEC_PATH.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _schema_for(path: str, method: str, status_code: int) -> dict[str, Any]:
    spec = load_openapi_spec()
    try:
        operation = spec["paths"][path][method.lower()]
        return operation["responses"][str(status_code)]["content"]["application/json"][
            "schema"
        ]
    except KeyError as exc:
        raise AssertionError(
            f"El spec OpenAPI no define schema para {method.upper()} {path} {status_code}"
        ) from exc


def assert_matches_openapi(
    response: Any,
    path: str,
    method: str,
    status_code: int | None = None,
) -> None:
    """
    Valida el JSON del response contra el schema OpenAPI del path/método/status.
    """
    expected_status = status_code if status_code is not None else response.status_code
    schema = _schema_for(path, method, expected_status)
    spec = load_openapi_spec()
    resolver = RefResolver.from_schema(spec)
    validator = Draft7Validator(schema, resolver=resolver)
    errors = list(validator.iter_errors(response.json()))
    if errors:
        details = "; ".join(
            f"{'/'.join(str(p) for p in err.absolute_path) or '$'}: {err.message}"
            for err in errors
        )
        raise AssertionError(f"Respuesta no cumple OpenAPI: {details}")
