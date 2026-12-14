"""Stage 2 DeepEval Jury scoring Answer Relevancy, Faithfulness, and dynamic GEval Search Quality."""

from datetime import datetime, timezone
import json
from pathlib import Path
import time
from typing import Any

from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric, GEval
from deepeval.models.base_model import DeepEvalBaseLLM
from deepeval.test_case import LLMTestCase, LLMTestCaseParams, ToolCall
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
import logfire

from eval_harness.batch_synthesizer import GENERATED_ARTIFACTS_FILE
from eval_harness.ground_truth_builder import GOLD_FIXTURE_FILE
from observable_concierge.runtime_env import load_observability_secrets

EXECUTIVE_REPORT_FILE = Path("eval_outputs/reliability_scorecard.md")


class GroqDeepEvalAdapter(DeepEvalBaseLLM):
    """Bridges LangChain-managed Groq judge models into DeepEval's evaluation interface."""

    def __init__(self, chat_model: Any) -> None:
        self._chat_model = chat_model

    def load_model(self) -> Any:
        return self._chat_model

    @staticmethod
    def _strip_markdown_fences(raw_reply: str) -> str:
        if "```json" in raw_reply:
            return raw_reply.split("```json")[1].split("```")[0].strip()
        return raw_reply

    def generate(self, prompt_body: str) -> str:
        reply = str(self._chat_model.invoke(prompt_body).content)
        return self._strip_markdown_fences(reply)

    async def a_generate(self, prompt_body: str) -> str:
        reply_obj = await self._chat_model.ainvoke(prompt_body)
        return self._strip_markdown_fences(str(reply_obj.content))

    def get_model_name(self) -> str:
        return str(getattr(self._chat_model, "model_name", "GroqJudge"))


class ItineraryJuryEvaluator:
    """Scores generated itineraries against Faithfulness, AnswerRelevancy, and GEval Search Quality."""

    def __init__(self, judge_model_id: str = "groq:llama-3.3-70b-versatile") -> None:
        secrets = load_observability_secrets()
        langchain_judge = init_chat_model(
            model=judge_model_id,
            api_key=secrets.groq_jury_key or secrets.groq_primary_key,
            temperature=0,
            max_retries=3,
        )
        self._jury = GroqDeepEvalAdapter(langchain_judge)

    def _build_scorecard_markdown(self, score_rows: list[dict[str, Any]], report_path: Path) -> None:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        lines: list[str] = [
            "# Agentic Observability & DeepEval Reliability Scorecard\n",
            f"- **Generated (UTC)**: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')}",
            "- **Execution Pattern**: Decoupled Generation & Expert Jury Assessment\n",
            "## Summary Matrix\n",
            "| # | Destination | Mean Score | Verdict | Notable Finding |",
            "| :--- | :--- | :--- | :--- | :--- |",
        ]

        for idx, row in enumerate(score_rows, start=1):
            checks = row["metric_records"]
            mean_val = sum(c["score"] for c in checks) / len(checks) if checks else 0.0
            verdict_badge = "PASS" if row["passed_all"] else "FAIL"
            conflict_note = "None"
            for check in checks:
                if not check["passed"]:
                    conflict_note = str(check["rationale"]).split(".")[0]
                    break
            lines.append(
                f"| {idx} | **{row['city']}** | {mean_val:.2f} | {verdict_badge} | {conflict_note} |"
            )

        lines.append("\n## Per-Destination Diagnostic Breakdown\n")
        for row in score_rows:
            lines.append(f"### {row['city']}\n")
            lines.append("| Metric | Score | Judge Rationale |")
            lines.append("| :--- | :--- | :--- |")
            for check in row["metric_records"]:
                mark = "PASS" if check["passed"] else "WARN"
                lines.append(f"| {check['metric_label']} | {mark} ({check['score']:.2f}) | {check['rationale']} |")
            lines.append("")

        report_path.write_text("\n".join(lines), encoding="utf-8")

    def score_saved_runs(
        self,
        runs_file: Path = GENERATED_ARTIFACTS_FILE,
        gold_file: Path = GOLD_FIXTURE_FILE,
        report_file: Path = EXECUTIVE_REPORT_FILE,
    ) -> list[dict[str, Any]]:
        """Evaluate every recorded run from disk and publish Markdown scorecard."""
        if not runs_file.exists():
            raise FileNotFoundError(f"Missing batch run file: {runs_file}. Execute batch_synthesizer first.")

        gold_map: dict[str, Any] = {}
        if gold_file.exists():
            gold_map = json.loads(gold_file.read_text(encoding="utf-8"))

        run_items = json.loads(runs_file.read_text(encoding="utf-8"))
        static_metrics = [
            AnswerRelevancyMetric(threshold=0.7, model=self._jury),
            FaithfulnessMetric(threshold=0.7, model=self._jury),
        ]
        evaluated_summary: list[dict[str, Any]] = []

        with logfire.span("EvalHarness.JuryScoring", case_count=len(run_items)):
            for idx, run_doc in enumerate(run_items):
                city_label = run_doc["scenario_params"]["destination_city"]
                gold_record = gold_map.get(city_label, {})
                ref_truth = gold_record.get("ground_truth_summary", "Reference-free check")
                req_topics = gold_record.get("required_topics", [])
                ideal_q = gold_record.get("ideal_queries", [])

                dynamic_search_eval = GEval(
                    name="Search Intent Coverage",
                    criteria=(
                        f"Evaluate whether web tool calls for {city_label} covered required topics "
                        f"({', '.join(req_topics)}) comparable to queries ({', '.join(ideal_q)})."
                    ),
                    evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.TOOLS_CALLED],
                    model=self._jury,
                    threshold=0.7,
                )

                case_payload = LLMTestCase(
                    input=str(run_doc["scenario_params"]),
                    actual_output=json.dumps(run_doc["structured_plan"]),
                    expected_output=ref_truth,
                    retrieval_context=[str(chunk)[:1000] for chunk in run_doc.get("evidence_chunks", [])],
                    tools_called=[
                        ToolCall(name=tc["name"], input_parameters=tc["args"])
                        for tc in run_doc.get("invoked_tools", [])
                    ],
                )

                metric_records: list[dict[str, Any]] = []
                for metric_obj in [*static_metrics, dynamic_search_eval]:
                    metric_title = (
                        metric_obj.name
                        if isinstance(metric_obj, GEval)
                        else metric_obj.__class__.__name__
                    )
                    with logfire.span(f"Score.{metric_title}", city=city_label):
                        try:
                            metric_obj.measure(case_payload)
                            metric_records.append(
                                {
                                    "metric_label": metric_title,
                                    "score": float(metric_obj.score or 0.0),
                                    "passed": bool((metric_obj.score or 0.0) >= metric_obj.threshold),
                                    "rationale": getattr(metric_obj, "reason", "N/A"),
                                }
                            )
                        except Exception as exc:
                            logfire.error("DeepEval metric measurement failed", metric=metric_title, detail=str(exc))
                        time.sleep(2)

                evaluated_summary.append(
                    {
                        "city": city_label,
                        "metric_records": metric_records,
                        "passed_all": all(item["passed"] for item in metric_records),
                    }
                )
                if idx < len(run_items) - 1:
                    time.sleep(40)

        self._build_scorecard_markdown(evaluated_summary, report_file)
        print(f"Scorecard written -> {report_file}")
        return evaluated_summary


if __name__ == "__main__":
    load_dotenv()
    logfire.configure()
    logfire.instrument_pydantic()
    ItineraryJuryEvaluator().score_saved_runs()
