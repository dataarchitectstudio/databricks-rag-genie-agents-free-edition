# Genie with and without an ontology

**One idea:** an AI agent that queries your tables can only be as right as the *meaning* you give it. This demo proves it with numbers.

We ask a Databricks Genie agent the **same five business questions on the same data**, twice:

1. with **plain tables** (no meaning), and
2. with an **ontology** (meaning, links and trust added in Unity Catalog).

![Same question, two answers](diagrams/01-same-question-two-answers.svg)

## Files

| File | What it does |
|---|---|
| [01_Genie_WITHOUT_Ontology.ipynb](01_Genie_WITHOUT_Ontology.ipynb) | builds the plain tables, works out the true answers, asks Genie, grades it |
| [02_Genie_WITH_Ontology.ipynb](02_Genie_WITH_Ontology.ipynb) | copies the same data, adds each ontology piece step by step (code plus the UI clicks), asks the same questions, compares |

Run them in order on serverless compute. Import with **Workspace → Import**.

## The data

QuickKart, a made-up quick-commerce app.

| Table | What it holds |
|---|---|
| `fct_orders` | 120,000 orders. Status is a number code, test orders have `tst_flg = 1`, `amt` is before discount |
| `dim_stores` | 40 stores in 8 cities |
| `orders_snapshot_v1` | an old, partial copy of the orders (a trap) |

## What "ontology" means here

Think of it as everything that tells Genie **what the data means**, not only what it contains.

| Piece | Plain-English job |
|---|---|
| Comments | explain the columns and codes (`st_cd = 2` means cancelled) |
| Keys | say how tables join |
| Metric view | one governed formula for each KPI |
| Domain | the business area that owns the data |
| Page | the written definition of a business term |
| Certification | *certified* = trust it, *deprecated* = avoid it |

![Building the ontology layer by layer](diagrams/02-building-the-ontology.svg)

## Semantic layer vs ontology

People mix these up. The short version: **the semantic layer is one part of the ontology.**

![Semantic layer vs ontology](diagrams/03-semantic-layer-vs-ontology.svg)

| | Semantic layer | Ontology |
|---|---|---|
| Question it answers | *How do I calculate it?* | *What is it, how does it connect, can I trust it?* |
| What it holds | metric formulas and dimensions | the formulas **plus** meanings, relationships, glossary, ownership and trust labels |
| In Databricks | **metric view** | metric view + comments + keys + domain + Pages + certification |
| Example: "active customer" | active = bought in the last 30 days | what a customer is, that it joins to orders by `customer_id`, which domain owns it, the Page that defines it, and whether the source table is certified |
| If it is missing | every query invents its own `SUM`; two people get two numbers | Genie cannot read the codes, picks the stale table, or does not know a term |
| Who feels it | dashboards, SQL, any tool that asks for a KPI | humans and AI agents that must understand the business |

**Rule of thumb:** the semantic layer gives the *same number* everywhere. The ontology also gives the *same meaning* everywhere.

Note: vendors use these two words loosely. This README uses them the way the demo does: the metric view is the semantic layer, and the full set of Unity Catalog objects is the ontology.

## Result of the run

| Question | True answer | No ontology | Comments, keys, certification (no metric view) | Full ontology |
|---|---|---|---|---|
| Total revenue | 51,418,208.79 | 68,960,308 ✗ counts cancelled, returned and test orders | ✓ | ✓ |
| Average order value | 551.61 | 574.67 ✗ averages every order | ✓ | ✓ |
| Active customers | 18,029 | 28,689 ✗ every customer ever | 27,493 ✗ no 30-day window | ✓ |
| Cancellation rate | 11.98 % | 0 ✗ guessed `st_cd = 0` | ✓ | ✓ |
| Top city and revenue | BLR, 12,897,725 | BLR but 17,260,799 ✗ | ✓ | ✓ |
| **Score** | | **0 / 5** | **4 / 5** | **5 / 5** |

What to take from it:

