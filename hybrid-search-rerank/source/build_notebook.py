"""Builds ../01_hybrid_search_and_rerank.ipynb  (run: python3 build_notebook.py)."""
import json, pathlib
from corpus import CHUNKS, TESTS

cells = []
def md(s): cells.append(("markdown", s.strip("\n")))
def code(s): cells.append(("code", s.strip("\n")))

md("""
# Hybrid search + re-ranking (simple version)

Three ways to find the best chunk for a question:

| Mode | How it finds chunks | Good at |
|---|---|---|
| **Similarity (ANN)** | compares the *meaning* of question and chunk | paraphrases ("money back" = "refund") |
| **Hybrid** | similarity **plus** keyword match, merged into one list | exact words like `ERR-4021` |
| **Hybrid + Re-rank** | an LLM re-reads the top results and puts the best first | picking the right one among look-alikes |

```
question -> Vector Search (hybrid, top 5) -> LLM re-rank (top 3) -> answer
```

Runs on **serverless compute** (Databricks Free Edition). We use 10 small chunks and 4 test questions.
""")

md("## Step 1. Settings")
code('''
# Where our demo table and index will live, and which models to use.
CS       = "workspace.rag_demo"                 # catalog.schema
TABLE    = f"{CS}.hybrid_demo_chunks"           # Delta table with our chunks
INDEX    = f"{CS}.hybrid_demo_chunks_idx"       # Vector Search index built on that table
ENDPOINT = "vector_search_endpoint_rag"         # existing Vector Search endpoint (we reuse it)
EMBEDDING_MODEL = "databricks-gte-large-en"     # turns text into vectors
LLM             = "databricks-gpt-oss-120b"     # used for re-ranking and answering

from databricks.sdk import WorkspaceClient
w = WorkspaceClient()                           # talks to Databricks using your notebook login
''')

md("## Step 2. Our data: 10 short policy chunks")
code(f'''
# Each chunk is (chunk_id, text). Note the near-duplicates (3 refund chunks, 2 loyalty chunks)
# and the exact codes (ERR-4021, ERR-5107): they make search harder.
CHUNKS = {json.dumps(CHUNKS, indent=1)}

chunks_df = spark.createDataFrame(CHUNKS, ["chunk_id", "chunk_text"])
display(chunks_df)
''')

md("## Step 3. Save the chunks as a Delta table and build the Vector Search index")
code('''
# Save the chunks as a Delta table.
chunks_df.write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(TABLE)

# A Delta Sync index needs Change Data Feed on the source table.
spark.sql(f"ALTER TABLE {TABLE} SET TBLPROPERTIES (delta.enableChangeDataFeed = true)")
''')
code('''
# Create the index: Databricks reads "chunk_text" and creates the embeddings for us.
import time
from databricks.sdk.service.vectorsearch import (
    DeltaSyncVectorIndexSpecRequest, EmbeddingSourceColumn, PipelineType, VectorIndexType)

# If you run this notebook again, delete the old index first so we start clean.
try:
    w.vector_search_indexes.delete_index(INDEX)
    time.sleep(30)
except Exception:
    pass                                   # no old index, nothing to delete

w.vector_search_indexes.create_index(
    name=INDEX,
    endpoint_name=ENDPOINT,
    primary_key="chunk_id",
    index_type=VectorIndexType.DELTA_SYNC,
    delta_sync_index_spec=DeltaSyncVectorIndexSpecRequest(
        source_table=TABLE,
        pipeline_type=PipelineType.TRIGGERED,
        embedding_source_columns=[EmbeddingSourceColumn(
            name="chunk_text", embedding_model_endpoint_name=EMBEDDING_MODEL)]))

# Wait until the index can answer a query (takes a few minutes).
while True:
    try:
        w.vector_search_indexes.query_index(
            index_name=INDEX, columns=["chunk_id"], query_text="test", num_results=1)
        print("Index is ready")
        break
    except Exception:
        print("Index is still being built, waiting...")
        time.sleep(20)
''')

md("""
## Step 4. Search: similarity vs hybrid

One small function. The only difference between the two modes is `query_type`:
* `"ANN"` = similarity search only
* `"HYBRID"` = similarity + keyword search, merged into one ranked list
""")
code('''
# Returns a list of (chunk_id, chunk_text) for the question, best first.
def search(question, mode, how_many=5):
    result = w.vector_search_indexes.query_index(
        index_name=INDEX,
        columns=["chunk_id", "chunk_text"],
        query_text=question,
        query_type=mode,                 # "ANN" or "HYBRID"
        num_results=how_many)
    return [(row[0], row[1]) for row in result.result.data_array]

question = "Can I use my reward points together with a promo code?"
print("ANN   :", [chunk_id for chunk_id, text in search(question, "ANN")])
print("HYBRID:", [chunk_id for chunk_id, text in search(question, "HYBRID")])
''')
md("""
**How does Hybrid merge two lists?** It uses *Reciprocal Rank Fusion (RRF)*: each chunk gets `1 / (60 + rank)` from every list it appears in, and the scores are added.
A chunk that is high in **both** lists wins. The index does this for you; here is the idea in four lines:
""")
code('''
# Tiny RRF example with made-up lists. "c09" is high in both lists, so it wins.
similarity_list = ["c09", "c08", "c07"]
keyword_list    = ["c07", "c09", "c10"]

scores = {}
for one_list in [similarity_list, keyword_list]:
    for position, chunk_id in enumerate(one_list, start=1):
        scores[chunk_id] = scores.get(chunk_id, 0) + 1 / (60 + position)

print(sorted(scores, key=scores.get, reverse=True))
''')

