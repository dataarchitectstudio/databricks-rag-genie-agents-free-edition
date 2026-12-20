# Free Edition limits and fixes

| Symptom | Cause | Fix |
|---|---|---|
| `ai_parse_document` fails with "Access to this model is disabled for your workspace" | The AI parsing models are not enabled on some Free Edition workspaces | Keep the `parser` widget on `pypdf` |
| `%pip install` cell fails in a serverless job | Version resolution problem with newer MLflow extras, seen with agent-deploy notebooks | Not used by notebooks 01/02. For 03/04 the install line is `mlflow[databricks]>=3.5 httpx`; if it fails, check the full pip error in the cell output |
| Supervisor answers "no tables available" | Tested in Chat mode, or through the Chat API | Use Agent mode in the UI and the `/genie/agents/{id}/responses` API |
| `'str' object has no attribute 'value'` creating the Vector Search endpoint | The SDK needs the enum | Already fixed in notebook 02 (`EndpointType.STANDARD`) |
| `'dict' object has no attribute 'as_dict'` creating the index | The SDK needs typed spec classes | Already fixed in notebook 02 |
| Index shows fewer rows than `doc_chunks` right after the job | Sync finishes shortly after the API returns | Notebook 02 now waits until `indexed_row_count` equals the table count |
| Notebook 03 returns an empty scorecard | `run_parts` was given with commas | Use `+`: `A+B` |
| Playground-built agent deployed as an endpoint returns `404 'system.ai.<model>' does not exist` | The Playground export calls a Unity Gateway model name that does not exist in Free Edition workspaces | Use the Genie agents instead of a deployed Playground agent |
| Retrieval scores low | The warranty PDF is not uploaded, so four questions have no source | Upload all three PDFs and run the job |
| `Error: unknown flag` when running a `.sql` file through the CLI | Leading `--` comments are read as flags | Paste the SQL into the SQL editor instead |

## Updating a document

Upload a new version under a new file name. Auto Loader tracks files by path, so overwriting a file with the same name is not detected. Delete the old file's rows from `parsed_docs` and `doc_chunks` if the old version must disappear from search.
