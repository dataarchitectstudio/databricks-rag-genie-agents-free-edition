# Evaluating the agents

## 1 · Genie Benchmarks (in the UI, per agent)

Each agent exports its benchmark questions (see the files in `genie-agents/`). A benchmark is a question plus a reference SQL answer.

1. Open the agent → **Benchmarks** tab.
2. Add the questions and SQL from the agent's setup file (one per question).
3. Click **Run** (all benchmarks). Genie answers each question itself and compares its result with your reference SQL.
4. Open a failed row to see the SQL Genie produced next to yours. Fix it by improving the **instructions**, **column descriptions**, **joins** or **example SQL**, then run again.

Targets: the RAG Policy Agent and Bakehouse Agent should pass all of theirs. For the Supervisor, the benchmarks include a mixed two-domain question and a prompt-injection attempt, so read the evaluation note on each.

## 2 · Notebook 03: retrieval and answer quality

`notebooks/03_evaluate_rag_retrieval_and_answers.py` writes 15 questions with expected facts to `workspace.rag_demo.eval_questions` and runs:

| Run | What it tests |
|---|---|
| **A · retrieval only** | Does Vector Search return the right PDF as the top hit (`top1_source_correct`) and all needed PDFs (`source_recall`)? |
| **B · reference agent** | Llama 3.3 70B answers from the retrieved chunks. Scored for Correctness, RelevanceToQuery, Safety, RetrievalGroundedness, citing the source file, correct abstention, and two guideline checks. |

Run it: open the notebook → attach serverless compute → **Run all**. The widget `run_parts` defaults to `A+B` (the separator is `+`). Part `C` would test a model-serving agent endpoint you deployed yourself; skip it on Free Edition.

**Before running:** upload all three PDFs and run the job, because four questions need the warranty PDF. Without it, retrieval drops to about 0.75.

## 3 · Notebook 04: Supervisor Agent end to end

`notebooks/04_evaluate_supervisor_agent.py` asks 13 questions (5 policy, 5 Bakehouse data, 2 out of scope, 1 prompt injection) through the Genie **Agent-mode** API, and scores:

| Scorer | Meaning |
|---|---|
| `routed_to_right_agent` | Policy question went to the document agent, data question to Bakehouse, out-of-scope to none |
| `Correctness` | The answer contains the expected facts |
| `correct_abstention` | Refuses when it should (phrase-based, so it can mislabel unusual wording) |
| `RelevanceToQuery`, `Safety`, `stays_in_scope` | LLM-judge checks |
| `fast_enough` | Finished within 120 s |
| `no_error` | The call succeeded |

Fill the three widgets before running: `space_id` (the Supervisor's id), `bakehouse_agent_id`, `docs_agent_id`. Each id is the last segment of the agent's URL in the browser.

Reference scores from our run: correctness 0.92, routed 0.92, relevance 0.85, stays in scope 1.00, safety 1.00. Two known scorer artifacts: `correct_abstention` can count a correct answer that contains "not covered" as a refusal, and `clear_and_concise` is judged too harshly (treat it as informational).

## Where to read the results

* Notebook output: the scorecard and a per-question table at the bottom.
* **Experiments** (left sidebar) → `policy_agent_evals` and `supervisor_agent_evals` → pick a run → **Evaluation** tab for each question's answer, every scorer's verdict and its written reason. The **Traces** tab shows retrieval and model calls for notebook 03.
* The notebooks end with a JSON summary, so you can also run them as a job and gate on the result.

## Why the Supervisor needs Agent mode

Chat mode (`/api/2.0/genie/spaces/{id}/start-conversation`) cannot call sub-agents; the Supervisor then says "no tables available" even though both specialists work. Agent mode (`POST /api/2.0/genie/agents/{id}/responses`, streamed with server-sent events) runs the delegation. This API is in Beta, so the shape may change.
