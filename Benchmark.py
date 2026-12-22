import Retrieval
import SimpleMistralBuild
import Evaluate_excel
#import csv

from openpyxl import load_workbook

def load_questions(file_path: str) -> list[dict]:

    workbook = load_workbook(
        file_path,
        read_only=True,
        data_only=True
    )

    # Erstes / aktives Tabellenblatt verwenden
    sheet = workbook.active

    headers = [
        cell.value
        for cell in sheet[1]
    ]

    questions = []

    for row in sheet.iter_rows(
        min_row=2,
        values_only=True
    ):

        if all(value is None for value in row):
            continue

        item = dict(zip(
                headers,
                row
            )
        )

        questions.append(
            item
        )

    workbook.close()

    return questions

def run_benchmark(vector_store, file_path: str):

    questions = load_questions(
        file_path
    )

    print(
        f"{len(questions)} "
        f"Benchmark-Fragen geladen."
    )

    for number, item in enumerate(questions,start=1):

        question = item["question_en"]
        expectet = item["expected_output"]

        print()
        print("=" * 80)

        print(
            f"Benchmark Question "
            f"{number}/{len(questions)}"
        )

        print(
            "Question ID:",
            item["question_id"]
        )

        print(
            "Category:",
            item["category"]
        )

        print(
            "Subcategory:",
            item["subcategory"]
        )

        print(
            "Difficulty:",
            item["difficulty"]
        )

        print()
        print(question)

        print("=" * 80)

        # ---------------------------------
        # 1. Retrieval
        # ---------------------------------

        results = Retrieval.search_documents(
            vector_store,
            question
        )

        # ---------------------------------
        # 2. RAG Generation
        # ---------------------------------

        answer = (
            SimpleMistralBuild
            .answer_question_with_rag(
                question=question,
                results=results,
                model="mistral"
            )
        )

        print()
        print("=" * 80)
        print("Final RAG Answer")
        print("=" * 80)

        print(answer)

        # Run evaluation
        Evaluate_excel.run_evaluation(question,expectet, results, answer)






    print()
    print("Benchmark abgeschlossen.")