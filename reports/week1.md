# Week 1 Report: Vaibhav Kalya (Vaibhavkalya)


## Setup
- LLM provider and model: Groq — openai/gpt-oss-120b
- Embedding model: sentence-transformers/all-MiniLM-L6-v2
- Levels completed per task: T0: 1–2; T1: 1–3; T2: 1–2; T3: 1–3; T4: 1–3; T5: 1-2.

## Task 0: First LLM call
### Best hallucination caught (question / LLM answer / correct answer / why it went wrong):

**Question:** Can Dijkstra's algorithm handle negative edge weights if the graph contains no negative weight cycles? Explain your reasoning.

**LLM answer:** The model correctly stated that Dijkstra's algorithm is not guaranteed to work with negative edge weights. However, it provided the following graph as a counterexample:

- S → A: 2
- A → B: 2
- S → B: −3

On manually executing Dijkstra's algorithm, the distances obtained were A = 2 and B = −3, which are also the actual shortest-path distances. Therefore, the example does not demonstrate the failure of Dijkstra's algorithm.

**Correct answer:** A valid counterexample for standard Dijkstra with finalised vertices is:

- S → A: 5
- A → B: −4
- S → B: 2

Dijkstra settles B with distance 2 before processing A. However, the actual shortest path to B is S → A → B, with total weight 1.

**Why it went wrong:** The model understood the theoretical limitation of Dijkstra's algorithm but apparently failed to verify whether its constructed counterexample demonstrated that limitation.

### What changing the system prompt did:

I asked the same question, "Explain two pointers", using three different system prompts.

| System prompt | Observation |
|---|---|
| Default DSA tutor | Detailed explanation covering multiple patterns, but the response was incomplete. |
| First-year tutor with a five-sentence limit | Concise and complete explanation with a correct numerical example. |
| Pirate | Successfully changed the tone and vocabulary while retaining the main technical concepts, but the response was incomplete. |

This experiment showed that system prompts can influence the tone, length, structure and level of detail of an answer without changing the model.

### *(Level 3)* average latency, tokens per call, temperature experiment: To be done

## Task 1: Corpus and chunking

### Corpus statistics

| Metric | Fixed-size (L1) | Heading-based (L2) | Heading-based with size rules (L3, original) | Final improved corpus |
|---|---:|---:|---:|---:|
| Articles | 164 | 164 | 164 | 164 |
| Total chunks | 1858 | 1048 | 1124 | 1123 |
| Minimum size | 108 | 31 | 62 | 62 |
| Median size | 1000 | 966 | 1193 | 1195 |
| Maximum size | 1000 | 15775 | 7061 | 7061 |
| Below 300 characters | 34 | 132 | 16 | 16 |
| 300–999 characters | 130 | 403 | 455 | 454 |
| 1000–2499 characters | 1694 | 361 | 637 | 637 |
| 2500+ characters | 0 | 152 | 16 | 16 |

All chunk sizes are measured in characters. For fixed-size chunking, I used a chunk size of 1000 characters with an overlap of 100 characters.

Heading-based chunking reduced the number of chunks by approximately 43.6% compared to fixed-size chunking. However, it produced some extremely small and large chunks.

After implementing the merging and splitting rules in Level 3, the number of chunks below 300 characters decreased from 132 to 16, while the number of chunks in the 2500+ character bucket decreased from 152 to 16.

A subsequent improvement to the noise-heading filter reduced the final corpus size from 1124 to 1123 chunks while retaining all 164 articles.

### Two badly cut fixed-size chunks and why they would hurt search

**Example 1 — Incomplete mathematical expression**

Chunk ID: `graph/dijkstra.md#f5`

The chunk ends with the incomplete inequality:

`$$d[p] = l[p] \le l[v] \le`

The complete expression is present in the next chunk, `graph/dijkstra.md#f6`:

`$$d[p] = l[p] \le l[v] \le d[v]$$`

Although overlap preserves the complete expression in the next chunk, retrieving only the first chunk would provide an incomplete mathematical explanation to the LLM.

**Example 2 — Fragmented C++ implementation**

Chunk IDs: `graph/dijkstra.md#f7` and `graph/dijkstra.md#f8`

