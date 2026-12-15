# Queensland Road Crash Data Analyst Agent

Ask a question about Queensland road crashes in plain English. An AI agent reads the
database schema, writes and runs SQL, checks its own results, and answers with the
exact queries it ran and a chart.

**▶ Live app:** <https://qld-crash-agent.streamlit.app/>  
*Free-tier hosting: 10 questions per visit, and the app may take a moment to wake up if nobody has used it recently.*

<!-- Demo GIF goes here (Step 10, part 2) -->

## Highlights

- **Agent loop written by hand.** Built directly on the Gemini Python SDK (`google-genai`), with no agent framework, so every step of the loop is visible and testable.
- **Evaluated with a test set.** 33 questions with hand-verified gold SQL: **26/27 (96%)** answer accuracy on the dev set, **6/6** on a holdout set that was run only once.
- **Self-correcting.** SQL errors, empty results and all-NULL results go back to the model with a hint, so it can fix its query and retry.
- **Guardrails in code, not just in the prompt.** Read-only connection, exactly one SELECT per query, file access blocked, 100-row cap, 10-step limit, and a fixed sentence when the data can't answer.
- **Transparent.** The "Show SQL and steps" panel is built from the app's own execution log, not from the model's description of what it did.
- **Real public data.** 415,407 crash records from Queensland's Department of Transport and Main Roads (CC BY 4.0).

## Architecture

```mermaid
flowchart TD
    U["User question in plain English"] --> APP

    subgraph UI["Streamlit app: app.py"]
        APP["Chat input<br/>max 10 questions per visit, 300 characters"]
        OUT["Answer + 'Show SQL and steps' panel + chart"]
    end

    APP --> LOOP

    subgraph AGENT["Agent loop: agent.py, max 10 steps"]
        LOOP["Send conversation + tool declarations to Gemini"]
        DECIDE{"Did Gemini request a tool?"}
        RUN["Run the tool and log the SQL + result"]
        LOOP --> DECIDE
        DECIDE -->|yes| RUN
        RUN -->|"result, error or hint"| LOOP
    end

    LOOP <-->|API call| GEMINI["Gemini API: gemini-3.5-flash-lite<br/>system prompt from prompts.py"]

    RUN --> TOOLS["Tools: tools.py<br/>get_schema() and run_sql(query)"]
    TOOLS -->|"read-only, one SELECT, 100-row cap"| DB[("DuckDB<br/>data/crashes.duckdb")]
    CSV["Queensland TMR crash CSVs<br/>data.qld.gov.au"] -->|load_data.py| DB

    DECIDE -->|"no: final answer + execution log"| OUT
    EVAL["eval_run.py<br/>33-question test set"] -.->|"same ask() function"| LOOP
```

The app and the evaluation runner both call the same `ask()` function, so the accuracy
numbers describe the code that is deployed. Gemini never touches the database directly:
it can only *request* a tool call, and the Python code decides whether to run it.

## How the agent loop works

The core idea: **Gemini can only *ask* for a tool. The Python code decides whether to run it.**

Example question: *"How many fatal crashes were there in 2024?"*

| Step | Gemini's turn | What the code does |
|---|---|---|
| 1 | Requests `get_schema()` | Returns every table and column, including the real category values (e.g. `crash_severity` = `'Fatal'`, `'Hospitalisation'`, ...) so the model doesn't have to guess them |
| 2 | Requests `run_sql` with `SELECT COUNT(*) AS fatal_crashes FROM crashes WHERE crash_severity = 'Fatal' AND crash_year = 2024` | Checks it is exactly one SELECT, runs it on a read-only connection, logs the SQL and the result (**273**), and sends the result back |
| 3 | Requests no tool; writes the final answer: "There were 273 fatal crashes in Queensland in 2024." | The loop ends. The app shows the answer, plus the execution log in "Show SQL and steps" |

**Details that matter:**

- **The API is stateless.** Gemini remembers nothing between requests, so the code keeps the whole conversation (question, tool requests, tool results) and resends it every step.
- **Two ways out of the loop.** Either Gemini answers without requesting a tool, or the 10-step cap is reached. The cap stops a confused model from looping forever and using up the free quota.
- **Errors are returned to the model, not raised.** `run_sql` never crashes the app. SQL errors, empty results and all-NULL results go back to Gemini with a short hint, so it can fix the query and try again. Example: when a user misspelled "Toowoomba", the agent searched the suburb names, then the council areas, found `'Toowoomba Region'` and answered from that. All three queries appear in the SQL panel.