"""Tavily live search adapter applying Logfire tracing and token-budget clipping."""

from typing import Any

from langchain_core.tools import tool
from langchain_tavily import TavilySearch
import logfire

from observable_concierge.runtime_env import load_observability_secrets
from observable_concierge.telemetry_log import build_telemetry_logger

_search_logger = build_telemetry_logger(__name__)
SNIPPET_CHAR_LIMIT = 800


def fetch_trimmed_research(search_phrase: str, result_cap: int = 3) -> Any:
    """Query Tavily with Logfire spans and clip snippet bodies to protect TPM token quotas."""
    creds = load_observability_secrets()
    with logfire.span("Tavily Research Lookup", query=search_phrase, limit=result_cap):
        try:
            tavily_runner = TavilySearch(
                tavily_api_key=creds.tavily_key,
                max_results=result_cap,
            )
            lookup_output = tavily_runner.invoke({"query": search_phrase})
            if isinstance(lookup_output, dict) and "results" in lookup_output:
                for entry in lookup_output["results"]:
                    raw_body = entry.get("content")
                    if isinstance(raw_body, str) and len(raw_body) > SNIPPET_CHAR_LIMIT:
                        entry["content"] = f"{raw_body[:SNIPPET_CHAR_LIMIT]} ...[clipped]"
            return lookup_output
        except Exception as exc:
            logfire.error("Tavily research call failed", detail=str(exc))
            return f"Tavily lookup unavailable: {exc}"


@tool
def query_tavily_research(search_phrase: str) -> str:
    """Retrieve live destination highlights, seasonal events, and transit info via Tavily."""
    _search_logger.info("Executing Tavily tool lookup for query=%s", search_phrase)
    return str(fetch_trimmed_research(search_phrase, result_cap=5))
