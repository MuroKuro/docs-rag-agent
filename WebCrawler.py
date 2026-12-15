import asyncio
import time

from pathlib import Path

from crawl4ai import (
    AsyncWebCrawler,
    BrowserConfig,
    CrawlerRunConfig,
    CacheMode,
)

from crawl4ai.deep_crawling import BFSDeepCrawlStrategy
from crawl4ai.content_scraping_strategy import (
    LXMLWebScrapingStrategy
)

from crawl4ai.processors.pdf import (
    PDFCrawlerStrategy,
    PDFContentScrapingStrategy,
)

from langchain_core.documents import Document

import PDFCrawler

LS1_URL = "https://ls1mardyn.github.io/ls1-mardyn/"

# ---------------------------------------------------------
# PDF-Quellen
# ---------------------------------------------------------

PDF_SOURCES = [
    r"C:\Users\Murat\Documents\Studie\Reza\massively parallel.pdf",

    # Weitere PDFs später einfach ergänzen:
    # r"C:\Users\Murat\Documents\Studie\paper2.pdf",
    # r"C:\Users\Murat\Documents\Studie\paper3.pdf",

    # Auch Online-PDFs sind möglich:
    # "https://example.com/paper.pdf",
]


# ---------------------------------------------------------
# Hilfsfunktion: URL-Filter
# ---------------------------------------------------------

def is_relevant_url(url: str) -> bool:
    """
    Filtert typische Doxygen-/Source-Code-Seiten heraus.
    """

    blocked_patterns = [
        "_source.html",
        "_source.html",
        "_8h.html",
        "_8hpp.html",
        "_8cpp.html",
        "_8cc.html",
        "_8c.html",

        "functions_",
        "functions.html",
        "globals_",
        "globals.html",
        "class",
        "struct",
        "namespace",
        "dir_",
        "files.html",
        "annotated.html",
        "hierarchy.html",
    ]

    url_lower = url.lower()

    return not any(
        pattern.lower() in url_lower
        for pattern in blocked_patterns
    )


# ---------------------------------------------------------
# Hilfsfunktion: Markdown aus CrawlResult holen
# ---------------------------------------------------------

def extract_markdown(result) -> str:
    """
    Extrahiert den Markdown-Text einheitlich aus
    einem Crawl4AI-Ergebnis.
    """

    markdown_result = result.markdown

    if not markdown_result:
        return ""

    if hasattr(markdown_result,"raw_markdown"):
        return markdown_result.raw_markdown

    return str(markdown_result)


# =========================================================
# WEB CRAWLER
# =========================================================

async def scrape_ls1_pages() -> list[Document]:
    """
    Führt einen Deep Crawl der LS1-Dokumentation durch
    und gibt jede erfolgreich gecrawlte Webseite
    als eigenes LangChain Document zurück.
    """

    print()
    print("========================================")
    print("Starte Crawl4AI Web Deep Crawl...")
    print("========================================")

    start_time = time.perf_counter()

    browser_config = BrowserConfig(
        headless=True
    )

    run_config = CrawlerRunConfig(

        deep_crawl_strategy=BFSDeepCrawlStrategy(
            max_depth=2,
            include_external=False,

            # Während Entwicklung eventuell aktivieren:
            # max_pages=1
        ),

        scraping_strategy=LXMLWebScrapingStrategy(),

        # Kleine Navigations-/UI-Blöcke ignorieren
        word_count_threshold=10,

        # Typische Seitenelemente nicht in den Text übernehmen
        excluded_tags=[
            "nav",
            "footer",
            "header",
            "form"
        ],

        exclude_external_links=True,
        exclude_external_images=True,

        verbose=True,
        cache_mode=CacheMode.BYPASS
    )

    async with AsyncWebCrawler(
        config=browser_config
    ) as crawler:

        results = await crawler.arun(
            url=LS1_URL,
            config=run_config
        )

    end_time = time.perf_counter()

    duration = (end_time - start_time)

    print()
    print(
        f"Web Crawl abgeschlossen: "
        f"{len(results)} Seiten gefunden."
    )

    print(
        f"Dauer: {duration:.2f} Sekunden"
    )

    documents: list[Document] = []

    filtered_urls = 0

    for result in results:

        if not result.success:

            print(
                "Fehlgeschlagene Seite:",
                result.url
            )

            continue

        # Doxygen-/Source-Code Seiten entfernen
        if not is_relevant_url(
            result.url
        ):

            filtered_urls += 1
            continue

        markdown = extract_markdown(
            result
        )

        # Leere Inhalte überspringen
        if not markdown.strip():
            continue

        document = Document(

            page_content=markdown,

            metadata={
                "source": result.url,

                # Wichtig für spätere Analyse
                "source_type": "web",

                "type": "LS1 web documentation",

                "depth": result.metadata.get(
                    "depth",
                    0
                )
            }
        )

        documents.append(
            document
        )

    print()
    print(
        f"Durch URL-Filter entfernt: "
        f"{filtered_urls}"
    )

    print(
        f"Web Documents für RAG: "
        f"{len(documents)}"
    )

    return documents


