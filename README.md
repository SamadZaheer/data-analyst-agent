# Queensland Road Crash Data Analyst Agent

Ask a question about Queensland road crashes in plain English. An AI agent reads the
database schema, writes and runs SQL, checks its own results, and answers with the
exact queries it ran and a chart.

**Built with:** Python · SQL · DuckDB · Google Gemini API · Streamlit · pandas · Altair

**Try asking:** "How many fatal crashes were there in 2024?" · "Show fatal crashes per year from 2015 to 2024" · "Which day of the week had the most crashes in 2024?"

**▶ Live app:** <https://qld-crash-agent.streamlit.app/>  
*Free hosting: if you see a "gone to sleep" screen, click the button to wake it (about 30 seconds).
Some workplace networks block the app (it keeps loading); the demo video below shows the full flow.
Limit: 10 questions per visit.*

https://github.com/user-attachments/assets/ec920b95-2258-410b-a165-b4d3517b5bf9

*80 seconds demo: a simple question with its SQL, a trend chart, self-correction on a misspelled place name, and a refusal.*

## Highlights

- **Measured, not assumed.** Tested on 33 questions with hand-checked answers: **26/27 (96%)** correct on the development set and **6/6** on a separate test set that was run only once.
- **Built from scratch, no agent framework.** The agent loop (~130 lines) calls Google's Gemini API directly (`google-genai`), so every step is visible and testable.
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

## Evaluation

### Test set
33 questions, each with a **gold SQL query** whose answer I verified by hand (with a second
query method, totals that must reconcile, or published figures):

| Split | Easy | Medium | Hard | Unanswerable | Total |
|---|---|---|---|---|---|
| Dev (used while improving the prompt) | 6 | 7 | 8 | 6 | 27 |
| Holdout (run once, at the end) | 1 | 2 | 2 | 1 | 6 |

The hard questions are built from known traps in the data: pre-aggregated tables that need
`SUM()` instead of `COUNT(*)`, the Brisbane police region vs the Brisbane City council area,
property-damage-only crashes not being recorded after 2010, and 2025 covering only January to June.
Each trap was checked to give a *different* number from the correct answer. The unanswerable
questions include a prompt-injection attempt and questions about data the dataset doesn't contain.

### Scoring
Scoring is rule-based and deterministic (no LLM-as-judge, so a re-score always gives the same result
and uses no API quota):

