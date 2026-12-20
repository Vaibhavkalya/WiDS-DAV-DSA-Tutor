
import _path
import json
import time
from pathlib import Path

from tutor import config
from tutor.corpus import load_corpus, load_questions
from tutor.retrieval.dense import (
    DenseRetriever,
    SentenceTransformerEncoder
)
from tutor.eval.retrieval_metrics import evaluate_retriever


def main():

    chunks = load_corpus(Path(config.CORPUS_PATH))
    questions = load_questions()

    print(f"{len(questions)} questions, {len(chunks)} chunks\n")

    models = [
        {
            "name": "MiniLM",
            "model": "sentence-transformers/all-MiniLM-L6-v2",
            "prefix": ""
        },
        {
            "name": "BGE-small",
            "model": "BAAI/bge-small-en-v1.5",
            "prefix": "Represent this sentence for searching relevant passages: "
        }
    ]

    results = []

    for model in models:

        print("\n" + "=" * 60)
        print(f"Evaluating: {model['name']}")
        print(f"Model: {model['model']}")
        print("=" * 60)

        # Load embedding model
        start = time.perf_counter()

        encoder = SentenceTransformerEncoder(model["model"])

        model_load_time = time.perf_counter() - start

        # Build embedding matrix
        start = time.perf_counter()

        retriever = DenseRetriever(
            chunks,
            encoder,
            cache_dir=config.EMB_CACHE_DIR,
            query_prefix=model["prefix"]
        )

        build_time = time.perf_counter() - start

        # Evaluate retrieval performance
        start = time.perf_counter()

        evaluation = evaluate_retriever(
            retriever,
            questions
        )

        evaluation_time = time.perf_counter() - start

        result = {
            "name": model["name"],
            "model": model["model"],
            "query_prefix": model["prefix"],
            "dimensions": int(retriever.matrix.shape[1]),
            "matrix_shape": list(retriever.matrix.shape),
            "matrix_size_mb": retriever.matrix.nbytes / (1024 ** 2),
            "model_load_time": model_load_time,
            "build_time": build_time,
            "evaluation_time": evaluation_time,
            "avg_query_time_ms": (
                evaluation_time / len(questions)
            ) * 1000,
            "summary": evaluation["summary"],
            "rows": evaluation["rows"]
        }

        results.append(result)

        print(f"\nMatrix shape: {result['matrix_shape']}")
        print(f"Model loading time: {model_load_time:.2f} s")
        print(f"Embedding build time: {build_time:.2f} s")
        print(f"Evaluation time: {evaluation_time:.2f} s")

        for metric, value in result["summary"].items():
            print(f"{metric}: {value:.4f}")

        del retriever
        del encoder

    # Retrieval performance table
    print("\nEmbedding Model Comparison\n")

    print("| model | recall@1 | recall@3 | recall@5 | recall@10 | mrr |")
    print("|---|---|---|---|---|---|")

    for result in results:

        s = result["summary"]

        print(
            f"| {result['name']} "
            f"| {s['recall@1']:.4f} "
            f"| {s['recall@3']:.4f} "
            f"| {s['recall@5']:.4f} "
            f"| {s['recall@10']:.4f} "
            f"| {s['mrr']:.4f} |"
        )

    # Computational efficiency table
    print("\nComputational Efficiency\n")

    print("| model | dimensions | matrix MiB | load (s) | build (s) | query (ms) |")
    print("|---|---|---|---|---|---|")

    for result in results:

        print(
            f"| {result['name']} "
            f"| {result['dimensions']} "
            f"| {result['matrix_size_mb']:.2f} "
            f"| {result['model_load_time']:.2f} "
            f"| {result['build_time']:.2f} "
            f"| {result['avg_query_time_ms']:.2f} |"
        )

    # Save complete experimental results
    config.OUTPUT_DIR.mkdir(exist_ok=True)

    out = config.OUTPUT_DIR / "experiment_embeddings.json"

    out.write_text(
        json.dumps(results, indent=2),
        encoding="utf-8"
    )

    print(f"\nFull report: {out}")


if __name__ == "__main__":
    main()