# =========================================================
# PDF CRAWLER
# =========================================================

async def scrape_pdf_documents(
        pdf_sources: list[str]
) -> list[Document]:
    """
    Crawlt lokale oder online verfügbare PDF-Dateien.

    Jede PDF wird als eigenes LangChain Document
    zurückgegeben.
    """

    print()
    print("========================================")
    print("Starte Crawl4AI PDF Crawl...")
    print("========================================")

    start_time = time.perf_counter()

    documents: list[Document] = []

    pdf_crawler_strategy = (
        PDFCrawlerStrategy()
    )

    pdf_scraping_strategy = (
        PDFContentScrapingStrategy(
            extract_images=False
        )
    )

    run_config = CrawlerRunConfig(
        scraping_strategy=pdf_scraping_strategy
    )

    async with AsyncWebCrawler(
        crawler_strategy=pdf_crawler_strategy
    ) as crawler:

        for original_source in pdf_sources:

            # WICHTIG:
            # vorerst lokalen Windows-Pfad direkt verwenden
            pdf_source = original_source

            print()
            print(
                "Verarbeite PDF:",pdf_source)

            result = await crawler.arun(
                url=pdf_source,
                config=run_config
            )

            if not result.success:

                print(
                    "PDF konnte nicht verarbeitet werden:"
                )

                print(
                    result.error_message
                )

                continue

            markdown = extract_markdown(
                result
            )

            if not markdown.strip():

                print(
                    "PDF enthält keinen "
                    "extrahierbaren Text."
                )

                continue

            title = result.metadata.get(
                "title",
                Path(original_source).name
            )

            document = Document(

                page_content=markdown,

                metadata={
                    # Den menschenlesbaren Originalpfad
                    # als Quelle speichern
                    "source": original_source,

                    "source_type": "pdf",

                    "type": "LS1 PDF documentation",

                    "title": title
                }
            )

            documents.append(
                document
            )

            print(
                f"PDF erfolgreich verarbeitet: "
                f"{title}"
            )

            print(
                f"Extrahierte Zeichen: "
                f"{len(markdown)}"
            )

    end_time = time.perf_counter()

    duration = (
        end_time
        - start_time
    )

    print()
    print(
        f"PDF Crawl abgeschlossen."
    )

    print(
        f"PDF Documents erstellt: "
        f"{len(documents)}"
    )

    print(
        f"Dauer: "
        f"{duration:.2f} Sekunden"
    )

    return documents


# =========================================================
# WEB + PDF ZUSAMMENFÜHREN
# =========================================================

async def scrape_all_documents() -> list[Document]:
    """
    Lädt sowohl die LS1-Webdokumentation als auch
    die angegebenen PDF-Dokumente und führt beide
    Quellen zu einer gemeinsamen Document-Liste zusammen.
    """
    gesamteZeichen = int

    print()
    print("========================================")
    print("Starte Laden aller Wissensquellen")
    print("========================================")

    start_time = time.perf_counter()

    # 1. Webseiten
    web_documents = await scrape_ls1_pages()

    # 2. PDFs
    pdf_documents = await scrape_pdf_documents(
        PDFCrawler.PDF_FILES
    )

    # 3. Beide Listen zusammenführen
    all_documents = (
        web_documents
        + pdf_documents
    )

    end_time = time.perf_counter()

    duration = (
        end_time
        - start_time
    )

    print()
    print("========================================")
    print("Alle Quellen geladen")
    print("========================================")

    print(
        "Web Documents:",
        len(web_documents)
    )

    print(
        "PDF Documents:",
#        len(pdf_documents)
    )

    print(
        "Documents insgesamt:",
        len(all_documents)
    )

#    for i, document in enumerate (all_documents):
#        gesamteZeichen += int(len(document.page_content))

    print(all_documents)
#    print("Gesamte Zeichen: " + gesamteZeichen)

    print(
        f"Gesamtdauer: "
        f"{duration:.2f} Sekunden"
    )

    return all_documents


# =========================================================
# TEST / MAIN
# =========================================================

async def main():

    documents = await scrape_all_documents()

    print()
    print(
        "Anzahl Documents:",
        len(documents)
    )

    for i, document in enumerate(documents[:5],start=1):

        print()
        print(f"----- DOCUMENT {i} -----")

        print("Source:",document.metadata.get("source"))

        print("Source Type:", document.metadata.get("source_type"))

        print("Zeichen:", len(document.page_content))

        print()

        print(document.page_content[:500])


if __name__ == "__main__":
    asyncio.run(main())