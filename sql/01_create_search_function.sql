-- Run in a SQL editor or notebook AFTER the vector index workspace.rag_demo.doc_chunks_idx is ONLINE/ready.
-- This wraps Vector Search in a Unity Catalog SQL function so a Genie agent can call it as a tool.
CREATE OR REPLACE FUNCTION workspace.rag_demo.search_doc_chunks(
  query STRING COMMENT 'Natural-language question or keywords to semantically match against ingested document chunks (PDFs).'
)
RETURNS TABLE (chunk_id STRING, source_path STRING, chunk_index INT, chunk_text STRING, search_score DOUBLE)
COMMENT 'AI tool: semantic search over Northwind Retail policy PDFs (refund, shipping, warranty). Given a natural-language query, returns the 5 most relevant document chunks with similarity scores. Use this to ground answers about company policies in the actual documents. Call as: SELECT * FROM workspace.rag_demo.search_doc_chunks(''express shipping cost'')'
RETURN
  SELECT chunk_id, source_path, chunk_index, chunk_text, search_score
  FROM vector_search(
    index => 'workspace.rag_demo.doc_chunks_idx',
    query_text => query,
    num_results => 5
  );
