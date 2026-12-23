#!/usr/bin/env bash
set -euo pipefail

# DeepEval timeout and retry configuration
export DEEPEVAL_PER_ATTEMPT_TIMEOUT_SECONDS_OVERRIDE=360
export DEEPEVAL_PER_TASK_TIMEOUT_SECONDS_OVERRIDE=420
export DEEPEVAL_RETRY_MAX_ATTEMPTS=1

# Resolve imports and Excel paths relative to this project.
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"

if [[ -n "${PYTHON_BIN:-}" ]]; then
    python_bin="$PYTHON_BIN"
elif [[ -f .venv/Scripts/python.exe && "$OSTYPE" == msys* ]]; then
    python_bin=.venv/Scripts/python.exe
elif [[ -x .venv/bin/python ]]; then
    python_bin=.venv/bin/python
elif command -v python3 >/dev/null; then
    python_bin=python3
else
    python_bin=python
fi

# Both evaluation runners import Answer_quality.py themselves.
# With no arguments, use the workbook and sheet configured in Evaluate_excel.py.
if [[ $# -eq 0 ]]; then
    exec "$python_bin" -u Evaluate_excel.py
fi

# Optional four-sheet workflow: bash run_evaluation.sh answers.xlsx [output_dir]
if [[ $# -gt 2 ]]; then
    echo "Usage: bash run_evaluation.sh [answers.xlsx [output_dir]]" >&2
    exit 2
fi
exec "$python_bin" -u evaluate_and_plot.py "$1" "${2:-results/evaluation}"
