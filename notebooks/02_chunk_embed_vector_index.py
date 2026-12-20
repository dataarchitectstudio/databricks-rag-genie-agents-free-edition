# Databricks notebook source
# MAGIC %md
# MAGIC # 02 · Chunk → Delta → Vector Search index
# MAGIC
# MAGIC **What this notebook does**
# MAGIC 1. Reads **only new rows** of `parsed_docs` (Delta streaming source with a checkpoint).
# MAGIC 2. Splits each document's text into overlapping chunks.
# MAGIC 3. Appends the chunks to the Delta table `doc_chunks` (Change Data Feed ON).
# MAGIC 4. Creates a Vector Search endpoint + **Delta Sync index** (Databricks computes the embeddings), or just
# MAGIC    syncs the index if it already exists.
# MAGIC 5. Runs a test query.

# COMMAND ----------

dbutils.widgets.text("catalog", "workspace", "Catalog")
dbutils.widgets.text("schema", "rag_demo", "Schema")
dbutils.widgets.text("volume", "docs", "Volume")
dbutils.widgets.text("vs_endpoint", "vector_search_endpoint_rag", "Vector Search endpoint (created if missing)")
dbutils.widgets.text("embedding_model", "databricks-gte-large-en", "Embedding model endpoint")
dbutils.widgets.text("chunk_chars", "1000", "Chunk size (characters)")
dbutils.widgets.text("overlap_chars", "150", "Chunk overlap (characters)")

catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")
volume = dbutils.widgets.get("volume")
vs_endpoint = dbutils.widgets.get("vs_endpoint")
embedding_model = dbutils.widgets.get("embedding_model")
CHUNK = int(dbutils.widgets.get("chunk_chars"))
OVERLAP = int(dbutils.widgets.get("overlap_chars"))

parsed_table = f"{catalog}.{schema}.parsed_docs"
chunks_table = f"{catalog}.{schema}.doc_chunks"
index_name = f"{catalog}.{schema}.doc_chunks_idx"
checkpoint_path = f"/Volumes/{catalog}/{schema}/{volume}/_checkpoints/doc_chunks"

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1 · Chunks table (Change Data Feed is required for a Delta Sync index)

# COMMAND ----------

