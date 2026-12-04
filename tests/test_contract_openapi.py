"""Live contract test comparing local endpoint SSoT against https://api.nozk.dev/v1/openapi.json.

Excluded by default (`addopts = "-m 'not contract'"`). Run explicitly with:
    uv run pytest -m contract
"""

from __future__ import annotations

import httpx
import pytest

from nozk._endpoints import ENDPOINT_CONTRACTS
from nozk.errors import ErrorCode

OPENAPI_URL = "https://api.nozk.dev/v1/openapi.json"


@pytest.mark.contract
def test_openapi_paths_params_and_error_codes_match_ssot() -> None:
    resp = httpx.get(OPENAPI_URL, timeout=15.0)
    resp.raise_for_status()
    spec = resp.json()

    live_paths: dict[str, set[str]] = {}
    live_error_codes: set[str] = set()

    for path, methods in spec["paths"].items():
        get_op = methods["get"]
        query_params = {
            param["name"] for param in get_op.get("parameters", []) if param.get("in") == "query"
        }
        live_paths[path] = query_params

        for status_code, resp_def in get_op.get("responses", {}).items():
            if int(status_code) < 400:
                continue
            examples = resp_def.get("content", {}).get("application/json", {}).get("examples", {})
            live_error_codes.update(examples.keys())

    local_paths = {c.path_template: set(c.query_params) for c in ENDPOINT_CONTRACTS}
    assert local_paths == live_paths, (
        f"OpenAPI path/param drift detected!\n"
        f"Local only: {set(local_paths) - set(live_paths)}\n"
        f"Live only:  {set(live_paths) - set(local_paths)}"
    )

    known_codes = {code.value for code in ErrorCode}
    assert live_error_codes.issubset(known_codes), (
        f"New server error codes not in ErrorCode: {live_error_codes - known_codes}"
    )
