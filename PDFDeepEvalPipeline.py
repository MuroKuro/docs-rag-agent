import hashlib
import json
import os
from pathlib import Path

os.environ["DEEPEVAL_PER_ATTEMPT_TIMEOUT_SECONDS_OVERRIDE"] = "177"

from deepeval.models import OllamaModel
from deepeval.synthesizer import Synthesizer
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

PDF_DIR = Path("C:/Users/Murat/Documents/Studie/Reza")
PDF_NAMES = [
    "massively parallel.pdf",
    "Lennard-Jones.pdf",
    "phdThesis.pdf",
    "Steffen Seckler.pdf",
    "thesisBSc.pdf",
]

GOLDENS_PER_PDF = 10
CHECKPOINT = Path(__file__).resolve().with_name("goldens_checkpoint.json")


def save_checkpoint(records):
    # Replace the previous checkpoint only after writing the new one.
    temporary_path = CHECKPOINT.with_suffix(".json.tmp")
    temporary_path.write_text(
        json.dumps(records, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    temporary_path.replace(CHECKPOINT)


def main():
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
    synthesizer = Synthesizer(model=mistral, async_mode=False)
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1500,
        chunk_overlap=150,
    )

    total = 0

    for pdf_name in PDF_NAMES:
        pdf_path = PDF_DIR / pdf_name
        print(f"\n=== {pdf_name} ===", flush=True)

        if not pdf_path.is_file():
            print(f"File not found: {pdf_path}")
            continue

        candidates = []
        for page_number, page in enumerate(PdfReader(pdf_path).pages, start=1):
            page_text = (page.extract_text() or "").strip()
            for chunk_number, chunk in enumerate(
                splitter.split_text(page_text), start=1
            ):
                fingerprint = hashlib.sha256(chunk.encode("utf-8")).hexdigest()
                excerpt_id = f"{pdf_name}:{page_number}:{chunk_number}:{fingerprint}"
                candidates.append((excerpt_id, page_number, chunk))

        if not candidates:
            print("No extractable text.")
            continue

        # Try excerpts spread across the PDF, then use the rest as backups.
        first_pass_count = min(GOLDENS_PER_PDF, len(candidates))
        preferred = [
            (2 * index + 1) * len(candidates) // (2 * first_pass_count)
            for index in range(first_pass_count)
        ]
        preferred_set = set(preferred)
        order = preferred + [
            index for index in range(len(candidates)) if index not in preferred_set
        ]

        completed = sum(excerpt_id in records for excerpt_id, _, _ in candidates)
        print(
            f"Already saved: {completed}/{GOLDENS_PER_PDF}. "
            f"Available excerpts: {len(candidates)}.",
            flush=True,
        )

        for index in order:
            if completed >= GOLDENS_PER_PDF:
                break

            excerpt_id, page_number, chunk = candidates[index]
            if excerpt_id in records:
                continue

            print(
                f"Trying excerpt {index + 1}/{len(candidates)} "
                f"(PDF page {page_number})...",
                flush=True,
            )

            try:
                goldens = synthesizer.generate_goldens_from_contexts(
                    contexts=[[chunk]],
                    source_files=[str(pdf_path)],
                    include_expected_output=True,
                    max_goldens_per_context=1,
                )
            except (IndexError, TimeoutError) as error:
                print(f"Skipping excerpt after {type(error).__name__}: {error}")
                continue

            golden = next(
                (
                    item
                    for item in goldens
                    if (item.input or "").strip()
                    and (item.expected_output or "").strip()
                ),
                None,
            )

            if golden is None:
                print("No usable question and expected answer. Trying another excerpt.")
                continue

            records[excerpt_id] = {
                "source_file": pdf_name,
                "pdf_page": page_number,
                "input": golden.input,
                "expected_output": golden.expected_output,
                "context": [chunk],
            }
            save_checkpoint(records)
            completed += 1

            print(f"Saved {completed}/{GOLDENS_PER_PDF}")
            print(f"Question: {golden.input}")
            print(f"Expected answer: {golden.expected_output}")

        total += completed
        print(f"{pdf_name}: {completed}/{GOLDENS_PER_PDF} saved.")

    print(f"\nTotal saved: {total}/{len(PDF_NAMES) * GOLDENS_PER_PDF}")
    print(f"Checkpoint: {CHECKPOINT}")


if __name__ == "__main__":
    main()