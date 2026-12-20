
import _path
import json

from tutor import config
from tutor.corpus import load_corpus, load_questions
from tutor.retrieval.bm25 import BM25Retriever
from tutor.retrieval.dense import (
    DenseRetriever,
    SentenceTransformerEncoder,
    HybridRetriever
)
from tutor.eval.retrieval_metrics import evaluate_retriever


def main():

    chunks = load_corpus(config.CORPUS_PATH)
    questions = load_questions()

    print(f"{len(questions)} questions, {len(chunks)} chunks")

    encoder = SentenceTransformerEncoder(
        "sentence-transformers/all-MiniLM-L6-v2"
    )

    dense = DenseRetriever(
        chunks,
        encoder,
        cache_dir=config.EMB_CACHE_DIR
    )

    bm25_default = BM25Retriever(
        chunks, k1=1.5, b=0.75
    )

    bm25_tuned = BM25Retriever(
        chunks, k1=2.0, b=0.75
    )

    retrievers = {
        "bm25_default": bm25_default,
        "bm25_tuned": bm25_tuned,
        "dense": dense,
        "hybrid_default": HybridRetriever(
            bm25_default, dense
        ),
        "hybrid_tuned": HybridRetriever(
            bm25_tuned, dense
        )
    }

    results = {}

    for name, retriever in retrievers.items():

        print(f"Evaluating {name}...")

        results[name] = evaluate_retriever(
            retriever, questions
        )

    print("\n| retriever | recall@1 | recall@3 | recall@5 | recall@10 | mrr |")
    print("|---|---|---|---|---|---|")

    for name, result in results.items():

        s = result["summary"]

        print(
            f"| {name} "
            f"| {s['recall@1']:.4f} "
            f"| {s['recall@3']:.4f} "
            f"| {s['recall@5']:.4f} "
            f"| {s['recall@10']:.4f} "
            f"| {s['mrr']:.4f} |"
        )

    for name, result in results.items():

        misses = [
            r for r in result["rows"]
            if r["recall@5"] < 1.0
        ]

        print(f"\n{name}: {len(misses)} incomplete retrievals")

        for row in misses:

            print(f"  - {row['id']}: {row['question']}")
            print(f"    Gold: {row['gold_docs']}")
            print(f"    Retrieved: {row['retrieved'][:5]}")
            print(f"    Recall@5: {row['recall@5']:.4f}")

    config.OUTPUT_DIR.mkdir(exist_ok=True)

    out = config.OUTPUT_DIR / "experiment_hybrid.json"

    out.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8"
    )

    print(f"\nFull report: {out}")


if __name__ == "__main__":
    main()
