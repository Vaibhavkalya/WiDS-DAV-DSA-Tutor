
import _path
import json
from pathlib import Path
from itertools import product

from tutor import config
from tutor.corpus import load_corpus, load_questions
from tutor.retrieval.bm25 import BM25Retriever
from tutor.eval.retrieval_metrics import evaluate_retriever


def main():
    chunks = load_corpus(Path(config.CORPUS_PATH))
    questions = load_questions()

    print(f"{len(questions)} questions, {len(chunks)} chunks\n")

    k1_values = [0.5, 1.0, 1.2, 1.5, 2.0]
    b_values = [0.0, 0.25, 0.5, 0.75, 1.0]

    results = []

    for k1, b in product(k1_values, b_values):
        print(f"Evaluating k1={k1}, b={b}...")

        retriever = BM25Retriever(chunks, k1=k1, b=b)
        evaluation = evaluate_retriever(retriever, questions)

        results.append({
            "k1": k1,
            "b": b,
            "summary": evaluation["summary"],
            "rows": evaluation["rows"]
        })

    # Sort by Recall@5, then MRR
    results.sort(
        key=lambda r: (
            r["summary"]["recall@5"],
            r["summary"]["mrr"]
        ),
        reverse=True
    )

    print("\nBM25 Hyperparameter Tuning Results\n")

    print("| k1 | b | recall@1 | recall@3 | recall@5 | recall@10 | mrr |")
    print("|---|---|---|---|---|---|---|")

    for result in results:
        s = result["summary"]

        print(
            f"| {result['k1']:.2f} "
            f"| {result['b']:.2f} "
            f"| {s['recall@1']:.4f} "
            f"| {s['recall@3']:.4f} "
            f"| {s['recall@5']:.4f} "
            f"| {s['recall@10']:.4f} "
            f"| {s['mrr']:.4f} |"
        )

    best = results[0]

    print("\nBest configuration:")
    print(f"k1 = {best['k1']}")
    print(f"b = {best['b']}")

    for metric, value in best["summary"].items():
        print(f"{metric}: {value:.4f}")

    baseline = next(
        r for r in results
        if r["k1"] == 1.5 and r["b"] == 0.75
    )

    print("\nBaseline configuration (k1=1.5, b=0.75):")

    for metric, value in baseline["summary"].items():
        print(f"{metric}: {value:.4f}")

    print("\nImprovement over baseline:")

    for metric in best["summary"]:
        difference = (
            best["summary"][metric]
            - baseline["summary"][metric]
        )
        print(f"{metric}: {difference:+.4f}")

    config.OUTPUT_DIR.mkdir(exist_ok=True)

    out = config.OUTPUT_DIR / "experiment_bm25.json"

    out.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8"
    )

    print(f"\nFull report: {out}")


if __name__ == "__main__":
    main()
