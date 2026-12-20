# Databricks notebook source
# MAGIC %md
# MAGIC # 01 · Ingest + parse PDFs (Auto Loader → Delta)
# MAGIC
# MAGIC **What this notebook does**
# MAGIC 1. Creates the schema and the Volume (landing zone for PDFs).
# MAGIC 2. Uses **Auto Loader** (`cloudFiles`) to detect **only new files** in the Volume.
# MAGIC 3. Parses each PDF to text. Two parsers are supported (widget `parser`):
# MAGIC    * `pypdf` (default) - open-source library, works everywhere, including Free Edition.
# MAGIC    * `ai_parse_document` - Databricks built-in AI function (better on scanned PDFs, tables, layouts).
# MAGIC      It needs model access that some workspaces (e.g. Free Edition) do not have.
# MAGIC 4. Appends the extracted text to the Delta table `parsed_docs`.
# MAGIC
# MAGIC Run it again after dropping new PDFs in the Volume. Auto Loader remembers (in its checkpoint) which files
# MAGIC it has already seen, so old files are **not** re-parsed.

# COMMAND ----------

# MAGIC %pip install pypdf --quiet

# COMMAND ----------

dbutils.library.restartPython()

# COMMAND ----------

dbutils.widgets.text("parser", "pypdf", "Parser: pypdf | ai_parse_document")
dbutils.widgets.text("catalog", "workspace", "Catalog")
dbutils.widgets.text("schema", "rag_demo", "Schema")
dbutils.widgets.text("volume", "docs", "Volume (PDF landing zone)")

parser = dbutils.widgets.get("parser")
catalog = dbutils.widgets.get("catalog")
schema = dbutils.widgets.get("schema")
volume = dbutils.widgets.get("volume")

landing_path = f"/Volumes/{catalog}/{schema}/{volume}/incoming"
checkpoint_path = f"/Volumes/{catalog}/{schema}/{volume}/_checkpoints/parsed_docs"
schema_loc = f"/Volumes/{catalog}/{schema}/{volume}/_schemas/parsed_docs"
parsed_table = f"{catalog}.{schema}.parsed_docs"

print("Drop PDFs here  :", landing_path)
print("Parsed table    :", parsed_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1 · Schema + Volume + landing folder

# COMMAND ----------

spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalog}.{schema}")
spark.sql(f"CREATE VOLUME IF NOT EXISTS {catalog}.{schema}.{volume}")
dbutils.fs.mkdirs(landing_path)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2 · Auto Loader → `ai_parse_document` → Delta
# MAGIC
# MAGIC * `format("cloudFiles")` + `binaryFile` reads each PDF as bytes.
# MAGIC * `trigger(availableNow=True)` processes everything new, then stops (perfect for a job / file-arrival trigger).
# MAGIC * `ai_parse_document` returns a VARIANT with the page elements. We keep the plain text per document and the
# MAGIC   error status, so bad files are visible instead of silently dropped.

# COMMAND ----------

from pyspark.sql import functions as F

raw = (
    spark.readStream.format("cloudFiles")
    .option("cloudFiles.format", "binaryFile")
    .option("pathGlobFilter", "*.pdf")
    .option("cloudFiles.schemaLocation", schema_loc)
    .load(landing_path)
)

from pyspark.sql import types as T


def pdf_to_text(content):
    """Parse PDF bytes with pypdf. Returns (text, error) so a bad file is recorded, not fatal."""
    import io
    from pypdf import PdfReader

    try:
        reader = PdfReader(io.BytesIO(content))
        pages = [(p.extract_text() or "").strip() for p in reader.pages]
        return ("\n\n".join(p for p in pages if p), None)
    except Exception as e:  # corrupt / encrypted PDF
        return (None, str(e)[:300])


pdf_udf = F.udf(
    pdf_to_text,
    T.StructType([T.StructField("text", T.StringType()), T.StructField("error", T.StringType())]),
)

if parser == "ai_parse_document":
    parsed = raw.select(
        F.col("path").alias("source_path"),
        F.col("modificationTime").alias("file_modified_at"),
        F.col("length").alias("file_bytes"),
        F.expr(
            "concat_ws('\\n\\n', transform(cast(ai_parse_document(content, map('version','2.0')):document:elements"
            " AS ARRAY<VARIANT>), e -> e:content::STRING))"
        ).alias("text"),
        F.expr("ai_parse_document(content, map('version','2.0')):error_status::STRING").alias("parse_error"),
        F.current_timestamp().alias("ingested_at"),
    )
else:
    parsed = (
        raw.withColumn("r", pdf_udf("content"))
        .select(
            F.col("path").alias("source_path"),
            F.col("modificationTime").alias("file_modified_at"),
            F.col("length").alias("file_bytes"),
            F.col("r.text").alias("text"),
            F.col("r.error").alias("parse_error"),
            F.current_timestamp().alias("ingested_at"),
        )
    )

query = (
    parsed.writeStream.option("checkpointLocation", checkpoint_path)
    .option("mergeSchema", "true")
    .trigger(availableNow=True)
    .toTable(parsed_table)
)
query.awaitTermination()

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3 · Check the result

# COMMAND ----------

display(
    spark.sql(
        f"""
        SELECT source_path, file_bytes, length(text) AS text_chars, parse_error, ingested_at
        FROM {parsed_table}
        ORDER BY ingested_at DESC
        """
    )
)
