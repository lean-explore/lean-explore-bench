"""Octo Search (octo.axiomatic-ai.com)."""

from dataclasses import dataclass

from lean_explore_bench.engines.base import Engine


@dataclass(frozen=True)
class OctoSearch(Engine):
    """Octo Search (octo.axiomatic-ai.com).

    Queried with the service's defaults: the core, Batteries and Mathlib
    scopes at their latest indexed version, without reranking.
    """

    name: str = "octosearch"
    interval_seconds: float = 1.0

    def search(self, query: str, limit: int) -> list[str]:
        """Search Octo Search."""
        reply = self._json(
            "https://search.octo.axiomatic-ai.com/api/search",
            {"query": query, "top_k": limit},
        )
        return [hit["name"] for hit in reply["hits"]][:limit]
