import time

from ollama import chat


def create_context(results) -> str:
    """
    Erstellt aus den Retrieval-Ergebnissen
    einen strukturierten Kontext für das LLM.

    results enthält:
    [
        (Document, score),
        (Document, score),
        (Document, score)
    ]
    """

    context_parts = []

    for rank, (document, score) in enumerate(
        results,
        start=1
    ):

        source = document.metadata.get(
            "source",
            "Unknown source"
        )

        source_type = document.metadata.get(
            "source_type",
            "unknown"
        )

        title = document.metadata.get(
            "title",
            ""
        )

        context_part = f"""
--- CONTEXT CHUNK {rank} ---

Source: {source}
Source Type: {source_type}
Title: {title}

Content:
{document.page_content}
"""

        context_parts.append(
            context_part
        )

    context = "\n".join(
        context_parts
    )

    return context


def answer_question_with_rag(
        question: str,
        results,
        model: str = "mistral"
) -> str:
    """
    Übergibt die ursprüngliche Frage zusammen
    mit den durch Retrieval gefundenen Chunks
    an Mistral.
    """

    context = create_context(
        results
    )

    system_prompt = """
You are an assistant for the molecular dynamics
simulation software ls1-MarDyn.

Answer the user's question using only the information
contained in the provided retrieved context.

Rules:
- Do not invent information.
- Do not use unsupported assumptions.
- If the retrieved context does not contain enough
  information to answer the question, explicitly say so.
- Prefer precise technical information from the context.
- When possible, mention which context chunk supports
  your answer.
"""

    user_prompt = f"""
QUESTION:
{question}

RETRIEVED CONTEXT:
{context}

Using the retrieved context above, answer the question.
"""

    print()
    print("Starte Mistral RAG Generation...")

    start_time = time.perf_counter()

    response = chat(
        model=model,

        messages=[
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],

        options={
            "temperature": 0
        }
    )

    end_time = time.perf_counter()

    duration = (
        end_time
        - start_time
    )

    answer = response.message.content

    print()
    print("RAG Answer:")
    print("-----------")
    print(answer)

    print()
    print(
        f"Generation abgeschlossen. "
        f"Dauer: {duration:.2f} Sekunden"
    )

    return answer