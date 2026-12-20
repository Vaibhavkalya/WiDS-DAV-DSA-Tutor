"""Task 2: keyword search, built from scratch.

Level 1: tokenize + overlap_score  -> "how many question words appear in this chunk?"
Level 2: BM25                      -> the three common-sense rules, as a formula
Level 3: BM25 with a fast matrix version + tuning k1 and b (see task2 Level 3)
"""
from __future__ import annotations

import math
import re
from collections import Counter

import numpy as np

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "of", "to", "in", "on", "for",
    "and", "or", "it", "this", "that", "with", "as", "by", "at", "from", "we", "you", "i",
    "how", "what", "why", "when", "which", "do", "does", "can", "if", "then", "so", "its",
    "there", "their", "these", "those", "will", "would", "should", "into", "than", "not", "but",
    "me", "my", "our", "us", "use", "using",
}


# ----------------------------------------------------------------------------
# Level 1
# ----------------------------------------------------------------------------
def tokenize(text: str) -> list[str]:
    """Turn text into a list of lowercase word tokens.

    - lowercase everything
    - a token is a run of letters/digits (regex [a-z0-9]+); everything else separates tokens
    - drop tokens that are in STOPWORDS
    tokenize("What is the Fenwick tree? O(log n)!") -> ["fenwick", "tree", "o", "log", "n"]
    """
    text = text.lower()
    words = re.findall(r"[a-z0-9]+", text)
    tokens = []
    for word in words:
        if word not in STOPWORDS:
            tokens.append(word)
    return tokens

def overlap_score(query_tokens: list[str], doc_tokens: list[str]) -> int:
    """The simplest possible search score: how many DISTINCT query words appear in the doc."""
    query_set = set(query_tokens)
    doc_set = set(doc_tokens)
    common_words = query_set & doc_set
    return len(common_words)


# ----------------------------------------------------------------------------
# Level 2
# ----------------------------------------------------------------------------
class BM25:
    """BM25 scoring over a list of tokenized documents.

    For a query q and a document d:
        score(q, d) = sum over each query token t of   idf(t) * tf_part(t, d)

        idf(t)      = ln(1 + (N - df(t) + 0.5) / (df(t) + 0.5))       # rule 1: rare words matter more
        tf_part     = tf * (k1 + 1) / (tf + k1 * (1 - b + b * len(d) / avgdl))
                      # rule 2: repeats help, but less and less  (controlled by k1)
                      # rule 3: long documents don't win just by being long (controlled by b)
    where
        N      = number of documents
        df(t)  = number of documents containing t at least once
        tf     = how many times t occurs in d
        avgdl  = average document length (in tokens)
    A query token that appears twice in the query counts twice.
    """

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b

    def fit(self, docs_tokens: list[list[str]]) -> "BM25":
        """Precompute everything that does not depend on the query."""
        # 1. Total number of documents
        self.N = len(docs_tokens)
        # 2. Length of every document
        self.doc_lens = np.array([len(doc) for doc in docs_tokens])
        # 3. Average document length
        self.avgdl = np.mean(self.doc_lens)
        # 4. Term frequencies of every document
        self.tfs = []
        for doc in docs_tokens:
            self.tfs.append(Counter(doc))
        # 5. Document frequency of every word
        self.df = {}
        for doc_tf in self.tfs:
            for word in doc_tf:
                if word in self.df:
                    self.df[word] += 1
                else:
                    self.df[word] = 1
        # 6. IDF of every word
        self.idf = {}
        for word in self.df:
            df = self.df[word]
            self.idf[word] = self._idf(df)
        return self

    def _idf(self, df: int) -> float:
        numerator = self.N - df + 0.5
        denominator = df + 0.5
        return math.log(1 + numerator / denominator)

    def score(self, query_tokens: list[str]) -> np.ndarray:
        """Return an array of length N with the BM25 score of every document."""
        scores = np.zeros(self.N)
        for t in query_tokens:
            if t not in self.idf:
                continue
            idf = self.idf[t]
            for i in range(self.N):
                tf = self.tfs[i][t]
                if tf == 0:
                    continue
                doc_len = self.doc_lens[i]
                numerator = tf * (self.k1 + 1)
                denominator = tf + self.k1 * (1 - self.b + self.b * doc_len / self.avgdl)
                contribution = idf * numerator / denominator
                scores[i] += contribution
        return scores


    def top_k(self, query_tokens: list[str], k: int = 5) -> list[tuple[int, float]]:
        """Indices and scores of the k best documents, best first (ties: lower index first)."""
        if k <= 0:
            return []
        
        scores = self.score(query_tokens)
        indices = list(range(self.N))
        sorted_indices = sorted(indices,key=lambda i: (-scores[i], i))
        top_indices = sorted_indices[:k]
        results = []

        for i in top_indices:
            results.append((i, float(scores[i])))

        return results

# ----------------------------------------------------------------------------
# Wrapper used by the rest of the project (given)
# ----------------------------------------------------------------------------
class BM25Retriever:
    name = "bm25"

    def __init__(self, chunks, k1: float = 1.5, b: float = 0.75):
        self.chunks = chunks
        self.bm25 = BM25(k1, b).fit([tokenize(c.index_text()) for c in chunks])

    def search(self, query: str, k: int = 5):
        """Return [(chunk, score), ...] best first."""
        return [(self.chunks[i], s) for i, s in self.bm25.top_k(tokenize(query), k)]
