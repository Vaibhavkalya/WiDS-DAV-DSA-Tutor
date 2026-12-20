import _path
import json

from tutor import config
from tutor.corpus import load_corpus
from tutor.retrievers import make_retriever


def main():

    chunks = load_corpus(config.CORPUS_PATH)

    path = config.OUTPUT_DIR / "experiment_hybrid.json"

    results = json.loads(
        path.read_text(encoding="utf-8")
    )

    rows = results["hybrid_default"]["rows"]

    misses = [
        row for row in rows
        if row["recall@5"] < 1.0
    ]

    retriever = make_retriever("hybrid", chunks)

    print(f"Total questions: {len(rows)}")
    print(f"Incomplete retrievals: {len(misses)}")

    for row in misses:

        print("\n" + "=" * 80)

        print(f"Question ID: {row['id']}")
        print(f"Question: {row['question']}")
        print(f"Gold articles: {row['gold_docs']}")
        print(f"Recall@5: {row['recall@5']:.4f}")

        retrieved = retriever.search(
            row["question"], k=10
        )

        print("\nRetrieved chunks:")

        for rank, (chunk, score) in enumerate(
            retrieved, start=1
        ):

            relevant = chunk.doc in row["gold_docs"]

            print("\n" + "-" * 60)
            print(f"Rank: {rank}")
            print(f"Chunk ID: {chunk.id}")
            print(f"Article: {chunk.doc}")
            print(f"Score: {score:.6f}")
            print(f"Relevant: {relevant}")

            if rank <= 5:
                print(f"Content:\n{chunk.index_text()[:1000]}")

        retrieved_docs = {
            chunk.doc for chunk, _ in retrieved[:5]
        }

        missing_docs = (
            set(row["gold_docs"]) - retrieved_docs
        )

        print("\nMissing gold articles:")

        for doc in sorted(missing_docs):
            print(f"  - {doc}")


if __name__ == "__main__":
    main()