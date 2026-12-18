import json
from pathlib import Path

import pandas as pd
from deepeval.dataset import Golden
from deepeval.models import OllamaModel

from answer_quality import build_answer_quality_metric, score_answer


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
#    try:
#        chunks = json.loads(context_cell) if context_cell else []
#    except json.JSONDecodeError as error:
#        raise ValueError(f"Excel cell D{excel_row} contains invalid JSON.") from error

#    if not isinstance(chunks, list) or not all(
#        isinstance(chunk, str) for chunk in chunks
#    ):
#        raise ValueError(f"Excel cell D{excel_row} must contain a list of strings.")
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

rows["score"] = scores
rows["reason"] = reasons

suffix = "_preview" if row_limit is not None else ""
output_file = folder / f"scores_{sheet_name}{suffix}.xlsx"
rows.to_excel(output_file, index=False, engine="openpyxl")
print(f"Saved results to {output_file}")