import asyncio
import time
# Press Umschalt+F10 to execute it or replace it with your code.
# Press Double Shift to search everywhere for classes, files, tool windows, actions, and settings.
from langchain_ollama import OllamaEmbeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_core.documents import Document

from WebCrawler import scrape_all_documents
from Chunker import chunking

async def create_vector_store(
        chunks: list[Document],
        batch_size: int = 100,
        max_concurrency: int = 2
) -> InMemoryVectorStore:

    """
    Erzeugt Embeddings für die Chunks.

    Die Chunks werden in Batches aufgeteilt.
    Mehrere Batches können parallel an Ollama
    geschickt werden.
    """

    embedding_model = OllamaEmbeddings(
        model="embeddinggemma:latest",
    )

    vector_store = InMemoryVectorStore(
        embedding_model
    )

    # Maximal n parallele Requests
    semaphore = asyncio.Semaphore(
        max_concurrency
    )

    # Chunks in kleinere Batches aufteilen
    batches = [
        chunks[i:i + batch_size]
        for i in range(
            0,
            len(chunks),
            batch_size
        )
    ]

    print()
    print("Starte Embedding...")
    print("Chunks:", len(chunks))
    print("Batch Size:", batch_size)
    print("Anzahl Batches:", len(batches))
    print("Parallele Batches:",max_concurrency)

    start_time = time.perf_counter()

    async def process_batch(
            batch_number: int,
            batch: list[Document],
    ):
        async with semaphore:
            print(
                f"Starte Batch "
                f"{batch_number}/{len(batches)} "
            )

            await vector_store.aadd_documents(
                documents=batch
            )

            print(
                f"Batch {batch_number} fertig"
            )

    tasks = [
        process_batch(
            batch_number=i,
            batch=batch
        )
        for i, batch in enumerate(
            batches,
            start=1
        )
    ]

    await asyncio.gather(*tasks)

    end_time = time.perf_counter()
    duration = end_time - start_time

    print()
    print("Embedding abgeschlossen.")
    print(
        f"Dauer: {duration:.2f} Sekunden"
    )

    print(
        f"Geschwindigkeit: "
        f"{len(chunks) / duration:.2f} "
        f"Chunks/Sekunde"
    )

    return vector_store


async def main():
    # Use a breakpoint in the code line below to debug your script.

    # 1. Web-Crawling
    documents = await scrape_all_documents()

    if documents is None:
        print("Keine Dokumente vorhanden.")
        return

    # 2. Chunking
    chunks = chunking(documents)

    # 3. Embedding + Vector Store
    vector_store = await create_vector_store(
        chunks,
        batch_size=100,
        max_concurrency=2
    )

# Press the green button in the gutter to run the script.
if __name__ == '__main__':
    asyncio.run(main())

# See PyCharm help at https://www.jetbrains.com/help/pycharm/
