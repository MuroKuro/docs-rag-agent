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

# Run the complete pipeline in one Python process.
"$python_bin" -u - <<'PYTHON'
import asyncio
import inspect
from pathlib import Path

import WebCrawler
import PDFCrawler
import Chunker
import Embedder
import Retrieval
import Benchmark
import SimpleMistralBuild


async def main():
    if not Path("Testfragen.xlsx").is_file():
        raise FileNotFoundError("Place Testfragen.xlsx beside run_experiment.sh")

    print("[1/4] Loading web pages and PDFs")
    documents = await WebCrawler.scrape_all_documents()

    print("[2/4] Splitting documents")
    chunks = Chunker.chunking(
        documents, chunk_size=1000, chunk_overlap=200, min_prose_ratio=0.5
    )
    if not chunks:
        raise RuntimeError("No chunks passed the prose filter.")

    print("[3/4] Creating the vector store")
    vector_stats = await Embedder.create_vector_store(
        chunks, batch_size=100, max_concurrency=2
    )

    print("[4/4] Running the benchmark")
    result = Benchmark.run_benchmark(vector_stats, "Testfragen.xlsx")
    if inspect.isawaitable(result):
        await result
    print("Benchmark finished.")


asyncio.run(main())
PYTHON
