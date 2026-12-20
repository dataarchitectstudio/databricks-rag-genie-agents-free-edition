# Debugging an Agent or RAG System on Databricks

**The interview question this answers:** *"Your RAG agent is giving wrong answers. How do you find out why, and how do you fix it?"*

The short answer: **trace it, score it, find the first layer that is wrong, fix only that layer, and re-test on the same questions.** The rest of this page shows how.

> Databricks now calls Vector Search **AI Search** and Genie Spaces **Genie Agents**. The code in this project still uses the older names, so you will see both.

---

## 1 · The core idea: five layers

A RAG or agent system is a chain. **If an early layer is wrong, every later layer looks wrong too**, so never start by rewriting the prompt. Find the *first* wrong layer.

![Where a RAG or agent system can go wrong](assets/layers.svg)

| Layer | Ask | Check |
|---|---|---|
| 1 · Ingest | Is the PDF text in my table? | Row counts, read `parsed_docs` |
| 2 · Index | Are the chunks indexed and up to date? | Chunk count vs index row count |
| 3 · Retrieve | Is the answer chunk in the top results? | Run the search by hand, or read the retriever span |
| 4 · Generate | Does the answer use only the retrieved text? | Compare the answer with the chunks in the trace |
| 5 · Agent | Right agent or tool? Question split correctly? | Tool calls in the trace, Genie Monitor tab |

---

## 2 · How do you know it is not performing well?

| Signal | Where |
|---|---|
| Users click **Fix it** or **Request review** | Genie Agent chat, reviewed on the **Monitor** tab |
| Benchmark accuracy drops | Genie Agent → **Benchmarks** → **Evaluations** |
| Judge scores drop (relevance, groundedness, correctness) | MLflow experiment → **Evaluation runs**, or the **Assessments** column in **Traces** |
| Errors or slow requests | **Traces** tab: filter `State = ERROR`, sort by **Execution time** |

Key point: **measure before you tune.** Keep a fixed set of real questions with known right answers, so you can tell whether a change helped or hurt.

---

## 3 · Tracing: see inside one request

A **trace** records one request: the question, the answer and every step in between (model calls, retrieval, tool calls) with inputs, outputs, time, tokens and cost. With only input and output you cannot tell which step failed. With a trace you can.

**Turn it on**

```python
import mlflow
mlflow.set_experiment("/Users/<you>/my_agent_traces")

mlflow.langchain.autolog()            # automatic, for supported libraries

@mlflow.trace(span_type="RETRIEVER")  # manual: mark your search step
def retrieve(question, k=3):
    ...
```

Marking the search step as `RETRIEVER` matters: the retrieval judges only work when a trace has at least one RETRIEVER span.

**Read it**

1. **Experiments** → your experiment → **Traces** tab.
2. Find a bad one: filter `State = ERROR`, filter an assessment (for example `is_correct = false`), or sort by **Execution time**.
3. Click it → **Details & Timeline**. Left: the span tree with a waterfall of durations. Centre: each span's **Inputs / Outputs**, **Attributes**, **Events** (exceptions). Right: **Assessments** (scores and the judge's written reason).

