"""Google Serper live web search wrapper tool."""

from langchain_community.utilities import GoogleSerperAPIWrapper
from langchain_core.tools import tool
import logfire

from observable_concierge.runtime_env import load_observability_secrets
from observable_concierge.telemetry_log import build_telemetry_logger

_serper_logger = build_telemetry_logger(__name__)


@tool
def query_google_serper(search_phrase: str) -> str:
    """Fetch fresh real-time search snippets from Google Serper for itinerary grounding."""
    creds = load_observability_secrets()
    _serper_logger.info("Executing Google Serper lookup for query=%s", search_phrase)
    with logfire.span("Google Serper Search", query=search_phrase):
        wrapper = GoogleSerperAPIWrapper(serper_api_key=creds.serper_key)
        return str(wrapper.run(search_phrase))