Chunk f7 ends during the C++ implementation of Dijkstra's algorithm, while chunk f8 starts inside the same code block with `v = j;`.

Neither chunk independently contains the complete implementation. This could hurt retrieval when a student asks for the implementation of Dijkstra's algorithm, as the retrieved context may contain only a partial code block.

### Design decisions made and why

I initially retained the noise-heading list to exclude sections such as Practice Problems and References. While inspecting the fixed-size Dijkstra chunks, I noticed that several chunks consisted primarily of competitive programming problem links. These provide little useful context for conceptual DSA questions and may introduce irrelevant retrieval results.

For Level 3, I merged small sections with neighbouring sections and split large sections at paragraph boundaries without breaking fenced code blocks. I treated the maximum size as a soft limit because preserving a complete code block is more important than strictly enforcing its size.

### Improvement to the starter code — Noise-heading filtering

While conducting BM25 retrieval experiments in Task 2, I noticed that the query "how do I order tasks so each comes after the ones it depends on" retrieved the Knapsack article's "Practise Problems" section as its highest-ranked result instead of Topological Sorting.

On investigating the chunking code, I found that the original `NOISE_HEADINGS` tuple contained "practice problems" but did not contain the spelling variation "practise problems".

Since `is_noise_heading()` performs an exact membership check after converting the heading to lowercase and stripping whitespace, this spelling variation was not recognised as noise.

I modified the `NOISE_HEADINGS` tuple in `tutor/retrieval/chunker.py` by adding `"practise problems"` while retaining all the existing entries.

The purpose of this modification was to exclude an irrelevant practice-problem section that contained external links. Tokens such as "tasks" appearing in these URLs may have contributed to misleading BM25 retrieval results.

**Impact on corpus statistics:**

| Metric | Before modification | After modification |
|---|---:|---:|
| Articles | 164 | 164 |
| Total chunks | 1124 | 1123 |
| Minimum size | 62 | 62 |
| Median size | 1193 | 1195 |
| Maximum size | 7061 | 7061 |

The modification reduced the total number of chunks by one without reducing the number of articles or significantly changing the chunk size distribution.

### Level 3 — Chunk size experiments

The following experiments were conducted before the noise-heading modification.

| Metric | Smaller | Default | Larger |
|---|---:|---:|---:|
| Minimum threshold | 150 | 300 | 500 |
| Maximum threshold | 1500 | 2500 | 4000 |
| Total chunks | 1559 | 1124 | 870 |
| Minimum size | 11 | 62 | 71 |
| Median size | 970 | 1193 | 1431 |
| Maximum size | 7061 | 7061 | 7061 |
| Average size | 957.42 | 1328.73 | 1717.24 |
| Below minimum | 20 | 16 | 7 |
| Above maximum | 51 | 14 | 6 |
| Within thresholds | 95.45% | 97.33% | 98.51% |

Increasing the size thresholds reduced the total number of chunks and increased the average chunk size.

Smaller chunks may allow more precise retrieval but may lack sufficient context. Larger chunks provide more context but may include unnecessary information.

The maximum chunk size remained unchanged across all three configurations, which is consistent with the rule of preserving indivisible blocks.

I decided to retain the default thresholds of 300 and 2500 characters for the main corpus. This configuration provides a balance between chunk size and structural coherence.

After the noise-heading modification, the final corpus was rebuilt using the same default thresholds and contains 1123 chunks.




## Task 2: BM25
### Worked example result (scores for "negative weights")

For the worked example in Retrieval 101, the corpus consists of three documents with token lengths of 6, 8 and 5.

The BM25 parameters used were:

- k1 = 1.5
- b = 0.75
- N = 3
- Average document length = 6.3333

Both query terms, "negative" and "weights", appear in two documents. Therefore, their IDF values are:

IDF = ln(1 + (3 − 2 + 0.5)/(2 + 0.5)) = 0.4700

The calculated BM25 scores are:

| Document | BM25 score | Rank |
|---|---:|---:|
| D1 — Dijkstra | 0.9628 | 2 |
| D2 — Bellman-Ford | 1.0393 | 1 |
| D3 — Segment Tree | 0.0000 | 3 |

