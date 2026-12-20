# Agent 1 · RAG Policy Agent (documents)

Answers questions about the Northwind Retail PDFs by calling the Vector Search index through the SQL function `search_doc_chunks`.

**Prerequisites:** pipeline job finished, index `workspace.rag_demo.doc_chunks_idx` is ready, and `sql/01_create_search_function.sql` has been run.

## Create it (UI)
1. Left sidebar → **Genie** → **New** (create a new Genie agent).
2. **Name:** `RAG Demo Document Chunk Index Agent`
3. **Description:** paste the text below.
4. **Data / tables:** add `workspace.rag_demo.doc_chunks`.
5. **Functions (SQL functions / tools):** add `workspace.rag_demo.search_doc_chunks`.
6. **Compute:** select a serverless SQL warehouse.
7. Fill the **Instructions**, **column descriptions**, **sample questions** and **Benchmarks** from the sections below.
8. Test it, then run the Benchmarks (see `docs/evals.md`).

## Description
```
This Agent enables retrieval and analysis of segmented document content using a vector-based index for search and similarity comparison.

**Capabilities:**
- Identify and analyze document segments (chunks) by source, chunk index, and content.
- Support advanced searches, including similarity or semantic queries, based on chunk-level vector embeddings.
- Track and manage document changes through chunk-level indexing and delta sync.

**Limitations:**
- Does not provide full document context or reconstruction; analysis is limited to individual chunks.
- Lacks metadata beyond source path and chunk information; no author, timestamp, or document type details.
- Not designed for traditional structured data analysis like sales or transactional metrics.
```

## Table description (on `doc_chunks`)
Chunked text from ingested Northwind Retail policy PDFs (refund/returns and shipping policies). One row per document chunk; this table backs the Vector Search index queried by the search_doc_chunks function. Policy content lives in chunk_text, and each chunk belongs to a source PDF named in source_path.

## Column descriptions
| Column | Description |
|---|---|
| `chunk_id` | Unique ID (hash) of the chunk. Also returned as chunk_id by the search_doc_chunks function. |
| `chunk_index` | 0-based position of the chunk within its source document. Lower numbers appear earlier in the PDF. |
| `chunk_text` | Full text of the chunk. This is the policy content used to answer questions. |
| `ingested_at` | Timestamp (UTC) when the chunk was ingested. |
| `source_path` | Full path of the source PDF in the workspace volume, e.g. dbfs:/Volumes/workspace/rag_demo/docs/incoming/refund_policy.pdf. The file name identifies the policy (refund_policy, shipping_policy). |

## General instructions (paste in the Instructions box)
```
This agent answers questions about Northwind Retail policy documents (refund/returns and shipping). For any question about policy content, call the SQL function workspace.rag_demo.search_doc_chunks, passing the user's question as the query parameter: it performs semantic search over the ingested document chunks and returns the five most relevant chunks with a search_score, where a higher score means more relevant. Answer only from the returned chunk_text and name the source file from source_path; if nothing relevant is retrieved, say so. Use the attached table workspace.rag_demo.doc_chunks directly only for questions about the ingested documents themselves (for example, how many chunks exist or which files were ingested), not for finding policy content. chunk_index is the 0-based position of a chunk within its document.
```

## Sample questions
- What is the refund window for returns?
- How long does express shipping take and what does it cost?
- Which items cannot be returned?
- How many document chunks have been ingested, and from which files?

## Benchmarks (Benchmarks tab → Add benchmark → question + SQL answer)
**Q:** How long does express shipping take and what does it cost?

```sql
SELECT chunk_text, source_path FROM workspace.rag_demo.search_doc_chunks('How long does express shipping take and what does it cost?') WHERE source_path LIKE '%shipping_policy.pdf'
```

**Q:** What is the refund window for returns?

```sql
SELECT chunk_text, source_path FROM workspace.rag_demo.search_doc_chunks('What is the refund window for returns?') WHERE source_path LIKE '%refund_policy.pdf'
```

**Q:** How many document chunks have been ingested, and from which files?

```sql
SELECT source_path, COUNT(*) AS chunk_count FROM workspace.rag_demo.doc_chunks GROUP BY source_path
```

Add one more benchmark for each additional PDF you upload, for example the warranty question:

```sql
SELECT chunk_text, source_path FROM workspace.rag_demo.search_doc_chunks('How long is the warranty on electronics and is water damage covered?') WHERE source_path LIKE '%warranty_update_dec2026.pdf'
```

Full exported configuration (reference only): `exported/rag_policy_agent.json`.