spark.sql(
    f"""
    CREATE TABLE IF NOT EXISTS {chunks_table} (
      chunk_id    STRING NOT NULL,
      source_path STRING,
      chunk_index INT,
      chunk_text  STRING,
      ingested_at TIMESTAMP
    )
    TBLPROPERTIES (delta.enableChangeDataFeed = true)
    """
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2 · Chunking (paragraph-aware, overlapping)
# MAGIC
# MAGIC Why chunk? An embedding of a whole 40-page PDF is too blurry to match a specific question.
# MAGIC Small overlapping pieces keep each embedding about one idea, and the overlap stops a sentence being cut
# MAGIC in half at a boundary.

# COMMAND ----------

from pyspark.sql import functions as F, types as T


def split_text(text, size=CHUNK, overlap=OVERLAP):
    if not text:
        return []
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    chunks, current = [], ""
    for p in paragraphs:
        # a single huge paragraph: hard-split it
        while len(p) > size:
            if current:
                chunks.append(current)
                current = ""
            chunks.append(p[:size])
            p = p[size - overlap :]
        if len(current) + len(p) + 1 <= size:
            current = f"{current}\n{p}".strip()
        else:
            chunks.append(current)
            tail = current[-overlap:] if overlap else ""
            current = f"{tail}\n{p}".strip()
    if current:
        chunks.append(current)
    return chunks


split_udf = F.udf(
    lambda t: [(i, c) for i, c in enumerate(split_text(t))],
    T.ArrayType(
        T.StructType(
            [T.StructField("chunk_index", T.IntegerType()), T.StructField("chunk_text", T.StringType())]
        )
    ),
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3 · Incremental stream: new parsed docs → new chunks

# COMMAND ----------

new_docs = (
    spark.readStream.table(parsed_table)
    .where("parse_error IS NULL AND text IS NOT NULL")
)

chunks = (
    new_docs.withColumn("c", F.explode(split_udf("text")))
    .select(
        F.sha2(F.concat_ws("::", "source_path", F.col("c.chunk_index").cast("string")), 256).alias("chunk_id"),
        "source_path",
        F.col("c.chunk_index").alias("chunk_index"),
        F.col("c.chunk_text").alias("chunk_text"),
        "ingested_at",
    )
)

q = (
    chunks.writeStream.option("checkpointLocation", checkpoint_path)
    .trigger(availableNow=True)
    .toTable(chunks_table)
)
q.awaitTermination()

display(spark.sql(f"SELECT source_path, count(*) AS chunks FROM {chunks_table} GROUP BY 1 ORDER BY 1"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4 · Vector Search endpoint + Delta Sync index
# MAGIC
# MAGIC * **Endpoint** = the compute that serves the index (created once, takes a few minutes).
# MAGIC * **Delta Sync index, managed embeddings** = Databricks embeds `chunk_text` for you with `embedding_model`
# MAGIC   and keeps the index in step with the Delta table (using Change Data Feed).
# MAGIC * `TRIGGERED` = sync only when we call `sync_index()` (cheap, ideal for a job).

# COMMAND ----------

import time
from databricks.sdk import WorkspaceClient

w = WorkspaceClient()

# --- endpoint -------------------------------------------------------------
existing = {e.name for e in w.vector_search_endpoints.list_endpoints()}
if vs_endpoint not in existing:
    print(f"Creating endpoint {vs_endpoint} ...")
    from databricks.sdk.service.vectorsearch import EndpointType

    w.vector_search_endpoints.create_endpoint(name=vs_endpoint, endpoint_type=EndpointType.STANDARD)

while True:
    state = w.vector_search_endpoints.get_endpoint(vs_endpoint).endpoint_status.state.value
    print("endpoint state:", state)
    if state == "ONLINE":
        break
    time.sleep(30)

# --- index ----------------------------------------------------------------
try:
    w.vector_search_indexes.get_index(index_name)
    index_exists = True
except Exception:
    index_exists = False

if not index_exists:
    print(f"Creating index {index_name} ...")
    from databricks.sdk.service.vectorsearch import (
        DeltaSyncVectorIndexSpecRequest,
        EmbeddingSourceColumn,
        PipelineType,
        VectorIndexType,
    )

    w.vector_search_indexes.create_index(
        name=index_name,
        endpoint_name=vs_endpoint,
        primary_key="chunk_id",
        index_type=VectorIndexType.DELTA_SYNC,
        delta_sync_index_spec=DeltaSyncVectorIndexSpecRequest(
            source_table=chunks_table,
            embedding_source_columns=[
                EmbeddingSourceColumn(name="chunk_text", embedding_model_endpoint_name=embedding_model)
            ],
            pipeline_type=PipelineType.TRIGGERED,
            columns_to_sync=["source_path", "chunk_index", "chunk_text"],
        ),
    )
else:
    print("Index exists - syncing new chunks ...")
    w.vector_search_indexes.sync_index(index_name)

# COMMAND ----------

# wait until the index is ready AND has indexed every chunk
# (sync_index returns immediately; indexing finishes a little later)
expected = spark.table(chunks_table).count()
for _ in range(60):
    idx = w.vector_search_indexes.get_index(index_name)
    ready, indexed = idx.status.ready, idx.status.indexed_row_count or 0
    print(f"index ready: {ready} | indexed {indexed}/{expected}")
    if ready and indexed >= expected:
        break
    time.sleep(30)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5 · Test retrieval (this is exactly what the agent will call)

# COMMAND ----------

question = "What is the refund policy?"
res = w.vector_search_indexes.query_index(
    index_name=index_name,
    columns=["source_path", "chunk_index", "chunk_text"],
    query_text=question,
    num_results=3,
)
for row in res.result.data_array:
    print(f"score={row[-1]:.3f} | {row[0].split('/')[-1]} | chunk {row[1]}")
    print(row[2][:300].replace("\n", " "), "\n")