Bellman-Ford receives the highest score because the term "negative" appears twice in its document. Although its document length is greater, the additional term frequency outweighs the length-normalisation penalty.

### Queries where BM25 worked / failed, and why

The following experiments were conducted using the final corpus of 1123 chunks with k1 = 1.5, b = 0.75 and k = 5.

| Query | Expected topic | Top-ranked topic | First relevant rank | Result |
|---|---|---|---:|---|
| fenwick tree prefix sum | Fenwick Tree | Fenwick Tree | 1 | Successful |
| how do I order tasks so each comes after the ones it depends on | Topological Sorting | Suffix Array | Not in top 5 | Failed |
| can I paint a graph with two colours | Bipartite Graph | Tree Painting | 4 | Partial |
| dijkstra shortest path | Dijkstra | Dijkstra | 1 | Successful |
| topological sorting directed acyclic graph | Topological Sorting | Topological Sorting | 1 | Successful |
| bipartite graph check | Bipartite Graph | Bipartite Graph | 1 | Successful |
| how can I find the cheapest way to connect all cities | Minimum Spanning Tree | Finding Bridges | 2 | Partial |

**Successful queries**

The query "fenwick tree prefix sum" retrieved five chunks from the Fenwick Tree article. BM25 performed well because the query contained distinctive technical keywords that directly matched the article.

The query "dijkstra shortest path" retrieved Dijkstra's algorithm at rank 1. The remaining results were also related to shortest-path algorithms.

The queries "topological sorting directed acyclic graph" and "bipartite graph check" also retrieved their expected articles at rank 1 because of direct matches with technical terminology.

**Failed or partially successful queries**

The query "how do I order tasks so each comes after the ones it depends on" failed to retrieve Topological Sorting in the top five. Although the query describes topological sorting, it does not explicitly mention the technical terminology required for effective keyword matching.

The query "can I paint a graph with two colours" retrieved Tree Painting as its first three results, while Bipartite Graph appeared at rank 4. BM25 matched the word "paint" directly but could not associate the description with the concept of graph two-colouring. The tokenizer also treats "colours" and "colors" as different tokens.

The query "how can I find the cheapest way to connect all cities" retrieved Minimum Spanning Tree at rank 2, behind Finding Bridges. BM25 could match individual keywords but could not reliably identify the underlying minimum-cost connectivity problem.

#### Impact of the Task 1 corpus modification

During the initial BM25 experiments, the task-dependency query retrieved the Knapsack article's "Practise Problems" section at rank 1. This section contained external competitive programming problem links.

After identifying the spelling mismatch in the noise-heading filter, I added "practise problems" to the `NOISE_HEADINGS` tuple and rebuilt the corpus. The number of chunks decreased from 1124 to 1123.

I repeated the original three queries without modifying the BM25 implementation or its parameters.

| Query | First relevant rank before | First relevant rank after | Observation |
|---|---:|---:|---|
| fenwick tree prefix sum | 1 | 1 | All five rankings preserved |
| Task-dependency query | Not in top 5 | Not in top 5 | Irrelevant Knapsack chunk no longer retrieved |
| Graph two-colouring query | 4 | 4 | Rankings unchanged |

The modification addressed a confirmed corpus preprocessing issue without adversely affecting the successful retrieval examples. However, it did not improve the first relevant rank for any of the three queries.

The BM25 scores changed slightly because removing a chunk affects corpus-level statistics such as average document length and inverse document frequency.

This experiment demonstrated that improving corpus quality can remove irrelevant retrieval results, but it cannot independently overcome the semantic limitations of keyword-based retrieval.

#### Additional observation

The query "bipartite graph check" retrieved a section titled "Practice problems:" at rank 4. The trailing colon prevents the existing exact-match noise filter from recognising the heading.

A potential improvement is to normalise trailing punctuation before checking whether a heading belongs to the noise-heading list. This modification has not yet been implemented.

BM25 is effective when queries contain distinctive technical keywords that match the corpus. However, it struggles with vocabulary mismatches, synonyms and natural-language descriptions of algorithmic problems.

This limitation is particularly relevant to a DSA tutor because students may describe a problem without knowing the name of the algorithm required to solve it.

### Level 3 — Speed before/after, library comparison, best k1/b

Pending.

