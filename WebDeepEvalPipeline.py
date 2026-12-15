import hashlib
import json
import os
from pathlib import Path

os.environ["DEEPEVAL_PER_ATTEMPT_TIMEOUT_SECONDS_OVERRIDE"] = "177"

from deepeval.models import OllamaModel
from deepeval.synthesizer import Synthesizer

from deepeval.synthesizer.config import EvolutionConfig
from langchain_text_splitters import RecursiveCharacterTextSplitter

SCRIPT_DIR = Path(__file__).resolve().parent
INPUT_FILE = SCRIPT_DIR / "WebRAGQuestions.txt" # "WebRAGQuestions.docx"
CHECKPOINT = SCRIPT_DIR / "web_excerpt_goldens_checkpoint.json"

CHARACTERS_PER_STEP = 5000
MAX_CALLS_PER_EXCERPT = 3


def read_excerpts(path):
    if path.suffix.lower() == ".txt":
        entries = path.read_text(encoding="utf-8-sig").splitlines()

    elif path.suffix.lower() == ".docx":
        from docx import Document
        from docx.table import Table

        entries = []
        for block in Document(path).iter_inner_content():
            if isinstance(block, Table):
                for row in block.rows:
                    entries.append(
                        "\n".join(cell.text.strip() for cell in row.cells)
                    )
            else:
                entries.append(block.text)

    else:
        raise ValueError(f"Use a .txt or .docx file: {path}")

    return [
        (entry_number, entry.strip())
        for entry_number, entry in enumerate(entries, start=1)
        if entry.strip()
    ]


def golden_target(character_count):
    if character_count <= CHARACTERS_PER_STEP:
        return 1
    return 1 + character_count // CHARACTERS_PER_STEP


def save_checkpoint(records):
    temporary_path = CHECKPOINT.with_suffix(".json.tmp")
    temporary_path.write_text(
        json.dumps(records, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    temporary_path.replace(CHECKPOINT)


def main():
    excerpts = read_excerpts(INPUT_FILE)
    if not excerpts:
        raise ValueError(f"No nonempty excerpts found in {INPUT_FILE.name}.")

    records = (
        json.loads(CHECKPOINT.read_text(encoding="utf-8"))
        if CHECKPOINT.exists()
        else {}
    )

    mistral = OllamaModel(
        model="mistral:latest",
        base_url="http://localhost:11434",
        temperature=0,
    )

    synthesizer = Synthesizer(
        model=mistral,
        async_mode=False,
        evolution_config=EvolutionConfig(num_evolutions=0),
    )
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1500,
        chunk_overlap=150,
    )

    total_target = sum(golden_target(len(text)) for _, text in excerpts)
    total_saved = 0

    print(f"Loaded {len(excerpts)} excerpts. Target: {total_target} goldens.")

    for index, (entry_number, text) in enumerate(excerpts, start=1):
        character_count = len(text)
        target = golden_target(character_count)

        excerpt_id = hashlib.sha256(
            f"{INPUT_FILE.name}\n{entry_number}\n{text}".encode("utf-8")
        ).hexdigest()

        record = records.setdefault(
            excerpt_id,
            {
                "source_file": INPUT_FILE.name,
                "entry_number": entry_number,
                "character_count": character_count,
                "context": [text],
                "goldens": [],
            },
        )
        saved = record["goldens"]
        seen_questions = {
            " ".join(item["input"].casefold().split()) for item in saved
        }

        print(
            f"\nExcerpt {index}/{len(excerpts)} | "
            f"{character_count:,} characters | {len(saved)}/{target} saved",
            flush=True,
        )

        passages = splitter.split_text(text)
        used_passages = {
            passage
            for item in saved
            for passage in item.get("context", [])
        }

        # Try a different passage after a failed or duplicate result.
        calls = 0
        for passage in passages:
            if len(saved) >= target or calls >= target * MAX_CALLS_PER_EXCERPT:
                break
            if passage in used_passages:
                continue

            calls += 1
            print(f"Trying passage with {len(passage):,} characters.", flush=True)

            try:
                goldens = synthesizer.generate_goldens_from_contexts(
                    contexts=[[passage]],
                    source_files=[str(INPUT_FILE)],
                    include_expected_output=True,
                    max_goldens_per_context=1,
                )
            except (IndexError, TimeoutError) as error:
                print(f"Call {calls} failed: {type(error).__name__}: {error}")
                continue

            for golden in goldens:
                question = (golden.input or "").strip()
                answer = (golden.expected_output or "").strip()
                question_key = " ".join(question.casefold().split())

                if not question or not answer or question_key in seen_questions:
                    continue

                saved.append({
                    "input": question,
                    "expected_output": answer,
                    "context": [passage],
                })
                seen_questions.add(question_key)
                used_passages.add(passage)
                save_checkpoint(records)

                print(f"Saved {len(saved)}/{target}: {question}", flush=True)
                break

        total_saved += len(saved)
        print(f"Excerpt result: {len(saved)}/{target}")

    print(f"\nTotal saved: {total_saved}/{total_target}")
    print(f"Checkpoint: {CHECKPOINT}")


if __name__ == "__main__":
    main()