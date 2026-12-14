"""Stage 1 batch generator running isolated orchestrators per destination and saving JSON traces."""

from datetime import datetime, timezone
import json
from pathlib import Path
import time
from typing import Any

from dotenv import load_dotenv
import logfire

from eval_harness.scenario_suite import BENCHMARK_DESTINATIONS
from observable_concierge.agent_pipeline.orchestrator import ObservableItineraryOrchestrator

GENERATED_ARTIFACTS_FILE = Path("eval_outputs/synthesized_runs.json")


class BatchItineraryGenerator:
    """Produces decoupled evaluation run snapshots with fresh orchestrator memory per scenario."""

    def generate_suite_runs(
        self,
        destination_path: Path = GENERATED_ARTIFACTS_FILE,
        quota_cooldown_sec: int = 45,
    ) -> list[dict[str, Any]]:
        """Instantiate an isolated orchestrator per city to prevent cross-city context contamination."""
        destination_path.parent.mkdir(parents=True, exist_ok=True)
        captured_runs: list[dict[str, Any]] = []

        with logfire.span("EvalHarness.BatchGeneration", total=len(BENCHMARK_DESTINATIONS)):
            for idx, entry in enumerate(BENCHMARK_DESTINATIONS, start=1):
                spec = entry["params"]
                target_city = spec["destination_city"]
                orchestrator = ObservableItineraryOrchestrator()

                with logfire.span(f"Synthesize {target_city}", **spec):
                    print(f"[{idx}/{len(BENCHMARK_DESTINATIONS)}] Running agent for {target_city}...")
                    try:
                        outcome = orchestrator.synthesize_plan(
                            destination_city=target_city,
                            duration_days=spec["duration_days"],
                            interests=spec["interests"],
                            spend_tier=spec["spend_tier"],
                            tempo=spec["tempo"],
                            target_month=spec["target_month"],
                        )
                        captured_runs.append(
                            {
                                "scenario_params": spec,
                                "structured_plan": outcome.plan.model_dump(),
                                "evidence_chunks": outcome.collected_evidence,
                                "invoked_tools": outcome.invoked_tools,
                                "recorded_utc": datetime.now(timezone.utc).isoformat(),
                            }
                        )
                        if idx < len(BENCHMARK_DESTINATIONS):
                            time.sleep(quota_cooldown_sec)
                    except Exception as exc:
                        logfire.error("Scenario generation aborted", city=target_city, detail=str(exc))

        destination_path.write_text(json.dumps(captured_runs, indent=2), encoding="utf-8")
        print(f"Exported batch runs -> {destination_path}")
        return captured_runs


if __name__ == "__main__":
    load_dotenv()
    logfire.configure()
    BatchItineraryGenerator().generate_suite_runs()