Inverted indexing, NumPy vectorization, comparison with the rank-bm25 library and hyperparameter tuning will be completed later. Hyperparameter tuning will be performed using the evaluation framework developed in Task 4.





## Task 3: Embeddings


| Query                                                           | BM25 good?                            | Embeddings good?                                                                   |
| --------------------------------------------------------------- | ------------------------------------- | ---------------------------------------------------------------------------------- |
| fenwick tree prefix sum                                         | Yes, Fenwick Tree at rank 1          | Yes, Fenwick Tree at rank 1                                                       |
| how do I order tasks so each comes after the ones it depends on | No, Topological Sorting not in top 5 | No, retrieved job scheduling articles instead                                     |
| can I paint a graph with two colours                            | Partial, Bipartite Graph at rank 4   | Partial, Bipartite Graph at rank 4, but the chunk contains practice problem links |
| how can I find the cheapest way to connect all cities           | Partial, MST at rank 2               | Partial, MST at rank 2                                                            |
| how can I find a pattern inside a long string                   | Yes, Z-function at rank 1            | Yes, Z-function at rank 1                                                         |

### When does each win, in your own words?

  BM25 works well when the query contains exact algorithm names or relevant technical keywords. Embeddings can capture similarities in meaning even when the query and document use different words.

  In my experiments, both retrievers returned the expected topics at the same ranks for all five queries, although their retrieved chunks were different. I expected embeddings to perform better on natural-language queries, but MiniLM sometimes captured the general meaning without identifying the correct DSA concept. For example, it retrieved job scheduling instead of topological sorting for the task dependency query.

  Since both retrievers produced different rankings, combining them through hybrid retrieval might improve the results. However, more systematic evaluation is required before drawing a general conclusion.

- **Level 1 — Cosine similarity experiments:**

  | Text pair                                                   | Cosine similarity |
  | ----------------------------------------------------------- | ----------------: |
  | Dijkstra's algorithm / Shortest route when roads have costs |            0.5142 |
  | Dijkstra's algorithm / Segment tree                         |            0.3421 |
  | Shortest route / Segment tree                               |            0.2304 |
  | Binary search / Search in a sorted array                    |            0.4905 |
  | Bipartite graph / Paint with two colours                    |            0.1478 |
  | Dynamic programming / Prime factorization                   |            0.1186 |

  The model correctly identified the relationship between Dijkstra's algorithm and finding the shortest route. However, the low similarity between bipartite graphs and painting with two colours showed that the model can struggle with specialized algorithmic relationships.


### *(Level 3)* cache, model comparison:

Implemented embedding caching using a hash based on the model name and corpus contents. Embeddings are saved as `.npy` files and loaded directly on subsequent runs instead of being recomputed.

**Embedding model comparison:**

| model | dimensions | recall@1 | recall@3 | recall@5 | recall@10 | mrr |
|---|---:|---:|---:|---:|---:|---:|
| MiniLM-L6-v2 | 384 | 0.5500 | 0.6667 | 0.7583 | 0.8333 | 0.6950 |
| BGE-small-en-v1.5 | 384 | 0.5000 | 0.6417 | 0.7083 | 0.7583 | 0.6417 |

**Caching performance:**

| model | matrix size | without cache | with cache | time reduction |
|---|---:|---:|---:|---:|
| MiniLM | 1.65 MiB | 46.43 s | 0.04 s | 99.91% |
| BGE-small | 1.65 MiB | 117.30 s | 0.06 s | 99.95% |

Both models produced identical retrieval metrics before and after caching. MiniLM performed better across all retrieval metrics and was faster at generating corpus embeddings. Therefore, I retained MiniLM as the embedding model.

Implemented Reciprocal Rank Fusion to combine BM25 and dense retrieval using a fusion constant of 60 and a candidate depth of 30 per retriever.

## Task 4: Benchmark and evaluation

**All questions:**

| retriever | recall@1 | recall@3 | recall@5 | recall@10 | mrr |
|---|---:|---:|---:|---:|---:|
| bm25 | 0.3917 | 0.6583 | 0.7250 | 0.7917 | 0.5875 |
| dense | 0.5500 | 0.6667 | 0.7583 | 0.8333 | 0.6950 |

