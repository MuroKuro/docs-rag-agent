import asyncio
import time
from langchain_core.vectorstores import InMemoryVectorStore

from WebCrawler import scrape_all_documents
from Chunker import chunking
from Embedder import create_vector_store

def search_documents(
    vector_store: InMemoryVectorStore,
    query: str
):
    """
    Sucht die drei ähnlichsten Chunks.
    """
    print("Starte Retrieval Prozess...")

    start_time = time.perf_counter()

    results = vector_store.similarity_search_with_score(
        query=query,
        k=3
    )

    print()
    print("Query:")
    print(query)

    print()
    print("Top Retrieval Results:")
    print("----------------------")

    for i, (document, score) in enumerate(
            results,
            start=1
    ):
        print()
        print(f"Result {i}")
        print("Score:", score)
        print("Source:", document.metadata.get("source"))
        print()
        print(document.page_content[:700])

    end_time = time.perf_counter()
    duration = end_time - start_time

    print(
        f"Retrieval abgeschlossen. "
        f"Dauer: {duration:.2f} Sekunden"
    )

    return results


async def main():
    """
    Führt die komplette Pipeline aus.
    """

    query = "How can I change the droplet size?"

    # 1. Web-Crawling
    document = await scrape_all_documents()

    if document is None:
        print("Kein Dokument vorhanden. Pipeline beendet.")
        return

    # 2. Chunking
    chunks = chunking(document)

    # 3. Embedding + Vector Store
    vector_store = await create_vector_store(
        chunks
    )

    # 4. Retrieval
    search_documents(
        vector_store=vector_store,
        query=query
    )


if __name__ == "__main__":
    asyncio.run(main())