import asyncio
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
from crawl4ai.processors.pdf import PDFCrawlerStrategy, PDFContentScrapingStrategy

PDF_FILES = [
    r"C:\Users\Murat\Documents\Studie\Reza\massively parallel.pdf",
    r"C:\Users\Murat\Documents\Studie\Reza\Lennard-Jones.pdf",
    r"C:\Users\Murat\Documents\Studie\Reza\phdThesis.pdf",
    r"C:\Users\Murat\Documents\Studie\Reza\Steffen Seckler.pdf",
    r"C:\Users\Murat\Documents\Studie\Reza\thesisBSc.pdf"
]

async def main():
    # Initialize the PDF crawler strategy
    pdf_crawler_strategy = PDFCrawlerStrategy()

    # PDFCrawlerStrategy must be paired with PDFContentScrapingStrategy —
    # the scraping strategy is what actually downloads and extracts the PDF
    pdf_scraping_strategy = PDFContentScrapingStrategy()
    run_config = CrawlerRunConfig(scraping_strategy=pdf_scraping_strategy)

    # Hier werden alle erfolgreichen Ergebnisse gesammelt
    results = []

    async with AsyncWebCrawler(crawler_strategy=pdf_crawler_strategy) as crawler:

        for pdf_file in PDF_FILES:

            print(" ")
            print("=" * 80)
            print(f"Attempting to process PDF: {pdf_file}")
            print("=" * 80)

            result = await crawler.arun(url=pdf_file,config=run_config)

            if result.success:
                print(f"Successfully processed PDF: {result.url}")
                print(f"Metadata Title: {result.metadata.get('title', 'N/A')}")

                # Ergebnis zur gemeinsamen Liste hinzufügen
                results.append(result)

                # Further processing of result.markdown, result.media, etc.
                # would be done here, based on what PDFContentScrapingStrategy extracts.
                if result.markdown and hasattr(result.markdown, 'raw_markdown'):
                    #print(f"Extracted text (first 200 chars): {result.markdown.raw_markdown[:200]}...")
                    #print(f"Extracted text {result.markdown}")
                    print( "Extracted text length:", len(result.markdown.raw_markdown))
                else:
                    print("No markdown (text) content extracted.")
            else:
                print(f"Failed to process PDF: {result.error_message}")

        # --------------------------------------------------
        # Zusammenfassung
        # --------------------------------------------------

        print()
        print("=" * 80)
        print("PDF Crawling completed")
        print("=" * 80)

        print("PDF files given:", len(PDF_FILES))

        print("Successful results:",len(results))

        # Beispiel: Ergebnisse anzeigen
        for number, result in enumerate(
            results,
            start=1
        ):

            print()
            print(f"----- RESULT {number} -----")

            print("Source:",result.url)

            print("Title:", result.metadata.get("title","N/A"))

    return results

if __name__ == "__main__":
    asyncio.run(main())


