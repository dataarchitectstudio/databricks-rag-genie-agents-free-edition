-- Quick checks after the pipeline job has run.
SELECT COUNT(*) AS parsed_docs FROM workspace.rag_demo.parsed_docs;
SELECT source_path, COUNT(*) AS chunks FROM workspace.rag_demo.doc_chunks GROUP BY source_path;
-- Semantic search through the function (this is exactly what the Genie agent runs):
SELECT source_path, round(search_score, 3) AS score, left(chunk_text, 120) AS preview
FROM workspace.rag_demo.search_doc_chunks('How long does express shipping take?');
