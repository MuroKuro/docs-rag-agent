import re
import time

from langchain_text_splitters import (
    RecursiveCharacterTextSplitter
)

from langchain_core.documents import Document

def calculate_prose_ratio(
    text: str
) -> float:

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    if not lines:
        return 0.0

    prose_lines = 0

    for line in lines:

        words = re.findall(
            r"[A-Za-zÄÖÜäöüß]{2,}",
            line
        )

        code_characters = sum(
            line.count(character)
            for character in [
                "{",
                "}",
                "[",
                "]",
                ";",
                "=",
                "&",
                "|"
            ]
        )

        code_patterns = [
            "#include",
            "std::",
            "->",
            "::",
            "public:",
            "private:",
            "protected:",
        ]

        contains_code_pattern = any(
            pattern in line
            for pattern in code_patterns
        )

        if (
            len(words) >= 5
            and code_characters <= 3
            and not contains_code_pattern
        ):
            prose_lines += 1

    return prose_lines / len(lines)


def chunking(
        documents: list[Document],
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        min_prose_ratio: float = 0.50
) -> list[Document]:

    print("Starte Chunking Prozess...")

    start_time = time.perf_counter()

    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap
    )

    # Zuerst ganz normal chunken
    all_chunks = text_splitter.split_documents(
        documents
    )

    print()
    print(
        "Chunks vor Prosa-Filter:",
        len(all_chunks)
    )

    filtered_chunks: list[Document] = []

    removed_chunks = 0

    for chunk in all_chunks:

        prose_ratio = calculate_prose_ratio(
            chunk.page_content
        )

        # Score in Metadata speichern.
        # Sehr hilfreich für spätere Analyse.
        chunk.metadata[
            "prose_ratio"
        ] = prose_ratio

        if prose_ratio >= min_prose_ratio:

            filtered_chunks.append(
                chunk
            )

        else:

            removed_chunks += 1

    end_time = time.perf_counter()
    duration = end_time - start_time

    print()
    print(
        f"Chunking + Filter abgeschlossen: "
        f"Dauer: {duration:.2f} Sekunden"
    )

    print(
        "Anzahl Ausgangsdokumente:",
        len(documents)
    )

    print(
        "Chunk Size:",
        chunk_size
    )

    print(
        "Chunk Overlap:",
        chunk_overlap
    )

    print(
        "Chunks vor Filter:",
        len(all_chunks)
    )

    print(
        "Chunks entfernt:",
        removed_chunks
    )

    print(
        "Chunks nach Filter:",
        len(filtered_chunks)
    )

    if all_chunks:

        removed_percentage = (
            removed_chunks
            / len(all_chunks)
            * 100
        )

        print(
            f"Entfernt: "
            f"{removed_percentage:.2f}%"
        )

    print()

    for i, chunk in enumerate(
        filtered_chunks[:3],
        start=1
    ):
        print()
        print(f"----- CHUNK {i} -----")
        print(
            "Source:",
            chunk.metadata.get("source")
        )
        print(
            "Depth:",
            chunk.metadata.get("depth")
        )

        print(
            "Prose Ratio:",
            f"{chunk.metadata.get('prose_ratio', 0):.2f}"
        )

        print()

        print(
            chunk.page_content[:500]
        )

    return filtered_chunks