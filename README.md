# Agentic Observability with Logfire & DeepEval

An engineering-grade **Observable AI Agent & Reliability Evaluation Platform** uniting **LangChain** multi-tool orchestration, **Pydantic** structured schema contracts, **Pydantic Logfire** distributed span tracing, a **Kubernetes ELK Stack** (`Filebeat` → `Logstash` → `Elasticsearch` → `Kibana`), and a decoupled three-stage **DeepEval** quality jury (`AnswerRelevancy`, `Faithfulness`, and `GEval` Search Intent Coverage).

---

## Why Observable Agents & Decoupled Evals Matter

Prototype LLM chatbots frequently fail under production scrutiny in four hidden ways: unmonitored external tool failures, unstructured Markdown formatting drift, cross-session state pollution during batch testing, and coupled evaluation loops that conflate upstream rate throttling with reasoning quality.

**`agentic-observability-logfire-deepeval`** resolves these bottlenecks cleanly:

- **End-to-End Span Visibility**: Instruments outbound HTTPX requests (`logfire.instrument_httpx()`), Pydantic schema validations (`logfire.instrument_pydantic()`), custom workflow spans (`orchestrator.synthesize_plan`), and live web searches (`Tavily Research Lookup`, `Google Serper Search`).
- **Rate-Paced Reasoning Middleware**: Enforces deterministic step delays (`RateLimitingMiddleware`) between tool-calling hops to prevent free-tier Groq TPM exhaustion.
- **Deterministic Schema Contracts**: Forces agent synthesis through `with_structured_output(StructuredItinerary)` (`DaySchedule` → `SlotActivity`), eliminating brittle client-side Markdown parsing.
- **Decoupled Three-Stage DeepEval Loop**: Isolates live ground-truth web distillation (Stage 0), per-city state-fresh generation (Stage 1), and 70B LLM-as-a-Judge scoring (Stage 2) via clean JSON checkpoints.
- **Cluster Log Aggregation**: Pairs container stdout + daily trace files (`traces/agent_trace_YYYY-MM-DD.log`) with Kubernetes `observability` DaemonSet shipping into Elasticsearch and Kibana.

---

## System Architecture Topology

```mermaid
flowchart TB
    User(["Operator / Interactive User"]) --> UI["Streamlit Portal<br/>(concierge_ui.py :8501)"]
    UI --> Orch["ObservableItineraryOrchestrator<br/>(@logfire.instrument)"]

    subgraph Runtime["Agentic Execution & Tool Boundary"]
        direction TB
        MW["RateLimitingMiddleware<br/>(before_agent · after_model · after_agent)"]
        Agent["Groq Llama 3.3 70B Tool-Calling Agent"]
        Tools["Tavily Research & Google Serper<br/>(SNIPPET_CHAR_LIMIT = 800)"]
        Schema["StructuredItinerary Validator<br/>(DaySchedule & SlotActivity)"]
    end

    Orch --> MW --> Agent
    Agent <--> Tools
    Agent --> Schema --> UI

    subgraph Telemetry["Dual Observability Plane"]
        Logfire(("Pydantic Logfire<br/>Distributed Trace Spans"))
        ELK["Filebeat DaemonSet to Logstash<br/>to Elasticsearch StatefulSet to Kibana"]
    end

    subgraph EvalPipeline["Decoupled DeepEval Harness (eval_harness/)"]
        S0["Stage 0: GoldReferenceDistiller<br/>(verified_benchmarks.json)"]
        S1["Stage 1: BatchItineraryGenerator<br/>(synthesized_runs.json)"]
        S2["Stage 2: ItineraryJuryEvaluator<br/>(reliability_scorecard.md)"]
    end

    Schema -.->|"Spans & Schema Validation"| Logfire
    Orch -.->|"Container & File Logs"| ELK
    S0 --> S1 --> S2 -.->|"Metric Spans"| Logfire
```

---

## Runtime Trace & Schema Hierarchy

Every call through `ObservableItineraryOrchestrator.synthesize_plan()` captures both live execution evidence (`invoked_tools`, `collected_evidence`) and a strictly validated schema tree defined in [`domain_schemas.py`](observable_concierge/domain_schemas.py):

| Model Class | Key Fields | Validation Role |
| --- | --- | --- |
| **`StructuredItinerary`** | `destination_city`, `duration_days`, `daily_schedules`, `local_advisories`, `spend_tier` | Root response contract rendered directly by Streamlit columns & expanders |
| **`DaySchedule`** | `day_index`, `focus_theme`, `scheduled_slots`, `culinary_picks` | Guarantees daily theme sequencing and dedicated dining curation |
| **`SlotActivity`** | `time_window`, `venue_name`, `summary` | Enforces chronological activity slots (`Morning`, `Afternoon`, `Evening`) |

---

## Three-Stage Decoupled Evaluation Pipeline

All evaluation logic resides cleanly outside serving code inside [`eval_harness/`](eval_harness/deepeval_jury.py), testing diverse geographic and constraint profiles (`Kyoto`, `Reykjavik`, `Jaipur`, `Zurich` in [`scenario_suite.py`](eval_harness/scenario_suite.py)):

