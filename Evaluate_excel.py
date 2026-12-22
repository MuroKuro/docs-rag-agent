import json
from pathlib import Path

import pandas as pd
from deepeval.dataset import Golden
from deepeval.models import OllamaModel

from Answer_quality import build_answer_quality_metric, score_answer


folder = Path(__file__).resolve().parent
workbook = folder / "Testfragen.xlsx"
sheet_name = "Tabelle1"
row_limit = 1  # Set too None to evaluate all rows.

rows = pd.read_excel(
    workbook,
    sheet_name=sheet_name,
    usecols="D:G",
    dtype=str,
    keep_default_na=False,
    nrows=row_limit,
    engine="openpyxl",
)

judge_model = OllamaModel(
    model="mistral:latest",
    base_url="http://localhost:11434",
    temperature=0,
)
metric = build_answer_quality_metric(judge_model)

scores = []
reasons = []

for excel_row, (_, row) in enumerate(rows.iterrows(), start=2):
    golden = Golden(
        input=row["question_en"],
        expected_output=row["expected_output"],
    )

    context_cell = row["context"].strip()
    chunks = [context_cell] if context_cell and context_cell != "[]" else []

    print(f"Evaluating Excel row {excel_row}...", flush=True)

    score, reason = score_answer(
        metric=metric,
        golden=golden,
        answer=row["actual_output"],
        chunks=chunks,
    )

    scores.append(score)
    reasons.append(reason)
    print(f"Score: {score:.2f}", flush=True)

def run_evaluation(question, expectedanswer, contextanswer, actualanswer):
    scores1 = []
    reasons1 = []

    judge_model1 = OllamaModel(
        model="mistral:latest",
        base_url="http://localhost:11434",
        temperature=0,
    )
    metric1 = build_answer_quality_metric(judge_model1)

    golden1 = Golden(
        input=question,
        expected_output=expectedanswer,
    )

    contextcell = str(contextanswer)
    chunksofcontext = [contextcell] if contextcell and contextcell != "[]" else []

    score1, reason1 = score_answer(
        metric=metric1,
        golden=golden1,
        answer=actualanswer,
        chunks=chunksofcontext,
    )

    scores1.append(score1)
    reasons1.append(reason1)
    print(f"Score: {score1:.2f}", flush=True)
    print(f"Reason: {reason1}", flush=True)

rows["score"] = scores
rows["reason"] = reasons

suffix = "_preview" if row_limit is not None else ""
output_file = folder / f"scores_{sheet_name}{suffix}.xlsx"
rows.to_excel(output_file, index=False, engine="openpyxl")
print(f"Saved results to {output_file}")