**My 10 questions:**

| retriever | recall@1 | recall@3 | recall@5 | recall@10 | mrr |
|---|---:|---:|---:|---:|---:|
| bm25 | 0.40 | 0.70 | 0.80 | 0.80 | 0.54 |
| dense | 0.60 | 0.70 | 0.80 | 0.90 | 0.67 |

**5 failures analyzed:**

1. **Topological sorting (mentors-06):** Both retrievers failed to retrieve the correct article within the top 10. BM25 matched task-related words in irrelevant practice problem sections, while dense retrieval interpreted the question as a scheduling problem.

2. **BFS shortest path (Vaibhavkalya-02):** Both retrievers focused on words such as cities, roads and costs, retrieving MST, bridge detection and minimum-cost flow instead of recognizing that equal edge weights make BFS suitable.

3. **Binary search on answer (Vaibhavkalya-01):** BM25 retrieved the correct article at rank 4, while dense retrieval found it at rank 6. Dense retrieval identified related optimization problems but failed to rank monotonic feasibility highly enough.

4. **Finding bridges (Vaibhavkalya-04):** BM25 missed the expected article within the top 10, while dense retrieval found it at rank 3. Both ranked the online bridge-finding algorithm first, which is closely related but solves a different version of the problem.

5. **Negative edge shortest path (mentors-01):** Both retrievers retrieved Bellman-Ford but missed Dijkstra within the top 5, resulting in Recall@5 of 0.5. However, the Bellman-Ford introduction already explains why it can handle negative edges unlike Dijkstra. This shows that incomplete article recall does not necessarily imply insufficient context for answering a question.

### *(Level 3)* experiment tables (chunking, k1/b, models, hybrid), failure categories with counts, and recommendation:

#### Experiment 1: Chunking strategy comparison

| chunking | retriever | chunks | recall@1 | recall@3 | recall@5 | recall@10 | mrr |
|---|---|---:|---:|---:|---:|---:|---:|
| Fixed-size | BM25 | 1858 | 0.44 | 0.58 | 0.71 | 0.72 | 0.60 |
| Heading-only | BM25 | 1048 | 0.39 | 0.63 | 0.72 | 0.79 | 0.59 |
| Heading + size rules | BM25 | 1123 | 0.39 | 0.66 | 0.72 | 0.79 | 0.59 |
| Fixed-size | Dense | 1858 | 0.57 | 0.68 | 0.76 | 0.83 | 0.74 |
| Heading-only | Dense | 1048 | 0.55 | 0.64 | 0.66 | 0.78 | 0.67 |
| Heading + size rules | Dense | 1123 | 0.55 | 0.67 | 0.76 | 0.83 | 0.70 |

**Observations:**

- Heading-based chunking with size constraints reduced the number of chunks by approximately 39.6% compared with fixed-size chunking.
- Adding size constraints to heading-only chunking improved dense Recall@5 from 0.66 to 0.76.
- Fixed-size chunking achieved a higher dense MRR, but the optimized heading-based corpus maintained similar Recall@5 and Recall@10 at the reported precision while requiring fewer chunks.
- The optimized corpus also included an additional noise-filtering fix, so this was not a perfectly controlled chunking-only comparison.

I retained heading-based chunking with size constraints of 300 and 2500 characters, resulting in 1123 chunks.

#### Experiment 2: BM25 hyperparameter tuning

Tested 25 combinations using:

- k1 = [0.5, 1.0, 1.2, 1.5, 2.0]
- b = [0.0, 0.25, 0.5, 0.75, 1.0]

**Selected results:**

| k1 | b | recall@1 | recall@3 | recall@5 | recall@10 | mrr |
|---:|---:|---:|---:|---:|---:|---:|
| 1.5 | 0.75 | 0.3917 | 0.6583 | 0.7250 | 0.7917 | 0.5875 |
| 2.0 | 0.75 | 0.4417 | 0.6583 | 0.7750 | 0.8417 | 0.6250 |
| 1.2 | 1.00 | 0.4167 | 0.6583 | 0.7750 | 0.7917 | 0.6058 |
| 1.5 | 1.00 | 0.4167 | 0.6583 | 0.7750 | 0.7917 | 0.6033 |
| 2.0 | 0.50 | 0.3667 | 0.6083 | 0.7750 | 0.7917 | 0.5908 |
| 0.5 | 0.75 | 0.5167 | 0.5667 | 0.7250 | 0.7417 | 0.6625 |

