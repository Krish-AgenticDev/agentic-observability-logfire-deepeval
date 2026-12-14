"""Stage 0 reference builder distilling live Tavily web evidence into verified ground truth."""

import json
from pathlib import Path
import time
from typing import Any

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model

from eval_harness.scenario_suite import BENCHMARK_DESTINATIONS
from observable_concierge.search_tools.tavily_client import fetch_trimmed_research

GOLD_FIXTURE_FILE = Path("eval_outputs/verified_benchmarks.json")


class GoldReferenceDistiller:
    """Synthesizes crisp 200-word ground-truth benchmarks and expected search topics per city."""

    def __init__(self, model_spec: str = "groq:llama-3.3-70b-versatile") -> None:
        self._distiller = init_chat_model(model=model_spec, temperature=0.1)

    @staticmethod
    def _extract_json_block(raw_text: str) -> dict[str, Any]:
        begin = raw_text.find("{")
        finish = raw_text.rfind("}")
        sliced = raw_text[begin : finish + 1] if begin != -1 and finish != -1 else raw_text
        return dict(json.loads(sliced))

    def distill_all_scenarios(
        self,
        output_path: Path = GOLD_FIXTURE_FILE,
        pause_between_calls: int = 15,
    ) -> dict[str, Any]:
        """Query live Tavily web context for every benchmark city and save JSON truth references."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        compiled_benchmarks: dict[str, Any] = {}

        for idx, scenario in enumerate(BENCHMARK_DESTINATIONS, start=1):
            params = scenario["params"]
            city_name = params["destination_city"]
            month_label = params["target_month"]
            topics_csv = ", ".join(params["interests"])

            print(f"[{idx}/{len(BENCHMARK_DESTINATIONS)}] Researching benchmark for {city_name}...")
            phrase = f"recommended sights seasonal highlights dining {city_name} {month_label} {topics_csv}"
            web_snippet = fetch_trimmed_research(phrase)

            synthesis_prompt = (
                f"Create an evaluation reference record for {city_name} in {month_label} "
                f"covering interests: {topics_csv}.\n\nEvidence:\n{str(web_snippet)}\n\n"
                'Emit pure JSON matching {"ground_truth_summary": str, '
                '"required_topics": [str, str, str], "ideal_queries": [str, str, str]}.'
            )

            try:
                reply_msg = self._distiller.invoke(synthesis_prompt)
                parsed = self._extract_json_block(str(reply_msg.content))
                compiled_benchmarks[city_name] = {
                    "scenario_params": params,
                    "ground_truth_summary": parsed.get("ground_truth_summary", ""),
                    "required_topics": parsed.get("required_topics", []),
                    "ideal_queries": parsed.get("ideal_queries", []),
                    "evidence_preview": str(web_snippet)[:1500],
                }
                time.sleep(pause_between_calls)
            except Exception as exc:
                print(f"Benchmark distillation skipped for {city_name}: {exc}")

        output_path.write_text(json.dumps(compiled_benchmarks, indent=2), encoding="utf-8")
        print(f"Saved reference fixtures -> {output_path}")
        return compiled_benchmarks


if __name__ == "__main__":
    load_dotenv()
    GoldReferenceDistiller().distill_all_scenarios()
