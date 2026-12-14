# 01 — Pydantic Logfire & Structured Telemetry

Instrumenting multi-tool agents requires capturing both external API calls and schema validations without manual printf clutter:

- `logfire.instrument_httpx()` records outbound latency and status headers for search API providers.
- `logfire.instrument_pydantic()` traces field validation and deserialization events on [`StructuredItinerary`](../observable_concierge/domain_schemas.py).
- `@logfire.instrument("orchestrator.synthesize_plan")` nests child spans (`Tavily Research Lookup`, `Google Serper Search`) underneath each user itinerary turn.