**Observations:**

- The best standalone BM25 configuration based on Recall@5, with MRR as a tie-breaker, was k1 = 2.0 and b = 0.75.
- Recall@5 improved from 0.7250 to 0.7750.
- MRR improved from 0.5875 to 0.6250.

**Where Recall@5 and MRR disagree:**

The configuration k1 = 0.5 and b = 0.75 achieved the highest MRR of 0.6625 but had a lower Recall@5 of 0.7250. In comparison, k1 = 2.0 and b = 0.75 achieved a higher Recall@5 of 0.7750 but a lower MRR of 0.6250.

This shows that retrieving the first relevant article at a higher rank does not necessarily mean retrieving more relevant articles overall.

#### Experiment 3: Embedding model comparison

| model | recall@1 | recall@3 | recall@5 | recall@10 | mrr |
|---|---:|---:|---:|---:|---:|
| MiniLM-L6-v2 | 0.5500 | 0.6667 | 0.7583 | 0.8333 | 0.6950 |
| BGE-small-en-v1.5 | 0.5000 | 0.6417 | 0.7083 | 0.7583 | 0.6417 |

Both models generate 384-dimensional embeddings. BGE-small was evaluated using its recommended retrieval query prefix.

MiniLM performed better across all five retrieval metrics. It also required less time to generate corpus embeddings (46.43 seconds compared with 117.30 seconds for BGE-small).

Therefore, MiniLM was retained for subsequent experiments.

#### Experiment 4: Hybrid retrieval

Combined BM25 and dense retrieval using Reciprocal Rank Fusion.

| retriever | recall@1 | recall@3 | recall@5 | recall@10 | mrr |
|---|---:|---:|---:|---:|---:|
| BM25 | 0.3917 | 0.6583 | 0.7250 | 0.7917 | 0.5875 |
| Dense | 0.5500 | 0.6667 | 0.7583 | 0.8333 | 0.6950 |
| Hybrid | 0.6000 | 0.7333 | 0.8250 | 0.8750 | 0.7579 |

Hybrid retrieval outperformed both individual retrievers across all evaluation metrics. It successfully retrieved the topological sorting article, which both individual retrievers had missed. However, it introduced a new failure for the dynamic friend groups question.

#### Experiment 5: Tuned hybrid retrieval (additional experiment)

Compared hybrid retrieval using default and tuned BM25 parameters.

| retriever | recall@1 | recall@3 | recall@5 | recall@10 | mrr |
|---|---:|---:|---:|---:|---:|
| BM25 default | 0.3917 | 0.6583 | 0.7250 | 0.7917 | 0.5875 |
| BM25 tuned | 0.4417 | 0.6583 | 0.7750 | 0.8417 | 0.6250 |
| Dense | 0.5500 | 0.6667 | 0.7583 | 0.8333 | 0.6950 |
| Hybrid default | 0.6000 | 0.7333 | 0.8250 | 0.8750 | 0.7579 |
| Hybrid tuned | 0.6000 | 0.7333 | 0.8000 | 0.8750 | 0.7588 |

Although tuning improved standalone BM25, it reduced hybrid Recall@5 from 0.8250 to 0.8000.

For the range sum and point update question, tuned hybrid retrieval returned four chunks from the segment tree article but missed the Fenwick tree article.

This demonstrates that improving an individual component does not necessarily improve the combined system. Therefore, the default BM25 parameters were retained for hybrid retrieval.

#### Failure categories with counts

Default hybrid retrieval had five questions with incomplete Recall@5.

| question | recall@5 | failure category | observation |
|---|---:|---|---|
| mentors-01: Negative edge shortest path | 0.5000 | Wrong but similar topic | Related shortest-path articles displaced Dijkstra. |
| mentors-02: Dynamic friend groups | 0.0000 | Wrong but similar topic | Bipartite graph and geometry articles ranked above DSU, which appeared at rank 8. |
| mentors-07: String pattern matching | 0.6667 | Wrong but similar topic | Suffix automaton and FFT-based matching displaced the prefix function article. |
| mentors-08: Minimum spanning tree | 0.3333 | Vocabulary mismatch | City and cost-related vocabulary caused unrelated optimization articles to rank highly. |
| Vaibhavkalya-02: BFS shortest path | 0.0000 | Vocabulary mismatch | The retriever failed to associate equal edge costs with unweighted shortest paths. |

