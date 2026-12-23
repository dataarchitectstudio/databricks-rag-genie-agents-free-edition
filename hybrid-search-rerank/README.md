# Hybrid search + re-ranking on Databricks Free Edition (simple version)

One short notebook that takes a Vector Search index and compares three ways to find the best chunk:

| Mode | How it works |
|---|---|
| Similarity (ANN) | compares the meaning of question and chunk |
| Hybrid | similarity + keyword match, merged with RRF (`query_type="HYBRID"`) |
| Hybrid + re-rank | an LLM re-reads the top results and sorts them again |

```
question -> Vector Search (hybrid, top 5) -> LLM re-rank (top 3) -> answer
```

<p align="center">
  <img src="docs/hybrid-rerank-flow.svg" alt="Animated data flow: a question goes to keyword search and similarity search, the two lists are merged with RRF, an LLM re-ranker sorts the top results, and the best three chunks produce the answer" width="100%">
</p>

## Files

| File | What it is |
|---|---|
| `01_hybrid_search_and_rerank.ipynb` | The notebook (7 short steps, comments above every code cell) |
| `source/corpus.py` | The 10 demo chunks and 4 test questions |
| `source/build_notebook.py` | Regenerates the notebook: `python3 build_notebook.py` |
| `docs/hybrid-rerank-flow.svg` | The animated diagram at the top of this page |

## When to use which method

| Situation | Use |
|---|---|
| Small corpus, plain-language questions | **Similarity only**: simple and already good |
| Users search exact terms: error codes, SKUs, ticket ids, product or person names | **Hybrid** |
| Big corpus with many look-alike chunks (policies, manuals, FAQs) | **Hybrid + re-rank** |
| Answers must be accurate (customer support, legal, finance) and a little extra delay is fine | **Hybrid + re-rank** |
| Very low latency or tight cost limits (every call must be fast and cheap) | Similarity or hybrid, **no re-rank** |

### Hybrid search

| Pros | Cons |
|---|---|
| Catches exact words that meaning-based search can miss | Can add noise: common words ("do", "my") may pull in unrelated chunks (seen once in our test) |
| One parameter (`query_type="HYBRID"`), no extra code or index | Not always better than similarity alone; test on your own questions |
| Works on the same index as similarity search | Keyword part needs the words to appear in the chunk text |
| Fast: same single query call | You cannot tune the keyword/meaning balance much |

### Re-ranking

| Pros | Cons |
|---|---|
| Reads question and chunk together, so it sorts look-alike chunks better | Extra LLM call per question: more delay and cost |
| Cleans up noise left by hybrid search (fixed our one miss) | Only as good as the LLM and prompt; can occasionally mis-sort |
| Works on any search result, no changes to the index | Needs a short candidate list, so the right chunk must already be in it |
| Easy to measure: compare positions before and after | Built-in re-ranker is not enabled on Free Edition, so an LLM stands in |

**Rule of thumb:** start with similarity, add hybrid if exact terms matter, add re-ranking if the right chunk is found but not first. Measure after each step.

## How to run

1. Databricks -> **Import** -> choose `01_hybrid_search_and_rerank.ipynb`.
2. Attach **Serverless** and **Run all** (about 4 minutes, mostly waiting for the index).
3. Names are in Step 1: schema `workspace.rag_demo`, endpoint `vector_search_endpoint_rag`, LLM `databricks-gpt-oss-120b`. Change them if yours differ.

It creates one table (`hybrid_demo_chunks`) and one index (`hybrid_demo_chunks_idx`). Re-running deletes and rebuilds the index. Cleanup lines are at the end.

## What the last test run showed (2026-12-23)

Position of the correct chunk (1 = best):

| Question | Similarity | Hybrid | Hybrid + re-rank |
|---|---|---|---|
| ERR-4021 | 1 | 1 | 1 |
| How do I get my money back for something I bought? | 1 | **2** | 1 |
| Can I send back a laptop that I already opened? | 1 | 1 | 1 |
| Can I use my reward points together with a promo code? | 1 | 1 | 1 |

* On 10 small chunks, similarity search is already good, so the three modes mostly tie. Hybrid was **worse** once (the keyword part matched common words) and the re-ranker fixed it.
* With only 4 questions this is an illustration, not a benchmark. Hybrid pays off on large corpora with many similar chunks and rare exact tokens. Measure on your own data.

## Free Edition notes

* The built-in Vector Search re-ranker is **not enabled** on this workspace ("Reranking is not yet enabled"), so the notebook re-ranks with an LLM.
* The existing `doc_chunks_idx` has only 3 chunks, so the notebook builds its own small index on the same endpoint.
* Only serverless compute is available; no cluster setup is needed.
