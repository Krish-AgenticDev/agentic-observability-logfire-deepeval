"""Logfire-instrumented concierge orchestrator binding tool-calling agents and schema extraction."""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
import logfire

from observable_concierge.agent_pipeline.rate_middleware import RateLimitingMiddleware
from observable_concierge.domain_schemas import StructuredItinerary
from observable_concierge.search_tools.serper_client import query_google_serper
from observable_concierge.search_tools.tavily_client import query_tavily_research
from observable_concierge.telemetry_log import build_telemetry_logger

_orch_logger = build_telemetry_logger(__name__)

CONCIERGE_DIRECTIVE = (
    "You operate as an Observable Travel Concierge Agent.\n"
    "Verify current seasonal dates, attractions, dining spots, and logistics using live web tools "
    "before assembling your recommendation."
)


@dataclass(frozen=True)
class ConciergeExecutionResult:
    """Structured plan alongside captured tool invocations and retrieved web evidence for evals."""

    plan: StructuredItinerary
    invoked_tools: list[dict[str, Any]]
    collected_evidence: list[str]


class ObservableItineraryOrchestrator:
    """Coordinates stateful tool-assisted research followed by schema-enforced itinerary synthesis."""

    EVIDENCE_CLIP_CHARS = 1_000

    def __init__(self, reasoning_model: str = "groq:llama-3.3-70b-versatile") -> None:
        logfire.instrument_pydantic()
        self._base_llm = init_chat_model(
            model=reasoning_model,
            temperature=0.3,
            max_retries=3,
        )
        self._tools = [query_tavily_research, query_google_serper]
        self._agent_executor = create_agent(
            model=self._base_llm,
            tools=self._tools,
            system_prompt=CONCIERGE_DIRECTIVE,
            middleware=[RateLimitingMiddleware()],
        )
        self._schema_llm = self._base_llm.with_structured_output(StructuredItinerary)
        self._dialogue_history: list[Any] = []
        _orch_logger.info("ObservableItineraryOrchestrator ready (%s)", reasoning_model)

    @logfire.instrument("orchestrator.synthesize_plan")
    def synthesize_plan(
        self,
        destination_city: str,
        duration_days: int,
        interests: list[str],
        spend_tier: str,
        tempo: str,
        target_month: str | None = None,
    ) -> ConciergeExecutionResult:
        """Execute research agent turns, harvest tool evidence, and cast output to `StructuredItinerary`."""
        current_iso = datetime.now().strftime("%Y-%m-%d")
        request_brief = (
            f"Design a {duration_days}-day trip plan for {destination_city}.\n"
            f"Reference date: {current_iso}\n"
            f"Focus interests: {', '.join(interests)}\n"
            f"Spend tier: {spend_tier} | Tempo: {tempo} | Target month: {target_month or 'Flexible'}"
        )

        self._dialogue_history.append(HumanMessage(content=request_brief))

        try:
            agent_state = self._agent_executor.invoke({"messages": self._dialogue_history})
            updated_messages = agent_state.get("messages", [])
            turn_delta = updated_messages[len(self._dialogue_history) :]
            self._dialogue_history = updated_messages

            invoked_tools: list[dict[str, Any]] = []
            collected_evidence: list[str] = []

            for message in turn_delta:
                if isinstance(message, AIMessage) and getattr(message, "tool_calls", None):
                    for call in message.tool_calls:
                        invoked_tools.append({"name": call["name"], "args": call["args"]})
                elif isinstance(message, ToolMessage):
                    snippet = str(message.content)
                    if len(snippet) > self.EVIDENCE_CLIP_CHARS:
                        snippet = f"{snippet[:self.EVIDENCE_CLIP_CHARS]} ...[clipped]"
                    collected_evidence.append(snippet)

            validated_plan = self._schema_llm.invoke(self._dialogue_history)
            return ConciergeExecutionResult(
                plan=validated_plan,
                invoked_tools=invoked_tools,
                collected_evidence=collected_evidence,
            )
        except Exception as exc:
            _orch_logger.error("Itinerary synthesis failed cleanly: %s", exc)
            raise RuntimeError(f"Concierge orchestration failed: {exc}") from exc