1. **Comments do most of the work.** Once the codes and `amt` are explained, Genie stops counting cancelled and test orders.
2. **The metric view (semantic layer) fixes what comments cannot.** "Active customer" needs a 30-day window, and only the governed measure carries it.
3. **Domain, Pages and certification help people find and trust the right asset.** This test did not isolate their effect on the Genie agent.

## Set up the ontology by hand, step by step

Do these in order on the `quickkart_ontology` schema (notebook 2 creates it; the same steps work on any schema).

**Before you start:** you need `MANAGE DISCOVER` to create domains (workspace admins have it) and `ASSIGN` on the `system.certification_status` tag to certify.

**Step 1. Comments**
1. Sidebar **Catalog** → `workspace` → `quickkart_ontology` → click a table.
2. On **Overview**, click the pencil next to the description, type it, **Save**.
3. In **Columns**, click each column's description cell and type it. Explain the codes, for example `st_cd`: 1 = delivered, 2 = cancelled, 3 = returned and refunded, 4 = still in progress. (**AI generate** gives a first draft to correct.)

**Step 2. Keys** (done with SQL; run it in a SQL editor)
```sql
ALTER TABLE workspace.quickkart_ontology.dim_stores ADD CONSTRAINT pk_stores PRIMARY KEY (str_cd);
ALTER TABLE workspace.quickkart_ontology.fct_orders ADD CONSTRAINT pk_orders PRIMARY KEY (ord_id);
ALTER TABLE workspace.quickkart_ontology.fct_orders ADD CONSTRAINT fk_orders_store
  FOREIGN KEY (str_cd) REFERENCES workspace.quickkart_ontology.dim_stores(str_cd);
```
The key columns must be `NOT NULL` first; notebook 2 shows that line.

**Step 3. Metric view**
1. **Catalog** → `quickkart_ontology` → **Create** → **Metric view**.
2. Paste the YAML from notebook 2, step 3 (Net Revenue, Average Order Value, Active Customers, Cancellation Rate) → **Save**.

**Step 4. Governed tag and domain**
1. **Catalog** → **Govern** → **Governed tags** → **Create governed tag**. Key `QuickKart_Commerce`, add a description, **Create**.
2. Sidebar **Discover** → **Create domain**. Pick that tag, fill **Display name**, **Subtitle**, **Description** → **Create**.
3. A new domain is a draft. Open it → **Edit Sections** → **Publish**.

**Step 5. Add assets to the domain**
- From the domain: **Add to Domain** → **Catalog** → pick the tables and the metric view → **Add**.
- Or from a table: **Overview** → **Tags** → **Add tags** → `QuickKart_Commerce` → **Save**.

**Step 6. Pages (glossary)**
1. **Discover** → **Pages** → **Create page**.
2. Confirm the domain. Fill **Title**, **Synonyms**, **Description** and the body (definition, formula, example).
3. Add the metric view and tables under **Related assets**.
4. **Save as draft**, then **Publish**. Only published Pages are used for everyone.
5. Repeat for Net Revenue, Active Customer, Cancellation Rate and Order Status Codes.

**Step 7. Certification**
1. Open each good table or the metric view in **Catalog**.
2. **⋮** → **Assign certification** → **Certified** → **Save**.
3. For the stale `orders_snapshot_v1`, choose **Deprecated**.

**Step 8. Check it**
- **Discover** shows the domain card without a draft icon.
- The domain lists your assets, and **Pages** shows no *Draft* badge.
- Catalog shows 3 certified, 1 deprecated, and text on every column.

**Step 9. Ask Genie**
1. **Genie** → **New** → add `mv_orders`, `fct_orders`, `dim_stores`, `orders_snapshot_v1` → **Create**. Write no extra instructions.
2. Ask the five questions and compare with the true answers above.

## Gotchas

- A new Page is a **draft** unless the create call sends `"state": "PUBLISHED"`.
- The Genie agent API wants metric views under `data_sources.metric_views` and tables under `data_sources.tables`.
- Genie can return numbers like `5.14E7`, so the grader compares numbers, not text.
- The diagrams animate when viewed in a browser or on GitHub. Some Markdown previews show them as still images.
