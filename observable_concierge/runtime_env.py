"""Environment credential resolver and runtime configuration snapshot."""

from dataclasses import dataclass
import os

from dotenv import load_dotenv


@dataclass(frozen=True)
class ObservabilitySecrets:
    """Validated API credentials read from environment variables."""

    groq_primary_key: str
    groq_jury_key: str
    tavily_key: str
    serper_key: str
    logfire_write_token: str


def load_observability_secrets() -> ObservabilitySecrets:
    """Load `.env` configuration once and construct an immutable credentials bundle."""
    load_dotenv()
    return ObservabilitySecrets(
        groq_primary_key=os.getenv("GROQ_API_KEY", ""),
        groq_jury_key=os.getenv("JUDGE_GROQ_API_KEY", ""),
        tavily_key=os.getenv("TAVILY_API_KEY", ""),
        serper_key=os.getenv("SERPER_API_KEY", ""),
        logfire_write_token=os.getenv("LOGFIRE_TOKEN", ""),
    )
