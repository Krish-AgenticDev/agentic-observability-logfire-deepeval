# 02 — DeepEval Jury Architecture

[`GroqDeepEvalAdapter`](../eval_harness/deepeval_jury.py) adapts `langchain.chat_models.init_chat_model("groq:llama-3.3-70b-versatile")` to DeepEval's synchronous and async evaluation contract while stripping markdown code fences around JSON judge verdicts.

`ItineraryJuryEvaluator` scores three complementary reliability axes:
1. **`AnswerRelevancyMetric`**: Ensures itineraries directly satisfy requested destination constraints.
2. **`FaithfulnessMetric`**: Checks every factual attraction/event against retrieved search excerpts (`collected_evidence`).
3. **`GEval` ("Search Intent Coverage")**: Verifies that tool invocations targeted city-specific seasonal logistics.