md("""
## Step 5. Re-rank with an LLM

Search compares the question and each chunk **separately** (fast but rough). A re-ranker reads the question **together with** every candidate and sorts them again (slower but sharper), so we only use it on the few results that search returned.

> Databricks also has a built-in re-ranker, but it is a preview feature and was **not enabled** on our Free Edition workspace, so we use an LLM instead.
""")
code('''
import re

# Asks the LLM to sort the candidate chunks from best to worst answer for the question.
def rerank(question, candidates, keep=3):
    chunk_list = "\\n".join(f"{chunk_id}: {text}" for chunk_id, text in candidates)
    prompt = (f"Question: {question}\\n\\nChunks:\\n{chunk_list}\\n\\n"
              "Sort the chunk ids from the most useful to the least useful for answering "
              "the question. Reply with the ids only, separated by commas.")
    reply = w.api_client.do("POST", f"/serving-endpoints/{LLM}/invocations",
                            body={"messages": [{"role": "user", "content": prompt}],
                                  "temperature": 0, "max_tokens": 500})
    reply_text = reply["choices"][0]["message"]["content"]

    sorted_ids = re.findall(r"c\\d+", reply_text)                    # pull the ids out of the reply
    by_id = dict(candidates)
    return [(chunk_id, by_id[chunk_id]) for chunk_id in sorted_ids if chunk_id in by_id][:keep]

question = "Can I send back a laptop that I already opened?"
candidates = search(question, "HYBRID", 5)
print("Before re-rank:", [chunk_id for chunk_id, text in candidates])
print("After re-rank :", [chunk_id for chunk_id, text in rerank(question, candidates, keep=5)])
''')

md("""
## Step 6. Compare the three modes on 4 test questions

For each question we know which chunk is correct. The table shows the **position** of that chunk in each mode (**1 = best**).
""")
code(f'''
# (question, id of the chunk that really answers it)
TESTS = {json.dumps(TESTS, indent=1)}
''')
code('''
import pandas as pd

# Position of the correct chunk in a result list (1 = first). None = not found.
def position(results, correct_id):
    ids = [chunk_id for chunk_id, text in results]
    return ids.index(correct_id) + 1 if correct_id in ids else None

rows = []
for question, correct_id in TESTS:
    rows.append({
        "question": question,
        "similarity": position(search(question, "ANN"), correct_id),
        "hybrid": position(search(question, "HYBRID"), correct_id),
        "hybrid + rerank": position(rerank(question, search(question, "HYBRID"), keep=5), correct_id),
    })

display(pd.DataFrame(rows))
''')

md("## Step 7. Final answer from the best chunks")
code('''
# Search -> re-rank -> give the top 3 chunks to the LLM and ask it to answer only from them.
def answer(question):
    top_chunks = rerank(question, search(question, "HYBRID", 5), keep=3)
    context = "\\n".join(f"[{chunk_id}] {text}" for chunk_id, text in top_chunks)
    prompt = ("Answer the question using ONLY this context and mention the chunk id. "
              "If the answer is not in the context, say 'I do not know'.\\n\\n"
              f"Context:\\n{context}\\n\\nQuestion: {question}")
    reply = w.api_client.do("POST", f"/serving-endpoints/{LLM}/invocations",
                            body={"messages": [{"role": "user", "content": prompt}],
                                  "temperature": 0, "max_tokens": 500})
    return reply["choices"][0]["message"]["content"]

print(answer("What should I do about ERR-4021?"))
print(answer("Do you sell travel insurance?"))      # not in our data -> should say "I do not know"
''')

md("""
## Take-aways
1. **Hybrid** = similarity + keyword. It is one parameter (`query_type="HYBRID"`), but it is **not always better**: test it on your own data (see the table in Step 6).
2. **Re-ranking** sorts the short list again with a model that reads question and chunk together. It costs one LLM call per question.
3. Always **measure** with a few questions where you know the right answer, before and after each change.

*Cleanup (optional):* `w.vector_search_indexes.delete_index(INDEX)` and `spark.sql(f"DROP TABLE {TABLE}")`.
""")

nb = {"cells": [{"cell_type": t, "metadata": {}, "source": s.splitlines(True),
                 **({"outputs": [], "execution_count": None} if t == "code" else {})} for t, s in cells],
      "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                   "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
out = pathlib.Path(__file__).resolve().parent.parent / "01_hybrid_search_and_rerank.ipynb"
out.write_text(json.dumps(nb, indent=1))
print("wrote", out)