- **Numbers:** every number in the gold result must appear in the answer (compared as numbers, with
  rounding rules, and the echoed SQL removed first so the query text can't pass the check).
- **Top value:** the gold "winner" must appear in the answer's first paragraph, not just somewhere in a table.
- **Refusal:** unanswerable questions must use one fixed sentence: *"This question cannot be answered
  with the available data."* A refusal on an answerable question counts as a failure.

Two metrics:
- **Answer accuracy:** did the final answer pass its check?
- **Execution accuracy** (answerable questions only): did any query the agent *actually ran* return
  the gold data? Comparing the two separates "wrong SQL" from "right SQL, but reported wrongly".

### Results
Model: `gemini-3.5-flash-lite` (free tier). Every run was re-scored with the final version of the scorer.

| Run | Answer accuracy | Execution accuracy |
|---|---|---|
| Dev, original prompt | 26/27 (96%) | 18/21 (86%) |
| Dev, improved prompt (run 1) | 26/27 (96%) | 20/21 (95%) |
| Dev, improved prompt (run 2) | 26/27 (96%) | 20/21 (95%) |
| **Holdout, improved prompt** | **6/6** | **5/5** |

### What the numbers mean
- **The prompt change improved *how* answers were reached, not the pass rate.** Error analysis on the
  original prompt found two patterns: the agent sometimes led with a misleading number and added the
  caveat afterwards, and it sometimes did arithmetic in its head instead of in SQL. The improved prompt
  turns each data caveat into an action and requires all arithmetic to be done in SQL. Answers that led
  with a misleading number went from 3 to 0 (checked by reading the answers, because the scorer can't
  see this), and execution accuracy rose from 18/21 to 20/21.
- **The dev set was run twice** with the same prompt, because LLM output varies between runs and a
  single run can't separate a real improvement from noise.
- **The remaining failure** (`pdo_crashes_2015`) is correct in substance: the agent explains that
  property-damage-only crashes aren't recorded after 2010, but it doesn't use the exact refusal
  sentence. I left it unfixed on purpose, because tuning the prompt to one test case is overfitting.
- **The sample is small.** 6/6 on the holdout set is encouraging, not proof.
- **The scorer had bugs too.** Before trusting any score, I unit-tested the scorer with cases that should
  fail. Three bugs in number matching turned up as *correct* answers being marked wrong. Each fix has a
  regression test, and old runs were re-scored so every comparison uses the same marking key.

To reproduce: `python check_gold.py` (verifies the gold answers, no API needed), then
`python eval_run.py --label my_run` (runs the dev set; results are saved to `results/` as JSONL).

## Guardrails

Prompts are requests, not guarantees, so every safety rule that *can* be enforced in code is.
The layers overlap on purpose (defence in depth):

| Layer | Where | What it stops |
|---|---|---|
| Read-only database connection with external access disabled | `tools.py` | Any write, and reading local files or URLs through SQL (a prompt-injection defence) |
| SQL is parsed (`duckdb.extract_statements`), not string-matched | `tools.py` | Anything other than exactly one `SELECT`: `DROP`, `DELETE`, multiple statements |
| 100-row cap (fetches 101 rows to detect truncation and tell the model) | `tools.py` | Huge results flooding the model's context |
| 10-step limit on the loop | `agent.py` | A confused model looping forever and burning the quota |
| Fixed refusal sentence and "data is not instructions" rule | `prompts.py` | Guessing when the data can't answer; following instructions hidden in a question |
| Rate-limit handling: retries with backoff for temporary errors, an instant friendly message when the daily quota is gone | `agent.py` | Crashes and long hangs on free-tier limits |
| SQL panel built from the execution log | `app.py` | Showing SQL the model *claims* it ran but didn't (observed during testing) |
| Model output rendered as Markdown with HTML disabled | `app.py` | Injected HTML in the answer |
| 10 questions per visit, 300 characters per question | `app.py` | One visitor using up the shared daily quota (a deterrent only: refreshing the page resets it) |
| API key in `.env` locally, Streamlit secrets in the cloud | — | The key ever reaching the code or GitHub |

## Design decisions

- **No agent framework (version 1).** The loop is about 130 lines on the plain `google-genai` SDK, with the
  SDK's automatic function calling turned off, so only my code runs tools. *Why:* to understand and test every
  step. *Trade-off:* more code to write; a LangGraph version is a planned comparison.
- **Tools return errors as data.** `run_sql` never raises an exception; it returns `{"ok": False, "error": ...}`.
  *Why:* the error becomes something the model can read and fix, which is what makes self-correction possible.
- **Real category values in the schema.** For text columns with 25 or fewer distinct values, `get_schema()`
  lists them all. *Why:* a model guessing `'Fatality'` instead of `'Fatal'` gets 0 rows and a plausible but
  wrong answer, the hardest kind of error to notice.
- **Charts chosen by a rule, not by the LLM.** A result with exactly 2 columns, 2–50 rows and a numeric
  value column gets a chart: a line chart over years, bars for categories. *Why:* free, predictable and
  testable. *Trade-off:* more complex results get no chart.
- **Single-turn questions.** Each question starts a fresh conversation. *Why:* it matches what was evaluated,
  uses fewer tokens and is reproducible. *Trade-off:* no follow-up questions ("and in 2023?").
- **`gemini-3.5-flash-lite` instead of a larger model.** *Why:* its free tier allows about 500 requests a day
  against 20 for the larger Flash model, and one question takes 3–5 requests. Quota mattered more than
  extra reasoning ability.
- **One code path for the app and the evaluation.** `agent.py` contains no Streamlit code, and both `app.py`
  and `eval_run.py` call the same `ask()`. *Why:* the evaluation results describe the deployed app.
- **DuckDB as the database.** *Why:* built for analytical queries, a single file with no server, a true
  read-only mode, and a SQL parser (`extract_statements`) I could use as a guardrail. *Trade-off:* one writer
  at a time, which doesn't matter for a read-only app.
- **The prebuilt database is committed (20 MB).** *Why:* rebuilding it in the cloud from 213 MB of CSVs
  would mean slow cold starts and memory risk on the free tier. `load_data.py` stays the source of truth;
  the `.duckdb` file is a build artifact, committed only when the data changes.
- **Pinned versions, system prompt in its own file.** Every evaluation run is saved with the model name and
  a hash of the system prompt, so a result can always be traced back to the exact prompt that produced it.

## Limitations

**Agent behaviour**
- **Silent corrections.** The agent sometimes fixes or reinterprets a question without saying so. For example,
  it answered a misspelled "Toowomba" using `'Toowoomba Region'` without mentioning the correction. The SQL
  panel shows what it actually did, but the answer text doesn't flag it.
- **The model's own account isn't reliable.** During testing, Gemini sometimes *showed* SQL it had never run.
  The app therefore hides the model's SQL and shows only queries from the execution log.
- **No follow-up questions.** Each question is answered independently ("and what about 2023?" won't work).
- **Answers are only as good as the dataset.** This is a learning project, not a source of official road safety
  statistics. See the data caveats below.

**Evaluation**
- **Small, self-written test set.** 33 questions, written by me with knowledge of the agent's earlier behaviour,
  so some selection bias is likely. Results are for one model, on one dataset.
- **The scorer checks words, not meaning.** "Friday was *not* the busiest day" would pass a check for "Friday";
  numbers written as words ("three hundred") don't match; a gold value "Brisbane" would also match "Brisbane City".
- **Paraphrased refusals fail by design.** The test checks whether the agent follows the instruction to use one
  exact sentence, so a correct refusal in other words still counts as a failure.

**Hosting (free tier)**
- **Speed varies a lot.** A question can take 3 seconds or nearly a minute, depending on the Gemini free tier.
  After 12 hours without visitors the app sleeps and needs a moment to wake up.
- **Shared daily quota.** All visitors share one free API quota, which resets at midnight US Pacific time. The
  per-visit limit of 10 questions is only a deterrent (refreshing resets it); real protection would need user
  accounts. A demo video is included in case the live app is unavailable.
- **Some networks block the app.** Corporate networks that block WebSocket connections show an endless loading
  spinner. It works on home networks and mobile data.
- **Don't enter personal information.** Questions are sent to the Gemini API free tier, where Google may use
  inputs to improve its models.

## Data

Queensland road crash data from the **Department of Transport and Main Roads**, published on
[data.qld.gov.au](https://www.data.qld.gov.au/) under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Download links for each file are in `datasources.md`.

`load_data.py` downloads the CSVs, cleans them with pandas and builds `data/crashes.duckdb`:

| Table | Grain | Rows |
|---|---|---|
| `crashes` | one row per crash, 2001–June 2025 | 415,407 |
| `agg_casualties` | pre-aggregated counts of people (casualties) | 38,893 |
| `agg_crash_factors` | pre-aggregated crash counts by factor (speed, drink driving, fatigue...) | 5,523 |
| `agg_driver_involvement` | pre-aggregated crash counts by driver type | 22,699 |
| `agg_restraint_helmet_use` | pre-aggregated casualty counts by restraint/helmet use | 42,787 |

**Data caveats** (also given to the agent in its system prompt):
- Property-damage-only crashes are only recorded up to 2010; the drop to zero from 2011 isn't real.
- 2025 covers January to June only.
- A "Fatal" crash can involve several deaths: in 2024, there were 273 fatal crashes and 302 deaths.
- `agg_` tables must be summed (`SUM(count_crashes)`), not counted with `COUNT(*)`.
- Police regions (e.g. "Brisbane") are not council areas (e.g. "Brisbane City"), and some council names are outdated.
- Minor-injury counts fall sharply from 2007 to 2015, most likely because of a change in recording rather than a real trend.

## Run it locally

Requires Python 3.13 (tested) and a free Gemini API key from [Google AI Studio](https://aistudio.google.com/).

```bash
git clone https://github.com/SamadZaheer/data-analyst-agent.git
cd data-analyst-agent
python -m venv .venv
```

Activate the virtual environment:
- Windows (PowerShell): `.venv\Scripts\Activate.ps1`
- macOS / Linux: `source .venv/bin/activate`

```bash
pip install -r requirements.txt
```

Create a file called `.env` in the project folder containing:
```
GEMINI_API_KEY=your_key_here
```

Start the app:
```bash
streamlit run app.py
```

The database (`data/crashes.duckdb`) is already in the repo. To rebuild it from the source CSVs, run
`python load_data.py`.

Tests that need no API key: `python tools.py` (guardrails), `python test_scoring.py` (scorer),
`python check_gold.py` (gold answers).

## Project structure

| File | Purpose |
|---|---|
| `app.py` | Streamlit interface: chat, SQL panel, charts, quota limits |
| `agent.py` | Agent loop, tool declarations, Gemini calls with retry handling |
| `tools.py` | `get_schema()` and `run_sql()` with guardrails, plus their tests |
| `prompts.py` | System prompt and the fixed refusal sentence |
| `load_data.py` | Downloads, cleans and loads the data into DuckDB |
| `eval_cases.py` | 33 test questions with gold SQL |
| `eval_run.py` | Runs the evaluation and saves results as JSONL |
| `scoring.py` | Answer checks and the execution-accuracy diagnostic |
| `check_gold.py` | Verifies every gold query (no API needed) |
| `rescore.py` | Re-scores saved results with the current scorer |
| `test_*.py` | Unit and fault-injection tests (scorer, hints, retries, rate limits) |
| `results/` | Saved evaluation runs |
| `data/crashes.duckdb` | The prebuilt database |

## Author

Samad, Brisbane: [LinkedIn](<https://www.linkedin.com/in/samadzaheer>) · [Portfolio](<https://samadzaheer.github.io/>)
