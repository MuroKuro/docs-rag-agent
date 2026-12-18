from deepeval.metrics import GEval
from deepeval.metrics.g_eval import Rubric
from deepeval.test_case import LLMTestCase

try:
    from deepeval.test_case import SingleTurnParams
except ImportError:
    from deepeval.test_case import LLMTestCaseParams as SingleTurnParams


def build_answer_quality_metric(judge_model):
    return GEval(
        name="Technical Answer Quality",
        model=judge_model,
        async_mode=False,
        evaluation_params=[
            SingleTurnParams.INPUT,
            SingleTurnParams.EXPECTED_OUTPUT,
            SingleTurnParams.ACTUAL_OUTPUT,
            SingleTurnParams.RETRIEVAL_CONTEXT,
        ],
        evaluation_steps=[
            "Use Input to identify what the user asks for and any constraints.",
            "Use Expected Output to identify the essential technical facts "
            "or steps. Accept equivalent wording and technically valid alternatives.",
            "Check whether Actual Output answers the question and covers the "
            "essential facts. Penalize errors and omissions according to how "
            "much they affect the user's ability to act on the answer.",
            "Use Retrieval Context, when present, as supplementary evidence "
            "to check specific claims in Actual Output. Ignore irrelevant chunks. "
            "If a chunk conflicts with Expected Output on an essential point, "
            "use Expected Output as the scoring reference and flag the conflict "
            "in the reason for manual review.",
            "An empty Retrieval Context carries no penalty. Award no points "
            "for the mere presence of chunks, citations, or source references. "
            "Grade the answer using the same rubric in every case.",
            "Assign one score. In the reason, state the most consequential "
            "technical strength, error, or omission that determined the score.",
        ],
        rubric=[
            Rubric(score_range=(0, 2), expected_outcome=(
                "The answer is unusable, substantially wrong, or off-topic."
            )),
            Rubric(score_range=(3, 5), expected_outcome=(
                "The answer makes some progress but contains a major technical "
                "error or misses a central requirement."
            )),
            Rubric(score_range=(6, 8), expected_outcome=(
                "The answer is mostly correct and usable, with a meaningful "
                "omission or a limited technical error."
            )),
            Rubric(score_range=(9, 10), expected_outcome=(
                "The answer is technically correct and covers the essential "
                "requirements. Reserve 10 for answers with no material issue."
            )),
        ],
    )


def score_answer(metric, golden, answer, chunks=None):
    if not golden.expected_output or not golden.expected_output.strip():
        raise ValueError(f"Missing expected answer for: {golden.input!r}")

    test_case = LLMTestCase(
        input=golden.input,
        expected_output=golden.expected_output,
        actual_output=answer,
        retrieval_context=[] if chunks is None else list(chunks),
    )
    score = metric.measure(test_case)
    return score, metric.reason