**Failure category distribution:**

| category | count | percentage |
|---|---:|---:|
| Wrong but similar topic | 3 | 60% |
| Vocabulary/synonym mismatch | 2 | 40% |
| Vague chunk headings (confirmed) | 0 | 0% |
| Incorrect/incomplete gold labels (confirmed) | 0 | 0% |
| Total | 5 | 100% |

These are the likely primary causes identified after inspecting the actual retrieved chunks. Duplicate chunks from the same article and incomplete article coverage were additional contributing factors.

#### Is the difference real?

A question is considered successful if all its gold articles are retrieved within the top five chunks.

| comparison | first only succeeds | second only succeeds | both succeed | both incomplete |
|---|---:|---:|---:|---:|
| Dense vs BM25 | 2 | 1 | 12 | 5 |
| Hybrid vs BM25 | 3 | 1 | 12 | 4 |
| Hybrid vs Dense | 2 | 1 | 13 | 4 |
| Default hybrid vs tuned hybrid | 1 | 0 | 14 | 5 |

| retriever | completely retrieved questions |
|---|---:|
| BM25 | 13/20 |
| Dense | 14/20 |
| Hybrid | 15/20 |

Hybrid retrieval performed better on the current benchmark. However, with only 20 questions and a small number of disagreements, the results are insufficient to establish statistical significance. A larger independent benchmark is needed to verify whether these improvements generalize.

#### Recommendation

I would use hybrid retrieval for the DSA tutor with the following configuration:

- Chunking: Heading-based with size constraints (1123 chunks).
- Embedding model: all-MiniLM-L6-v2.
- BM25 parameters: k1 = 1.5, b = 0.75.
- Fusion method: Reciprocal Rank Fusion with k = 60.
- Candidate depth: 30 per retriever.
- Embedding caching: Enabled.

This configuration achieved the best Recall@5 of 0.8250, Recall@10 of 0.8750 and an MRR of 0.7579 among the evaluated retriever configurations on the optimized corpus.

For Week 3, I would prioritize:

1. **Reranking:** Distinguish genuinely relevant algorithms from superficially similar topics, since this was the most common failure category.
2. **Query expansion:** Translate natural-language descriptions into relevant algorithmic terminology.
3. **Article diversity:** Prevent multiple chunks from the same article from occupying too many retrieval slots.
4. **Noise filtering:** Further remove irrelevant practice problem links and unnecessary content.



## Task 5: RAG with citations

- Summary line from `compare_baseline.py`: 10 questions. RAG answers with at least one citation: 9/10. Answers citing a source that doesn't exist: 0/10. Answers saying 'not in my notes': 1/10.

- RAG clearly better (question + why): Why does Kosaraju's algorithm reverse the edges before its second DFS? RAG correctly explained the component-level exit-time property and how reversing edges isolates strongly connected components. The plain LLM incorrectly claimed that every vertex of one SCC finishes after every vertex of the next SCC. RAG provided a more accurate and concise explanation.

- Plain LLM better or equal (question + why): Can range minimum queries on a static array be answered in constant time after preprocessing? Both answers identified sparse tables and gave the correct complexities. However, the plain LLM also explained how two overlapping power-of-two intervals are used to answer each query in O(1) time, which RAG omitted.

- RAG failed (question + why): How can I find the route that uses the fewest roads when every road has the same cost? BM25 retrieved unrelated articles instead of the BFS article, causing RAG to refuse an answerable question. The plain LLM correctly explained BFS and path reconstruction. This demonstrates how vocabulary mismatch and poor retrieval can affect answer generation.

- *(Level 3)* refusal rate on unanswerable questions, citation faithfulness (x/10), prompt experiments: Pending.


## Reflection
- The most surprising thing this week:
- What still feels fuzzy:
- 3 questions for my mentor:
  1.
  2.
  3.