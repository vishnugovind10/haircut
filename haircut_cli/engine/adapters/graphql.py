"""Small GraphQL client used by protocol adapters."""

from __future__ import annotations

import json
import urllib.request
from typing import Any


class GraphQLError(RuntimeError):
    """Raised when a GraphQL endpoint returns errors."""


class GraphQLClient:
    """Minimal JSON-over-HTTP GraphQL client."""

    def __init__(self, endpoint: str, timeout: int = 20) -> None:
        self.endpoint = endpoint
        self.timeout = timeout

    def execute(
        self, query: str, variables: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        payload = json.dumps({"query": query, "variables": variables or {}}).encode()
        request = urllib.request.Request(
            self.endpoint,
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        response = urllib.request.urlopen(request, timeout=self.timeout)
        decoded = json.loads(response.read())
        if decoded.get("errors"):
            raise GraphQLError(json.dumps(decoded["errors"], indent=2))
        return decoded["data"]


def to_float(value: str | int | float | None, decimals: int) -> float:
    """Scale a fixed-point integer string into a float."""

    if value in (None, ""):
        return 0.0
    return int(value) / (10**decimals)