![Trace detail view](https://docs.databricks.com/aws/en/images/mlflow3-genai/tracing/trace-detail-overview-new.png)

Read the spans in this order:

![Anatomy of one trace](assets/trace-anatomy.svg)

**Genie Agents:** use **Show code** to read the SQL Genie wrote, the **Monitor** tab to review questions and ratings, and **Genie Code** (open it from a response) to diagnose and propose fixes.

---

## 4 · Score it: which judge points at which layer

An **LLM judge** scores a trace and writes a reason. These are the built-in ones:

| Judge | Asks | Needs expected answer | Layer |
|---|---|---|---|
| `RetrievalRelevance` | Are the retrieved chunks relevant? | No | Retrieve |
| `RetrievalSufficiency` | Do the chunks hold *all* the facts needed? | Yes | Index, Retrieve |
| `RetrievalGroundedness` | Is the answer backed by the chunks (no hallucination)? | No | Generate |
| `Correctness` | Does it match the known answer? | Yes | Generate |
| `ToolCallCorrectness` | Right tool and arguments? | Yes | Agent |

```python
from mlflow.genai.scorers import RetrievalRelevance, RetrievalSufficiency, RetrievalGroundedness, Correctness

mlflow.genai.evaluate(
    data=[{"inputs": {"question": "How long is the warranty on electronics?"},
           "expectations": {"expected_facts": ["3 years"]}}],
    predict_fn=my_agent,
    scorers=[RetrievalRelevance(), RetrievalSufficiency(), RetrievalGroundedness(), Correctness()],
)
```

**How to read the scores**

```mermaid
%%{init: {'theme':'base','themeVariables':{'fontFamily':'Inter, Segoe UI, Arial','fontSize':'14px','lineColor':'#64748B'}}}%%
flowchart LR
    A["Relevance low<br/>or chunk missing"]:::r --> A1["Retrieval"]:::f
    B["Sufficiency low<br/>chunks incomplete"]:::o --> B1["Index or chunking"]:::f
    C["Groundedness low<br/>claims not in chunks"]:::g --> C1["Generation or prompt"]:::f
    D["Right tool not used"]:::p --> D1["Agent routing"]:::f
    classDef r fill:#FEF3C7,stroke:#D97706,stroke-width:2px,color:#78350F
    classDef o fill:#FFEDD5,stroke:#EA580C,stroke-width:2px,color:#7C2D12
    classDef g fill:#DCFCE7,stroke:#16A34A,stroke-width:2px,color:#14532D
    classDef p fill:#FCE7F3,stroke:#DB2777,stroke-width:2px,color:#831843
    classDef f fill:#E0E7FF,stroke:#4F46E5,stroke-width:2px,color:#312E81
```

**Genie Benchmarks:** a benchmark is a question plus a correct answer (a SQL answer, an evaluation note, or both). A judge rates each response **Good** or **Bad** and explains why.

1. Agent → **Benchmarks** → **Add benchmark**.
2. Choose **Agent** mode for a Supervisor (Chat mode cannot call sub-agents).
3. **Run benchmarks** → open the **Evaluations** tab → click a question → read **Judge analysis**.

![Benchmark evaluations](https://docs.databricks.com/aws/en/images/genie/benchmark-evals.png)

---

## 5 · Debug playbook: symptom, confirm, fix

### RAG

| Symptom | Confirm | Fix |
|---|---|---|
| "I don't know", but the PDF has the answer | `SELECT source_path, COUNT(*) FROM workspace.rag_demo.doc_chunks GROUP BY source_path;` is the file missing? | Upload to the Volume and run the job. |
| File is ingested but not found | Compare `SELECT COUNT(*) FROM doc_chunks` with `idx.status.indexed_row_count` | Index not synced. A **Triggered** index syncs only when you call `index.sync()`; a **Continuous** one syncs in seconds but costs more. Source table needs **Change Data Feed** on. |
| Right chunk exists but is not in the top results | Run `search_doc_chunks('<exact question>')`; check rank and scores | Raise `num_results` (we use 5), use **hybrid** search for exact terms and codes, add the **reranker**, add a metadata **filter**. |
| Chunks relevant but answer is incomplete | Read neighbouring chunks by `chunk_index` | Adjust chunk size and overlap (we use 1,000 / 150), re-run notebook 02. |
| Answer says things not in the chunks | `RetrievalGroundedness` low; LLM span inputs vs outputs | Prompt: "answer only from the retrieved text, cite the source, else say you don't know". Check the chunks really reach the prompt. |
| Slow | Waterfall in the trace | Fix the longest step (long prompt, reranker, slow SQL). |

Useful facts: only **indexed columns** can be returned or filtered; hybrid search returns up to 200 results; the reranker adds a little latency but Databricks recommends trying it for RAG; send `debug_level: 1` to see `ann_time` and `reranker_time`.

### Agent and Genie

| Symptom | Fix |
|---|---|
| Supervisor ignores a sub-agent | Ask in **Agent mode**; give the user **CAN VIEW** on the sub-agent; rewrite sub-agent descriptions to say which questions each answers. |
| Genie misunderstands a business term | Put the definition in the **instructions**. |
| Wrong table or column | Better descriptions, **example SQL**, hide overlapping columns. |
| Wrong filter value (`California` vs `CA`) | Turn on **Example values** and **Value dictionaries**. |
| Wrong joins | Define foreign keys in Unity Catalog or join relationships in the agent. |
| Wrong totals | Define the metric as a **SQL expression**; use a pre-aggregated view if needed. |
| Must be reliable for one question | Add a **trusted asset** (verified answer). |
| Slow or timing out | Check query history; SQL is cancelled after 5 min, a message after 30 min. Shorten examples, use views. |

Limits worth knowing: one question can start up to **20** sub-agent runs, nested up to **5** levels deep.

---

## 6 · Prove the fix and keep it fixed

```mermaid
%%{init: {'theme':'base','themeVariables':{'fontFamily':'Inter, Segoe UI, Arial','fontSize':'14px','lineColor':'#64748B'}}}%%
flowchart LR
    T["Trace"]:::a --> F["Find the issue"]:::b --> X["Fix one thing"]:::e --> E["Re-run the same test set"]:::f --> M["Monitor production"]:::g --> F
    classDef a fill:#DBEAFE,stroke:#2563EB,stroke-width:2px,color:#1E3A8A
    classDef b fill:#FEE2E2,stroke:#DC2626,stroke-width:2px,color:#7F1D1D
    classDef e fill:#DCFCE7,stroke:#16A34A,stroke-width:2px,color:#14532D
    classDef f fill:#CCFBF1,stroke:#0F766E,stroke-width:2px,color:#134E4A
    classDef g fill:#FCE7F3,stroke:#DB2777,stroke-width:2px,color:#831843
```

1. **Change one thing at a time**, then re-run the same questions.
2. **Turn every real failure into a test** (Genie: **Add as benchmark**).
3. **Check for regressions** across the whole set, not just the fixed question.
4. **Monitor production** with the same scorers on a sample of live traces (Beta):

```python
from mlflow.genai.scorers import Safety, ScorerSamplingConfig
Safety().register(name="safety").start(sampling_config=ScorerSamplingConfig(sample_rate=1.0))
```

---

## 7 · Interview questions

**Q1. Your RAG agent gives a wrong answer. How do you debug it?**

1. Open the trace and check the retriever span: is the right chunk there?
2. No: it is an ingestion, index or retrieval problem.
3. Yes: check the LLM span. Is the chunk in the prompt, and does the answer stick to it?
4. Fix only that layer, then re-run the same test set.

**Q2. How do you tell a retrieval problem from a generation problem?**

1. Retrieval: `RetrievalRelevance` or `RetrievalSufficiency` is low, or the chunk is missing from the retriever span.
2. Generation: the chunks are right but `RetrievalGroundedness` or `Correctness` is low.

**Q3. What is a trace and what does a span give you?**

1. A trace is the full record of one request.
2. Each span is one step (retriever, LLM, tool) with inputs, outputs, duration and errors.
3. The waterfall shows where it failed or where time went.

**Q4. The document is indexed but the agent never finds it. Why?**

1. Is `indexed_row_count` equal to the table count? A Triggered index needs `sync()`.
2. Is Change Data Feed on, and is the column actually indexed?
3. Is a filter excluding it, or `num_results` too low?
4. Still missing: try hybrid search or a reranker.

**Q5. When do you use hybrid search or a reranker?**

1. Hybrid: users search exact terms (codes, names, IDs) that embeddings handle poorly.
2. Reranker: the right chunk is retrieved but ranked low. It adds a little latency.

**Q6. How do you evaluate an agent systematically?**

1. Build a fixed question set with expected facts.
2. Run `mlflow.genai.evaluate()` with built-in judges.
3. Compare runs before and after each change.
4. Monitor production with the same scorers. For Genie, run benchmarks in Agent mode.

**Q7. The Supervisor answers from the wrong sub-agent. What do you check?**

1. Mode: sub-agents run only in Agent mode.
2. Permission: the user needs CAN VIEW on the sub-agent.
3. Descriptions and routing instructions: say which questions each agent answers.
4. Add a benchmark for the failing question.

**Q8. Genie writes wrong SQL. What do you do?**

1. Click **Show code** and read the SQL.
2. Fix the cause: instructions, column descriptions, example SQL, value dictionaries, joins, SQL expressions.
3. Add a trusted asset for critical questions.

**Q9. How do you reduce hallucinations?**

1. Prompt: answer only from the retrieved text, else say "I don't know".
2. Make sure the right chunks reach the prompt.
3. Measure with `RetrievalGroundedness`, and improve retrieval so weak chunks do not mislead.

**Q10. How do you know a fix did not break something else?**

1. Re-run the full test set, not just the fixed question.
2. Compare scores with the previous run.
3. Keep every past failure as a permanent test.

---

## Sources

* Agent observability and quality: https://docs.databricks.com/aws/en/mlflow3/genai/agent-observability-and-quality
* Tracing overview: https://docs.databricks.com/aws/en/mlflow3/genai/tracing/overview
* View traces in the MLflow UI: https://docs.databricks.com/aws/en/mlflow3/genai/tracing/observe-with-traces/ui-traces
* Evaluate and improve: https://docs.databricks.com/aws/en/mlflow3/genai/eval-monitor/
* Built-in LLM judges: https://docs.databricks.com/aws/en/mlflow3/genai/eval-monitor/concepts/judges/
* Production monitoring (Beta): https://docs.databricks.com/aws/en/mlflow3/genai/eval-monitor/production-monitoring
* AI Search (Vector Search): https://docs.databricks.com/aws/en/ai-search/ai-search
* Create an AI Search index: https://docs.databricks.com/aws/en/ai-search/create-ai-search
* Query an AI Search index: https://docs.databricks.com/aws/en/ai-search/query-ai-search
* Troubleshoot Genie Agents: https://docs.databricks.com/aws/en/genie-agents/troubleshooting
* Test and monitor a Genie Agent: https://docs.databricks.com/aws/en/genie-agents/monitor

Tips on chunk size and overlap and "change one thing at a time" are general practice, not stated in the Databricks docs.
