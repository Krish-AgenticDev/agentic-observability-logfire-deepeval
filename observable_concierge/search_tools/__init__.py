"""Live web research tools (Tavily + Serper) wrapped with Logfire span instrumentation."""

from observable_concierge.search_tools.serper_client import query_google_serper
from observable_concierge.search_tools.tavily_client import (
    fetch_trimmed_research,
    query_tavily_research,
)

__all__ = ["fetch_trimmed_research", "query_google_serper", "query_tavily_research"]