```mermaid
sequenceDiagram
    participant S0 as Stage 0 - ground_truth_builder.py
    participant Web as Tavily Live Web Search
    participant S1 as Stage 1 - batch_synthesizer.py
    participant Orch as ObservableItineraryOrchestrator
    participant S2 as Stage 2 - deepeval_jury.py

    S0->>Web: fetch_trimmed_research(city + month + interests)
    Web-->>S0: Live seasonal evidence snippets
    S0-->>S1: Persist eval_outputs/verified_benchmarks.json
    loop Fresh instance per destination
        S1->>Orch: synthesize_plan(...)
        Orch-->>S1: StructuredItinerary + invoked_tools + collected_evidence
    end
    S1-->>S2: Persist eval_outputs/synthesized_runs.json
    S2->>S2: Score AnswerRelevancy, Faithfulness & GEval Search Coverage
    S2-->>S2: Render eval_outputs/reliability_scorecard.md
```

| Stage | Module | Output Artifact | Purpose |
| --- | --- | --- | --- |
| **Stage 0** | [`ground_truth_builder.py`](eval_harness/ground_truth_builder.py) | `eval_outputs/verified_benchmarks.json` | Distills live Tavily web results into verified seasonal summaries & expected topics |
| **Stage 1** | [`batch_synthesizer.py`](eval_harness/batch_synthesizer.py) | `eval_outputs/synthesized_runs.json` | Spawns an isolated orchestrator per city to prevent cross-scenario memory leakage |
| **Stage 2** | [`deepeval_jury.py`](eval_harness/deepeval_jury.py) | `eval_outputs/reliability_scorecard.md` | Evaluates outputs via `GroqDeepEvalAdapter` across 3 metrics & writes summary report |

---

## Kubernetes & ELK Observability Stack

Cluster manifests inside [`deploy/`](deploy/Containerfile) provision both the hardened non-root application workload and node-wide log collection inside the `observability` namespace:

| Artifact | Component | Responsibility |
| --- | --- | --- |
| [`deploy/Containerfile`](deploy/Containerfile) | Multi-stage `uv` Image | Packages non-root `concierge_runner` serving Streamlit headless on port `8501` |
| [`deploy/k8s/concierge-workloads.yaml`](deploy/k8s/concierge-workloads.yaml) | `Deployment` + `LoadBalancer` | Runs 2 replicas with `/_stcore/health` readiness probes & `concierge-runtime-secrets` injection |
| [`deploy/telemetry_elk/filebeat-collector.yaml`](deploy/telemetry_elk/filebeat-collector.yaml) | `Filebeat` DaemonSet | Tails `/var/log/containers/*concierge*.log` enriched with Kubernetes pod metadata |
| [`deploy/telemetry_elk/logstash-aggregator.yaml`](deploy/telemetry_elk/logstash-aggregator.yaml) | `Logstash` Transform | Receives Beats streams on port `5044` and indexes daily shards (`concierge-agent-events-*`) |
| [`deploy/telemetry_elk/elasticsearch-cluster.yaml`](deploy/telemetry_elk/elasticsearch-cluster.yaml) | `Elasticsearch` + `Kibana` | Single-node `StatefulSet` log store paired with Kibana web analytics on port `5601` |

---

## Repository Blueprint

| Path | Responsibility |
| --- | --- |
| [`concierge_ui.py`](concierge_ui.py) | Streamlit portal configuring `logfire` HTTPX/Pydantic auto-instrumentation |
| [`observable_concierge/agent_pipeline/orchestrator.py`](observable_concierge/agent_pipeline/orchestrator.py) | Stateful research orchestrator capturing tool invocations & clipped evidence chunks |
| [`observable_concierge/agent_pipeline/rate_middleware.py`](observable_concierge/agent_pipeline/rate_middleware.py) | `RateLimitingMiddleware` pacing multi-hop reasoning steps |
| [`observable_concierge/search_tools/`](observable_concierge/search_tools/tavily_client.py) | Span-traced Tavily & Google Serper live search clients |
| [`observable_concierge/domain_schemas.py`](observable_concierge/domain_schemas.py) | Strict Pydantic itinerary schemas (`StructuredItinerary`, `DaySchedule`, `SlotActivity`) |
| [`observable_concierge/telemetry_log.py`](observable_concierge/telemetry_log.py) | Dual-sink logger writing daily container & Filebeat-compatible trace logs |
| [`eval_harness/`](eval_harness/deepeval_jury.py) | Scenario fixtures, ground-truth distiller, isolated batch generator, and DeepEval jury |
| [`architecture/`](architecture/01-logfire-pydantic-tracing.md) | 4 focused engineering deep dives covering Logfire, DeepEval, decoupling, and K8s ELK |

---

## Quickstart

```bash
# 1. Create environment, install dependencies, and configure secrets
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r obs-deps.txt
cp .env.template .env            # Populate GROQ_API_KEY, JUDGE_GROQ_API_KEY, LOGFIRE_TOKEN, TAVILY_API_KEY, SERPER_API_KEY

# 2. Launch the observable Streamlit agent workspace
streamlit run concierge_ui.py

# 3. Execute the three-stage decoupled DeepEval pipeline
python -m eval_harness.ground_truth_builder
python -m eval_harness.batch_synthesizer
python -m eval_harness.deepeval_jury

# 4. Build container & deploy Kubernetes + ELK observability stack
docker build -f deploy/Containerfile -t agentic-observability-concierge:1.0.0 .
kubectl apply -f deploy/telemetry_elk/
kubectl apply -f deploy/k8s/concierge-workloads.yaml
```
