"""LangChain v1 middleware adding lifecycle logs and TPM cooldown pacing between reasoning hops."""

import time
from typing import Any

from langchain.agents.middleware import AgentMiddleware

from observable_concierge.telemetry_log import build_telemetry_logger

_mw_logger = build_telemetry_logger(__name__)


class RateLimitingMiddleware(AgentMiddleware):
    """Paces Groq free-tier token bursts across multi-step tool calls."""

    def __init__(self, step_pause_sec: float = 2.0, turn_cooldown_sec: float = 5.0) -> None:
        self._step_pause_sec = step_pause_sec
        self._turn_cooldown_sec = turn_cooldown_sec

    def before_agent(self, state: dict[str, Any], runtime: Any) -> None:
        turn_count = len(state.get("messages", []))
        _mw_logger.info("Concierge reasoning turn begun (history_items=%d)", turn_count)
        return None

    def after_model(self, state: dict[str, Any], runtime: Any) -> None:
        _mw_logger.info("Applying %.1fs TPM buffer sleep after model step", self._step_pause_sec)
        time.sleep(self._step_pause_sec)
        return None

    def after_agent(self, state: dict[str, Any], runtime: Any) -> None:
        _mw_logger.info("Turn finished; cooling down for %.1fs", self._turn_cooldown_sec)
        time.sleep(self._turn_cooldown_sec)
        return None
