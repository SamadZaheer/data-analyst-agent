# Progress Log — Data Analyst Agent

Paste a new entry at the bottom at the end of each chat. Newest entry = where I am now.

---

## Entry 0 — Planning (28 Sep 2026)
**Done:**
- Learned what an AI agent is (LLM + tools + loop + goal).
- Chose project #1: Data Analyst Agent (ask questions in plain English → agent writes/runs SQL → answers with SQL shown + chart).

**Decisions:**
- Completely free stack: Gemini API free tier, Python, DuckDB, Streamlit, Streamlit Community Cloud, GitHub.
- Version 1 uses the plain Gemini SDK (`google-genai`), no frameworks. LangGraph is an optional Version 2.
- Public Australian/Queensland dataset (to be chosen in Step 3).
- Must include: evaluation, self-correction, guardrails, transparency.
- Work step by step in a Claude Project, one chat per step, with this log for continuity.

**Files created:** none yet.

**Next step:** Step 1 — Set up the computer.

## Entry 1 — Step 1: Computer setup (28 Sep 2026)
**Done:**
- Installed Python 3.13.15, VS Code (+ Microsoft Python extension), Git 2.55.
- Created project folder at `~\Projects\data-analyst-agent` (not in OneDrive).
- Created and activated a virtual environment (`.venv`); installed google-genai, streamlit, pandas, duckdb, python-dotenv. Import test passed.
- Selected the `.venv` interpreter in VS Code, so the VS Code terminal auto-activates the venv.
- Initialised Git, made first commit, created public repo `data-analyst-agent` on personal GitHub, pushed successfully.

**Decisions:**
- Use plain "Windows PowerShell" or (preferably) the VS Code terminal (Ctrl+`); not admin, not x86/ISE.
- Execution policy set to RemoteSigned for CurrentUser (permanent).
- Git identity (name/email) set **per repo only** (no `--global`) to keep global Git settings untouched.
- `requirements.txt` hand-written with top-level libraries only (no `pip freeze`: avoids Windows-specific deps and PowerShell UTF-16 encoding bug). Pin versions before deploying.
- Skipped GitHub Copilot sign-in in VS Code (learning by writing code myself).
- Repo is public (portfolio); created without README/.gitignore on GitHub to avoid history conflicts.

**Files created:**
- `requirements.txt`: the 5 libraries.
- `.gitignore`: .venv/, .env, .streamlit/secrets.toml, data/, *.duckdb, *.duckdb.wal, __pycache__/, *.pyc, .vscode/, .DS_Store, Thumbs.db.

**Problems solved:**
- "Running scripts is disabled": fixed with `Set-ExecutionPolicy RemoteSigned -Scope CurrentUser`.
- "No matching commands" for Python in VS Code: the Python extension wasn't installed.
- `git status` said "nothing to commit": files were already committed (checked with `git log --oneline` and `git ls-files`).

**Concepts learned:**
- venv = private library folder per project; activation is per terminal session, the execution policy is permanent.
- Git: init → add (stage) → commit (save point) → remote (origin) → push (-u sets tracking).
- `.gitignore` must come before the first commit: a committed secret stays in history.

**Session habit:** open the project with `code .` or from VS Code, use the VS Code terminal, and finish each session with `git add .` → `git commit -m "..."` → `git push`.

**Next step:** Step 2: Get a Gemini API key from Google AI Studio (personal Google account), store it in `.env`, and write a hello-world script.

## Entry 2 — Step 2: Gemini API key + hello world (29 Sep 2026)
**Done:**
- Created a free Gemini API key in Google AI Studio (personal Google account).
- Stored it in `.env` as `GEMINI_API_KEY`; confirmed Git ignores it (`git check-ignore -v .env` → line 5 of .gitignore).
- Wrote `hello_gemini.py`: loads `.env` with python-dotenv (pathlib path), creates `genai.Client()`, calls `generate_content`, prints the reply. Works.

**Decisions:**
- Development model: `gemini-3.5-flash-lite` (free tier: 15 RPM, 250k TPM, 500 RPD). `gemini-3.8-flash` is smarter but only 20 RPD, which is too few for an agent (~4–6 requests per question). Keep 3.8 Flash for a model comparison in Step 7.
- Model name kept in one constant (`MODEL`) because Google renames models often.
- Did NOT enable VS Code's "python.terminal.useEnvFile": the code loads `.env` itself so it behaves the same everywhere (Mac, plain terminal, Streamlit Cloud).

**Files created:**
- `.env` (not in Git): the API key.
- `hello_gemini.py`: connection test script.

**Problems solved / notes:**
- AFC warning ("Direct use of automatic function calling... not recommended"): harmless. AFC = the SDK's built-in agent loop; we'll disable it in Step 5 because we write our own loop.
- Rate limits: RPM = requests/minute, TPM = tokens/minute, RPD = requests/day (resets at midnight US Pacific). Check live numbers at aistudio.google.com/rate-limit. A public app will share this quota: add a "daily limit reached" message at deploy time.

**Concepts learned:**
- API key = identifies who's calling; keep it in env variables, never in code.
- LLM APIs are stateless: each call is independent, so the agent's "memory" (conversation history) must be kept and resent by my code. This is why the agent needs a loop.

**Next step:** Step 3: Choose a public Queensland/Australian dataset, write a data-loading script (pandas → DuckDB), and write 5 questions with answers I've checked myself.

## Entry 3 — Step 3: Data chosen and loaded (30 Sep – 2 Oct 2026)
**Done:**
- Chose Queensland road crash data (TMR, data.qld.gov.au, CC BY 4.0).
- Downloaded 6 CSVs into `data/raw/`; links saved in `datasources.md`.
- Explored each file with pandas and identified each table's grain.
- Wrote `load_data.py`: downloads missing files, cleans, builds `data/crashes.duckdb` from scratch (idempotent).
- Ran consistency checks and reconciliations; wrote 5 hand-checked test questions.

**Decisions:**
- 5 tables: `crashes` (row-level, 1 row = 1 crash, 415,407 rows, 42 cols) + 4 aggregated tables with `agg_` prefix (casualties, driver_involvement, restraint_helmet_use, crash_factors).
- Dropped `_d_vehicle_involvement` (duplicates the crash table's vehicle counts; one source of truth per question).
- Dropped 11 crash columns (extra geography levels, detailed DCA codes) to keep the schema simple for the agent.
- Standardised names: all lowercase snake_case; one `police_region` column everywhere; consistent `count_casualty_*` names; casualty severity values mapped to crash wording (Fatality → Fatal, etc.).
- Added `crash_month_num` (month names sort alphabetically).
- `exploration.txt` added to `.gitignore` (regenerable output).
- Deployment data size (213 MB raw CSV) to be decided in Step 9.

**Files created:**
- `explore_data.py` (shape/types/sample of each CSV), `explore_checks.py` (year × severity crosstab)
- `load_data.py` (pipeline), `sql.py` (run a SQL query from the terminal, read-only)
- `datasources.md` (download links), `test_questions.md` (5 questions + data caveats)

**Data findings (caveats for the system prompt):**
- Property-damage-only crashes only included up to 2010 (drop to 0 from 2011 is not real).
- 2025 covers Jan–Jun only.
- 'Fatal' severity counts crashes; `count_casualty_fatality` counts people (2024: 273 fatal crashes, 302 deaths).
- `agg_` tables need `SUM(count_crashes)` / `SUM(casualty_count)`, not `COUNT(*)`.
- `police_region` has an "Unknown" value; police regions ≠ LGAs ("Brisbane"); some LGA names are outdated ("Moreton Bay Region").
- Minor-injury counts drop sharply 2007–2015 (likely a recording change, not a real trend).

**Checks passed:**
- All 8 police regions spelled identically in all 5 tables.
- `agg_crash_factors` totals for 2024 match `crashes` exactly (273 / 7051 / 4409 / 2625).
- Deaths in 2024 match across `crashes` and `agg_casualties` (302).

**Concepts learned:**
- Grain: what one row represents; row-level vs pre-aggregated tables; look for ID columns and count columns.
- Idempotent pipelines; raw data never edited; fail loudly on unexpected values.
- Reconciliation as a data-quality check; SQL row order isn't guaranteed without ORDER BY.

**Next step:** Step 4 — Write the tools: `get_schema()` and `run_sql(query)` (SELECT-only, read-only, row limit).

## Entry 4 — Step 4: Tools written (5–7 Oct 2026)
**Done:**
- Wrote `tools.py` with two agent tools: `get_schema()` and `run_sql(query)`.
- `get_schema()`: lists every table (with row count), column and type; for VARCHAR columns, lists all values if ≤ 25 distinct, otherwise the distinct count + 3 most common values. Output ~2,050 tokens. Cached with `@lru_cache`.
- `run_sql()`: three guardrail layers, all tested: (1) read-only connection with `enable_external_access: False`, (2) `duckdb.extract_statements()` check for exactly one SELECT, (3) 100-row cap (fetch 101 to detect truncation).
- Test suite in `tools.py` (`python tools.py`): normal query, silent wrong value, truncation, column typo, DROP, multi-statement, local file read, read-only bypass test. All passed.

**Decisions:**
- Tools return plain text (schema) / a dict (`{"ok", "data", "truncated"}` or `{"ok": False, "error"}`), never raise on SQL errors, so errors can go back to the LLM for self-correction (Step 6).
- `run_sql` keeps a DataFrame (not text) so Streamlit can chart it later; converting to text for the LLM happens in Step 5.
- Schema = facts the database can report automatically; human knowledge (caveats) goes in the system prompt.
- Fresh connection per call (cheap in DuckDB, avoids file locks with Streamlit).

**Files created/changed:**
- `tools.py` (new).
- `test_questions.md`: added "Schema findings (Step 4)" caveats.

**Problems solved:**
- Top-3 values showed `None`: the query was missing `WHERE ... IS NOT NULL` (Python `None` = SQL NULL; a string would print as `'None'`).

**Data findings (for the system prompt):**
- Speed limits are buckets ('100 - 110 km/h'); road user categories differ between `agg_casualties` and `agg_restraint_helmet_use` (no pedestrians in the latter); 'Hit pedestrian' in both `crash_type` and `crash_nature`; sort months by `crash_month_num`; `involving_*` flags are 'Yes'/'No' text; NULL is the most common value in `crash_street_intersecting` and `state_road_name`.
- Always alias aggregates (unnamed `COUNT(*)` comes back as `count_star()`).

**Concepts learned:**
- A tool is a plain function; the LLM only *requests* calls, and my code decides whether to run them.
- Silent wrong answers (guessed categorical values) are a key text-to-SQL failure; real values in the schema are the fix.
- Defence in depth; read-only ≠ safe (file access must be blocked too, as a prompt-injection defence); parse SQL rather than string-match it.
- Token budgeting: measure the size of anything sent on every request.
- Handy command: `python -c "from tools import get_schema; print(get_schema())"`.

**Next step:** Step 5: Build the agent loop (describe tools to Gemini, disable AFC, run requested tools, send results back, cap at ~10 steps, print each step in the terminal).

## Entry 5 — Step 5: Agent loop built (8–9 Oct 2026)
**Done:**
- Wrote `agent.py`: tool declarations, dispatcher, and the agent loop. Runs in the terminal with an interactive question prompt.
- Tool declarations (`FunctionDeclaration` + JSON Schema params) for `get_schema` (no params, "call this FIRST") and `run_sql(query)` (mentions 100-row cap and that errors come back).
- `execute_tool(name, args)`: maps Gemini's request to the real function, converts the DataFrame to text (`to_string(index=False)`), adds a truncation note, never raises; handles unknown tool names and `None` args.
- `ask(question)`: loop with `MAX_STEPS = 10`; appends Gemini's reply unchanged, runs every requested tool, returns results as `FunctionResponse` parts (matched by call `id`) in one turn; stops on a reply with no function calls; handles empty responses.
- Prints each step (tool name, SQL, result preview) for transparency.

**Test results:**
- "How many fatal crashes were there in 2024?" → 273 ✅ (3 requests: schema → SQL → answer).
- "How many people died in road crashes in 2024?" → 302 ✅ (4 requests); Gemini cross-checked `crashes` vs `agg_casualties` on its own.
- Dispatcher tests: DROP blocked, unknown tool handled.

**Decisions:**
- AFC explicitly disabled; we pass declarations, not Python functions, so only my code runs tools.
- Gemini's reply content is appended as-is (never rebuilt) so thought signatures and call IDs survive.
- Each question starts a fresh conversation (no memory between questions); multi-turn to be decided in Step 8.
- Clicked "Don't Show Again" on VS Code's `python.terminal.useEnvFile` pop-up (code loads `.env` itself, per Step 2 decision).

**Files created:**
- `agent.py` (new).

**Observations for Step 6 / later:**
- Gemini didn't alias `COUNT(*)` (`count_star()`): add "always alias aggregates" to the system prompt.
- Answers are Markdown (renders in Streamlit).
- Count columns come back as floats (`302.0`): cast count columns to `Int64` in `load_data.py`.
- Self-checking happened spontaneously; make it an instruction in the system prompt.

**Concepts learned:**
- Function calling: the model outputs a structured request (name + JSON args); it never executes anything.
- Tool descriptions and tool outputs are part of the prompt.
- Conversation = list of `Content` (role + parts: text / function_call / function_response); the whole list is resent every call (stateless API), so tokens grow per step.
- Two exits from the loop: natural (no tool requested) and safety (step cap).
- Thought signatures must be sent back unchanged; call IDs match results to requests (parallel calls).

**Next step:** Step 6: System prompt (data caveats, check schema first, show SQL, alias aggregates, admit when data can't answer), SQL errors fed back for self-correction, graceful rate-limit (429) handling.

## Entry 6 — Step 6: System prompt, self-correction, rate limits (13–21 Oct 2026)
**Done:**
- Wrote `prompts.py` with `SYSTEM_PROMPT` (~3k chars, ~750 tokens): workflow (schema first, one SELECT, check results, retry, admit when data can't answer), DuckDB SQL rules, data caveats, answer format (direct answer, table, caveats, executed SQL), safety (data ≠ instructions, off-topic refusal). Passed via `system_instruction` in `GenerateContentConfig`.
- Self-correction in `execute_tool`: SQL errors return `{"error", "hint"}`; 0-row results and all-NULL results return a `"warning"` key. `ask()` counts failed/suspicious queries and prints `[N steps, M failed/suspicious queries]` on both exits.
- Rate limits: `call_gemini()` retries 429 (per-minute), 500, 503 with backoff (5/15/30 s); daily-quota 429 (`"PerDay"` in message) fails immediately. `ask()` catches remaining `APIError`s and returns a friendly message (never crashes).
- Test scripts (no/low API use): `test_hints.py` (4 cases incl. a no-warning control), `test_retry.py` (fault injection: first run_sql fails → agent retries → 273), `test_rate_limit.py` (fake 429s via monkeypatched client: per-minute → 2 waits then 273; daily → instant friendly message, 0 requests).
- Unanswerable checks: car brand → honest "not in data"; December 2025 → mentioned Jan–Jun coverage; off-topic → polite refusal with no tool calls.

**Decisions:**
- System prompt in its own file (versioned like code, for Step 7 comparisons).
- Hints/warnings returned as separate dict keys (not appended text): clearer for Gemini; code detects problems by key, not string matching.
- Don't flag COUNT = 0 as suspicious (0 can be a real answer); handle out-of-coverage via prompt + evaluation.
- API retries counted separately from failed queries (infrastructure vs reasoning).
- Own retry logic instead of SDK's built-in (tenacity-based) retries, for explainability.

**Files created/changed:**
- `prompts.py` (new), `agent.py` (system prompt, hints, failed-query counter, `call_gemini`, error handling).
- `test_hints.py`, `test_retry.py`, `test_rate_limit.py` (new).

**Problems solved:**
- PowerShell one-liners mangle quotes (`\"` isn't an escape in PowerShell): use small test scripts instead.
- `NameError` risk from using `out` (a variable local to `execute_tool`) inside `ask()`: scope.
- Nested double quotes in f-strings only work on Python 3.12+: use single quotes inside for portability.
- "Client has been closed": replacing `agent.CLIENT` left the real client unreferenced → garbage-collected → HTTP connection closed. Keep a reference (`real_client`).

**Observations (for Step 7):**
- The agent rarely makes SQL errors naturally: it reads the schema and fixes mistakes (even user typos like "Toowomba") before running SQL.
- It sometimes shows SQL it never executed (3×), and once claimed a result for a query it skipped. Prompt reduces this; Step 8 must show SQL from my own execution log, not the model's answer.
- It sometimes silently substitutes or reinterprets (typo fix, "severity" column, "Toowoomba" = region) without saying so.
- Cautious behaviour costs steps (Toowoomba typo: 8 of 10 steps, incl. a repeated query).
- `MAX(year), MAX(month_num)` misuse; aggregates not always aliased.
- Motorcycle question: no `involving_motorcycle` flag exists; `count_unit_motorcycle_moped > 0` is the only method (897 in 2024 on 60 km/h roads).
- Candidate eval questions: car brand, December 2025, speeding fine (unanswerable/off-topic); Toowoomba / Toowomba (place names).

**Carried over:**
- Cast count columns to `Int64` in `load_data.py` (from Entry 5).

**Concepts learned:**
- System prompt vs schema vs tool descriptions; prompt resent every request (token cost); prompts are requests, not guarantees: enforce what you can in code.
- Failure types: loud (error), quiet (empty/NULL), silent (plausible but wrong).
- Just-in-time hints in tool output beat distant prompt rules.
- Fault injection and monkeypatching; deterministic tests for tools, end-to-end tests for the LLM.
- Exponential backoff; only retry idempotent operations; temporary vs permanent errors.
- Reading tracebacks: last line first, then find your own files in the stack.

**Next step:** Step 7: Evaluation (20–30 questions with known answers, easy/medium/hard + unanswerable; scoring script; record accuracy, failures, before/after).

## Entry 7a — Step 7 (part 1): Test set and gold answers (23–26 Oct 2026)
**Done:**
- Designed the evaluation approach (see Decisions).
- Wrote `eval_cases.py`: 26 cases (dev: 6 easy, 6 medium, 4 hard, 4 unanswerable; holdout: 1 easy, 2 medium, 2 hard, 1 unanswerable), each with question, gold SQL, check type, optional `must_include`, and a `tests` note.
- Wrote `check_gold.py`: validates every case's fields, runs all gold SQL through `run_sql` (no API quota), prints results for hand-checking, flags oversized `numbers` results. All 26 pass.
- Hand-verified gold answers; all earlier known answers match (273, 302, 176, 897, 13,350/12,689, Brisbane City).
- Fixed float counts (302.0) in `run_sql()`.

**Decisions:**
- Scoring = deterministic rule-based checks on the agent's final answer: `numbers` (all gold numbers appear), `top` (first value of gold result appears), `refuse` (agent says data can't answer), plus optional `must_include` words.
- Execution accuracy (did any executed query return the gold numbers?) used only as a diagnostic: "wrong SQL" vs "right SQL, wrong report".
- No LLM-as-judge (costs quota, non-deterministic, a second model to trust).
- Dev/holdout split (20/6) to detect overfitting; holdout run only once, at the end.
- Expected answers come from running the gold SQL at eval time (not hard-coded), so they stay in sync with the database.
- Test cases drafted with Claude's help from the real schema; every gold answer verified by hand.

**Files created/changed:**
- `eval_cases.py`, `check_gold.py` (new).
- `tools.py`: `run_sql()` reads column types from the DuckDB relation and converts HUGEINT columns to pandas `Int64`.
- `schema.txt` (output of `get_schema()`, gitignored, added to Project files).

**Problems solved:**
- 302.0 floats: NOT a loading problem (counts are already BIGINT). Cause: DuckDB `SUM(BIGINT)` returns HUGEINT (128-bit), which pandas converts to float. Fixed once in `run_sql()`, so every caller (agent, gold check) benefits. Carried-over Int64 task from Entry 5 closed.
- `KeyError: 'error'` in `tools.py` tests: success dict returned `"ok": False` (typo). The existing test suite caught it immediately.
- Replaced `top_month_2024` (August led July by only 5 crashes, too fragile) with `top_day_2024` (Friday leads by 91); Toowoomba gold SQL now uses the exact LGA name 'Toowoomba Region'.

**Concepts learned:**
- Gold SQL / gold standard / ground truth; an accuracy number is only as good as the answer key.
- Verifying gold answers: second method, parts sum to whole, published figures, sanity of size, read question and SQL side by side.
- Evaluation failures may be bad labels, not just a bad agent (Spider/BIRD have label errors too).
- Execution accuracy vs answer-level checks vs LLM-as-judge.
- Overfitting a prompt to a test set; holdout sets.
- Regression tests; test a hypothesis before applying a fix.

**Notes for later:**
- A full run is about 120 requests (~3–4 runs/day on flash-lite). `gemini-3.8-flash` (20 RPD) can only do a small subset.
- Plan to add a fixed refusal phrase to the system prompt so `refuse` cases can be scored reliably.

**Next step:** Step 7 (part 2): make `ask()` return a structured result (final answer, executed SQL + results log, steps, failed queries). Then: scoring functions tested without the API → eval runner (pacing, subset runs, results saved with model + prompt version) → baseline run → fix → re-run → holdout once.

## Entry 7b — Step 7 (part 2): Structured results + number scorer (26 Oct – 9 Nov 2026)
**Done:**
- `ask()` now returns an `AgentResult` dataclass: question, answer, status (`answered` / `max_steps` / `api_error` / `empty_response`), steps, failed_queries, `queries` (list of `QueryRecord`: step, SQL, ok, DataFrame, error, warning), error_code, error_message, seconds. All exits go through one `finish()` helper.
- Split `execute_tool` into `_run_tool()` → `(response_for_gemini, DataFrame)`. Gemini gets text, the log keeps the real DataFrame. `execute_tool` is kept as a thin wrapper so `test_hints.py` still works.
- Added `verbose` flag to `ask()` (quiet mode for the eval runner).
- API errors: the raw message is kept in `error_message`. User messages now differ by error family: 429 = quota, 5xx = try again, other 4xx = bug in the app.
- Rewrote `test_retry.py` and `test_rate_limit.py` with assertions (fault actually injected, status, failed-query count, `queries[0].ok is False`, timing).
- Wrote `scoring.py` (numbers check) and `test_scoring.py` (11 cases + helper asserts, all passing).

**Decisions:**
- Execution log built by my code, not the model's account. Used for both the eval (execution accuracy) and Step 8's "show SQL" panel.
- `status` separates infrastructure failures from reasoning failures: an `api_error` is excluded or re-run, never scored as a wrong answer.
- `steps` counts only successful Gemini requests.
- Number scoring: extract numbers with a regex (commas removed) and compare as numbers, not substrings. Integers must match exactly; decimals may be rounded to 0–2 places. Code blocks are stripped first, so the echoed SQL can't satisfy a check.

**Files created/changed:**
- `agent.py` (dataclasses, `_run_tool`, new `ask()`, error handling, `RUN_SQL_DECL` fix).
- `inspect_result.py`, `scoring.py`, `test_scoring.py` (new). `test_retry.py`, `test_rate_limit.py` (rewritten).

**Problems solved:**
- `RUN_SQL_DECL` declared `query` as `"type": "object"` (should be `"string"`), plus a "DecukDB" typo. Fixed before the baseline.
- 400 "Requests ending with a model turn are not supported": the function-response append was mis-indented, so the conversation ended on the model's turn. Found by keeping and reading the raw API error; `steps=1` narrowed it to the first tool round.
- `test_retry.py` was silently a no-op: it patched `execute_tool`, but `ask()` now calls `_run_tool`. Fixed by patching the right name and asserting the fault actually fired.
- `failed_queries` didn't count SQL errors: the counting `if` was nested inside the warning `if`. Caught by an assertion, not by the (correct-looking) answer.

**Observations:**
- Same question → different SQL across runs (non-determinism): small before/after differences may be noise.
- Free-tier latency varies a lot (3–5 s vs 26–30 s for the same question). Eval runs need per-question progress output.
- Known scorer limitation (for the README): numbers written in words won't match.

**Concepts learned:**
- Dataclasses; mutable default arguments (`field(default_factory=list)`).
- HTTP 4xx (my request is wrong, don't retry) vs 5xx (their server, retry).
- Every request to the model must end with a user turn.
- Monkeypatching replaces a *name*: patch the one the code actually calls.
- Tests must check their own premise; assertions beat eyeballing output; test the scorer before trusting the score (include "should fail" cases).

**Next step:** Step 7 (part 3): remaining checks (`top`, `refuse`, `must_include`) + a fixed refusal phrase in the system prompt, and the execution-accuracy diagnostic using `r.queries`, all unit-tested without the API. Then the eval runner (pacing, subset runs, results saved with model + prompt version) → baseline run.

## Entry 7c — Step 7 (part 3): Scoring complete (11–23 Nov 2026)
**Done:**
- Added a fixed refusal phrase: `REFUSAL_PHRASE` constant in `prompts.py` ("This question cannot be answered with the available data"), required by Workflow step 4. Partial answers must answer what they can and must not use the phrase.
- `scoring.py` now has every check, each returning `(passed, reason)`:
  - `is_refusal()` / `check_refuse()`: phrase match after `strip_code` and `_normalise` (lowercase, Markdown marks removed, whitespace collapsed to one space).
  - `check_top()`: `gold_df.iloc[0, 0]` must appear in the **first paragraph** (`lead_paragraph()`), as a whole-word match for text or with `number_found` for numbers.
  - `check_must_include()`: every item must appear in the prose; a tuple item means alternatives (OR); a single string is turned into a list.
  - Shared helper `_contains()` (whole-word, normalised) used by `top` and `must_include`.
  - `score_case(case, answer, gold_df)`: picks the main check through a `GOLD_CHECKS` dict, fails **false refusals** on answerable cases, ANDs in `must_include`, and raises `ValueError` for broken cases (unknown check, missing gold).
  - `query_has_gold()`, `execution_match()`, `diagnose()`: execution-accuracy diagnostic using `r.queries` (`QueryRecord.data`). Labels: `correct`, `pass_unverified`, `reporting_error`, `sql_error`, `missed_refusal`.
- `test_scoring.py`: 66 checks (14 numbers, 7 refusal + prompt guard, 9 top, 10 must_include, 11 score_case, 15 execution/diagnose), including "should fail" cases. All pass. No API or database needed.

**Decisions:**
- One source of truth for the refusal phrase (a constant plus a guard test asserting it's in `SYSTEM_PROMPT`). It's written out literally in the prompt, not inserted with an f-string, because braces in the prompt would break an f-string.
- Strict contract: paraphrased refusals fail. This measures whether the agent follows the instruction.
- `top` only checks the first paragraph (the "table trap": the gold value appearing in a supporting table must not count).
- Gold SQL stores **unrounded** decimals; the scorer decides acceptable rounding.
- `score_case` is pure (no DB/API): the runner passes `gold_df` in, and scoring can be re-applied to saved answers without re-running the agent.
- `execution_match` uses `any()`: credit if any successful query got the gold data.

**Problems found and fixed (all before any API run):**
- **Prompt conflict:** the Safety rule told the agent to answer off-topic questions with a different reply, so `speeding_fine` and `prompt_injection` would have failed even when the agent behaved correctly. The Safety bullet now uses the same refusal sentence.
- **Rounding loophole:** `round(1.11, 0) = 1`, so any "1" passed `deaths_per_fatal_crash_2024`; extra precision (1.106) failed. Fix: unrounded gold, and 1–3 decimal places allowed, with whole-number rounding only if |value| ≥ 10.
- `_normalise` replaced whitespace with `""` instead of `" "` (made "can not" match). The tests passed anyway, so a case that catches it was added.
- `check_top` read the wrong column (`iloc[0, 1]`). The ✅ rows were passing for the wrong reason; the reason text exposed it.
- `must_include` alternatives typed as `["June", "Jun"]` (AND) instead of `[("June", "Jun")]` (OR). Caught by score_case tests; fixed in all 3 cases, including the holdout.
- `QueryRecord` field is `data`, not `df`. Fakes in tests must match the real object.

**Files changed:** `prompts.py`, `scoring.py`, `test_scoring.py`, `eval_cases.py` (unrounded gold SQL, `must_include` alternatives). Added `.gitattributes` (`* text=auto`) for consistent line endings on Windows and Mac.

**Known scorer limitations (for the README):** matches words, not meaning ("Friday was not the busiest" passes); gold "Brisbane" would match "Brisbane City"; numbers written as words don't match; paraphrased refusals fail by design.

**Concepts learned:**
- Sentinel phrases as a contract between the LLM and code (vs structured JSON output).
- Contradictory prompt instructions: the model picks one, and you can't predict which.
- Read the reason, not just the tick; a test only proves something if a failing case exists.
- Refactors protected by regression tests.
- Lookup tables of functions; pure functions; failing loudly on bad test data.
- Execution accuracy vs answer accuracy (Spider/BIRD); empty `all([])` is True.

**Next step:** Step 7 (part 4): eval runner. Run the agent on the dev set (pacing for 15 RPM, subset runs, per-question progress), compute gold with `run_sql`, score with `score_case` and `diagnose`, exclude/re-run `api_error`s, and save results with model name + prompt version. Then the baseline run.

## Entry 7d — Step 7 (part 4): Eval runner + baseline (24 Nov – 3 Dec 2026)
**Done:**
- Wrote `eval_run.py`:
  - `get_gold(case)`: runs gold SQL via `run_sql` (None for refuse cases); raises if gold SQL fails.
  - `run_case(case)`: gold → `ask(verbose=False)` → `score_case` → `execution_match(case, r.queries, gold_df)` → `diagnose(passed, exec_match)`; returns one row dict (id, split, level, check, status, error, steps, failed_queries, seconds, answer, executed SQL list, model, prompt_hash, passed, reason, exec_match, diagnosis). `api_error` rows get `passed=None`, `diagnosis="excluded"`.
  - `select_cases(split, ids, limit)`: dev by default; raises on unknown ids.
  - `run_eval(cases, out_path)`: per-case progress line, request-budget pacing (sleep `4 s × steps − seconds`), stops on daily-quota 429 (`"PerDay"`), raises if no cases selected.
  - Results saved as JSONL, one line appended per case (checkpointing), `encoding="utf-8"`, `default=str`. File name: `results/<YYYYMMDD_HHMM>_<label>_<prompt_hash>.jsonl`.
  - `load_results(path)` + `summarise(rows)`: answer accuracy, execution accuracy (answerable only), excluded count, by level, diagnosis counts, failures list.
  - CLI with argparse: `--split`, `--ids`, `--limit`, `--label`; holdout requires typing "yes".
- Wrote `show_rows.py`: print chosen rows (diagnosis, executed SQL, answer) from a results file.

**Baseline (prompt 7af2154c, gemini-3.5-flash-lite, dev set):**
- Answer accuracy 20/20 = 100%; execution accuracy 14/16 = 88%; 0 excluded.
- 18 correct, 2 pass_unverified. Mostly 3 steps, ~3 s per question; prompt injection = 1 step, no tools.

**Findings:**
- 100% = ceiling effect: test set too easy, partly selection bias (several cases came from questions the agent already handled in Steps 5–6).
- `crashes_2010_vs_2011`: real pass_unverified. Agent grouped by year + severity and summed counts in its head to get 13,350; the answer showed a different query than the one the number came from.
- `deaths_per_fatal_crash_2024`: agent computed the ratio in SQL, yet exec_match = False → likely a false negative in `query_has_gold` (to debug).

**Decisions:**
- Prompt hash (sha256 of SYSTEM_PROMPT, 8 chars) + human label identify every run.
- Results are committed to GitHub (evidence for README before/after).
- Only `api_error` is excluded; `max_steps` / `empty_response` are scored as failures.
- Step 8 "show SQL" panel must list every executed query from the log.

**Problems solved:**
- Called `run_sql(case)` instead of `run_case(case)`: read traceback last line first ("incompatible function arguments", invoked with a dict).
- Case field is `level`, not `difficulty`; `.get()` silently returned None → use `case["level"]`.
- `select_cases` filtered `c["id"] == split` → 0 cases, "0/0 passed" printed silently → added empty-selection guard.
- Unknown-id check raised even with an empty set (`raise` not indented under `if missing:`); `args.label` passed as `limit` → keyword arguments in the call.
- Removed stray `print(PROMPT_HASH)` (would print on import).
- Paths in commands: relative + forward slashes (backslash escapes like `\2` break Python strings).

**Concepts learned:**
- Checkpointing; JSONL vs JSON/CSV; append mode.
- Request-budget pacing vs fixed sleeps; retries as safety net.
- Reproducible runs: model + prompt hash + saved answers that can be re-scored without the API.
- Windows default encoding (cp1252) vs UTF-8.
- argparse; keyword arguments; holdout guard enforced in code.
- Ceiling effect, selection bias; LLM mental arithmetic as a silent-error risk.
- Test both sides of every check (the id check had never seen a real typo).

**Next step:** Step 7 (part 5): debug the `deaths_per_fatal_crash_2024` exec_match false negative (`query_has_gold` vs gold SQL, free); add ~6–10 harder dev cases from the data caveats (agg_ tables + SUM, Brisbane region vs LGA, PDO after 2010, multi-year trends, maths that should be done in SQL), verify gold with `check_gold.py`; re-run dev → fix → re-run (before/after); run holdout once. Then Step 8.

## Entry 7e — Step 7 (part 5): Scorer fixes, harder cases, prompt fix, holdout (3–9 Dec 2026)
**Done:**
- Debugged the `deaths_per_fatal_crash_2024` exec_match false negative with a repro script (`debug_exec.py`, since deleted).
- Fixed 3 scorer bugs in `number_found`, each with a regression test in `test_scoring.py`:
  1. Full-precision SQL values were never compared, only rounded versions of gold → added an exact `math.isclose` match.
  2. DuckDB `FLOAT` is 32-bit (~7 digits) → `rel_tol` loosened from 1e-9 to 1e-6.
  3. Rounding to 4+ decimal places was rejected → now accepts 1–6 places (whole numbers only if |value| ≥ 10).
- Test set: removed 3 overlapping cases, added 7 harder ones built from data caveats (wet roads, Brisbane LGA vs region, fewest fatal year with partial 2025, fatal share by region, hospitalised people, PDO 2015, crash rate per capita). Now 33 cases (dev 27: 6 easy / 7 medium / 8 hard / 6 unanswerable; holdout 6).
- `verify_new_cases.py`: second-method checks and "the trap gives a different number" checks for every new case. All confirmed.
- Error analysis on the harder baseline → two patterns: (A) naive answer first, caveat second (3 cases); (B) arithmetic done in the model's head (2 cases).
- Prompt `f9f8f754`: caveats rewritten as actions that change the answer, "first sentence must reflect the caveat", conflicting "mention caveats" wording removed, "do all arithmetic in SQL" rule. No test questions used as examples (to avoid overfitting or leaking holdout answers).
- `rescore.py`: re-scores saved results with the current scorer (re-runs saved SQL; no API, never edits files).
- Ran the dev set twice with the new prompt (noise check), then the holdout once.

**Results (all re-scored with the final scorer):**

| Run | Answer acc. | Execution acc. |
|---|---|---|
| Dev, old prompt `7af2154c` | 26/27 (96%) | 18/21 (86%) |
| Dev, new prompt run 1 | 26/27 (96%) | 20/21 (95%) |
| Dev, new prompt run 2 | 26/27 (96%) | 20/21 (95%) |
| Holdout, new prompt | 6/6 | 5/5 |

- Headlines leading with a misleading number: 3 → 0 (checked by reading the answers; the scorer can't see this).
- Remaining failure: `pdo_crashes_2015`. Behaviour is correct (says PDO isn't recorded after 2010, no "0") but it doesn't use the exact refusal sentence. Deliberately not tuned further (overfitting risk).

**Decisions:**
- Re-score all old runs whenever the scorer changes, so comparisons use the same "marking key".
- Fix the scorer only when a human examiner would clearly mark the answer correct.
- Holdout run once; note about `fatal_2025_vs_2024` overlapping the partial-year rule committed before the run.
- Report the holdout modestly (small sample).

**Observations for Step 8:**
- The agent sometimes shows SQL it never ran (wet roads: showed `LIKE '%Wet'`, ran a GROUP BY). The "show SQL" panel must come from the execution log, never from the model's answer.
- Free-tier latency varies a lot (3 s to 57 s per question), so the app needs a visible "thinking" indicator.

**Known scorer limitations (for the README):** matches words, not meaning (e.g. the `fewest` baseline answer led with 2025 but passed); numbers written as words don't match; paraphrased refusals fail by design.

**Concepts learned:**
- Measurement bugs vs model bugs; reused helpers break when their hidden assumptions change (rounded prose vs full-precision SQL).
- Float precision: FLOAT (32-bit) vs DOUBLE (64-bit); compare floats with a tolerance.
- Ceiling effect; adversarial test design from known failure modes; a trap must change the answer.
- Conflicting prompt instructions; abstract rules vs concrete actions.
- Noise between identical runs; re-scoring for a fair before/after; holdout discipline; writing caveats down before seeing results.

**Next step:** Step 8: Streamlit interface (chat box, answer, "show SQL and steps" from the execution log, chart where it makes sense, example questions).

## Entry 8 — Step 8: Streamlit interface (11–14 Dec 2026)
**Done:**
- Wrote `app.py` (`streamlit run app.py`): chat interface over the existing `ask()`; `agent.py` has no Streamlit code, so the app and the eval runner share one code path.
- Chat history in `st.session_state` (stores the full `AgentResult` per answer); one `show_assistant(result)` draws both new and old answers.
- Answer prose shown with `strip_code()` (same function as the scorer), so the model's own SQL is hidden.
- "Show SQL and steps" expander built from the execution log (`result.queries`): summary line (model requests, failed/suspicious queries, seconds, status), then each query with ✅/⚠️/❌, SQL (`st.code`, wrapped), result table, or error/warning.
- Rule-based charts (`pick_chart_data` + `show_chart`, Altair): last successful query with rows; exactly 2 columns, 2–50 rows, numeric value column; numeric label → line chart (ordinal x), text label → horizontal bars; row order kept from the SQL (`sort=None`); readable axis titles via `nice()`; caption pointing to the answer's caveats.
- Sidebar: 5 example question buttons (simple, line chart, bar chart, day of week, unanswerable car brand), data notes incl. CC BY 4.0 attribution and caveats, "How it works" (single-turn, free-tier speed/limit), Clear chat.
- Status handling: `api_error` → red error box with the friendly message; `max_steps` / `empty_response` → warning note; SQL panel shown in every case.
- Added `altair` to `requirements.txt`. Final tidy: imports → constants → functions → page.

**Tests (all passed):**
- 273 / 302 answers; history persists across questions.
- "Toowomba" typo → 3 queries (suburbs → LGA → severity), 450 crashes in Toowoomba Region; correction not mentioned in the answer (silent substitution, for README limitations).
- Speeding fine → refusal sentence, "No SQL was run".
- Crashes per police region 2024 sum to 14,358 = Step 3 `agg_crash_factors` total (reconciles).
- Fatal crashes 2015–2024 → line chart; single-number answers and refusals → no chart.
- `api_error` tested without quota: temporary wrong model name → 404 → "problem in the app" error box; restored and verified with `git diff agent.py`.

**Decisions:**
- Single-turn: each question is independent (eval measured single questions; fewer tokens; reproducible). Follow-ups are a known limitation, stated in the sidebar.
- Hide the model's SQL in the UI instead of changing the prompt: prompt hash unchanged, so eval results still describe the app.
- Chart choice by deterministic rule, not by the LLM (free, predictable, testable). An agent-chosen chart tool stays a Version 2 option.
- Keep Altair's default label rotation (handles long year ranges).
- Every directly imported library goes in `requirements.txt`.

**Problems solved / notes:**
- No "Rerun" prompt after editing: it only appears if you save while the app is running; a restart loads new code anyway.
- Ctrl+C stops the Streamlit server; closing the tab doesn't. Reruns redraw from `session_state` and don't call the API.

**Concepts learned:**
- Streamlit's execution model: the whole script re-runs on every interaction; `st.session_state` survives reruns; `st.button` is True only on the run triggered by the click.
- Thin UI layer over a testable core; execution log as the audit trail (don't trust the model's account).
- Model output rendered as Markdown with HTML disabled (another guardrail layer).
- Hidden dependencies and "works on my machine"; `git diff` before committing.

**For Step 9:**
- The DuckDB file and `data/` are gitignored, so the cloud app has no database: decide how to build or ship it (raw CSVs are 213 MB).
- API key from Streamlit secrets instead of `.env`.
- Pin versions in `requirements.txt`.
- Shared free quota on a public app: check the daily-limit message.

**Next step:** Step 9: Deploy on Streamlit Community Cloud.

## Entry 9 — Step 9: Deployed on Streamlit Community Cloud (14–15 Dec 2026)
**Done:**
- App live at a public link on Streamlit Community Cloud (`qld-crash-agent`), deployed from the personal GitHub repo (`main`, `app.py`, Python 3.13). All four checks pass on mobile: 273 answer, line chart, refusal sentence, SQL panel.
- Database shipped by committing `data/crashes.duckdb` (20.2 MB, no .wal). `.gitignore`: `data/` → `data/raw/`, plus `!data/crashes.duckdb` exception after `*.duckdb`.
- `.gitattributes` (`* text=auto`, `*.duckdb binary`) committed for the first time: it had only ever existed locally.
- `requirements.txt` pinned to exact versions: altair 6.3.0, duckdb 1.5.5, google-genai 2.25.0, pandas 3.0.6, python-dotenv 1.2.3, streamlit 1.64.0. Verified with `pip install -r requirements.txt` (all "already satisfied").
- API key bridge in `app.py`: if `GEMINI_API_KEY` isn't in the environment, copy it from `st.secrets` before `from agent import ask`. `agent.py` stays Streamlit-free. Cloud secret set in Advanced settings (TOML, quoted).
- Cloud path tested locally before deploying: renamed `.env` → `.env.off`, temporary `.streamlit/secrets.toml`, app worked; then restored `.env` and deleted the test secrets file.
- Quota protection in `app.py`: `MAX_QUESTIONS_PER_SESSION = 10` (counter `questions_asked` in session_state, not reset by Clear chat), `MAX_QUESTION_CHARS = 300` (`chat_input(max_chars=...)`), input and example buttons disabled at the limit, enforcement also in `question = None if limit_reached else ...`, info note after the limit, sidebar caption. Tested with the limit set to 2.

**Decisions:**
- Database: commit the prebuilt file (option A) rather than rebuild in the cloud (slow cold starts, memory risk on ~1 GB RAM, depends on data.qld.gov.au), Parquet, or GitHub Releases (cleaner, but unnecessary at 20 MB). `load_data.py` stays the source of truth; the .duckdb is a build artifact. Commit it only when the data actually changes.
- Pin direct dependencies only (not `pip freeze`: Windows-only packages break on Linux).
- Explicit secrets bridge instead of relying on Streamlit copying root-level secrets to env vars (removes the import-timing doubt).
- Per-session cap accepted as a deterrent only (a refresh resets it); real protection would need auth + per-user limits.

**Problems solved:**
- App spun forever with empty logs on the work laptop: the work network blocks Streamlit's WebSocket connection. It works on the phone (mobile data). Test/demo from personal devices; keep a demo video as backup (Step 10).
- `git check-ignore -v` prints the matching rule even for `!` exceptions: a `!` rule match = NOT ignored.
- `disabled=limit_reached` landed on the Clear chat button with label `ex`: the loop variable still held the last example → duplicate button (DuplicateElementId) and Clear chat gone. Fixed.

**Concepts learned:**
- Deploy = the server clones the repo; anything gitignored doesn't arrive.
- Build artifacts vs source; file-format compatibility (DuckDB version ↔ database file); reproducibility through pinning.
- `.gitignore` (what Git ignores) vs `.gitattributes` (how Git handles tracked files); CRLF vs LF; can't un-ignore a file inside an ignored folder.
- Config from environment variables (12-factor): `.env` locally, platform secret store in production, adapter at the entry point. dotenv quotes optional; TOML quotes required.
- Free-tier limits: ~1 GB RAM, sleep after 12 h without traffic, shared daily API quota (~100–150 questions/day, shared with eval runs).
- Python loop variables survive the loop; defence in depth in the UI (disabled widgets + code check).

**Next step:** Step 10: README (what it does, architecture diagram, how the loop works, eval results, limitations), demo video/GIF, add to portfolio site.

## Entry 10a — Step 10 (parts 1–2): README + demo video (15–16 Dec 2026)
**Done:**
- Wrote `README.md` in layers (recruiter 30-second view first, technical detail below): title + one-liner + live link + demo video, Highlights (5 differentiators with evidence), Architecture (Mermaid diagram), How the agent loop works (worked example table: schema → SQL → answer), Evaluation (test-set table, scoring rules, results table, "what the numbers mean"), Guardrails table (layer / file / what it stops), Design decisions (choice / why / trade-off), Limitations (agent, evaluation, hosting), Data (tables, grain, caveats, CC BY 4.0 attribution), Run it locally (Windows + Mac), Project structure, Author.
- Demo video: 1 min 18 s, recorded with Windows Snipping Tool on the local app (Do not disturb on, browser content only). Script: simple question + SQL panel → trend chart → "Toowomba" self-correction → car-brand refusal.
- Compressed with ffmpeg (installed via winget): 80 MB raw → 4 MB at full 1920×1032, `-crf 20`, 30 fps, H.264, yuv420p, faststart, no audio.
- Video embedded via GitHub's web editor (drag-and-drop → user-attachments link on its own line), so the video is NOT in the repo. Pulled the web edit locally (`git pull`, fast-forward).
- Screenshot (day-of-week question: answer + table + bar chart + SQL panel, narrow window, 80% zoom) and a 1280×640 social preview (top crop) uploaded in repo Settings. Repo "About" description, website link and topics filled in.

**Decisions:**
- Every number in the README must be one I can defend (loop ≈ 130 lines, counted; eval numbers checked against results files).
- README reports that the prompt change improved *how* answers were reached (execution accuracy 18/21 → 20/21, misleading headlines 3 → 0), not the pass rate (26/27 both times).
- MP4 instead of GIF (smaller, sharper, works on GitHub/LinkedIn/portfolio). Raw video and large binaries stay out of Git.

**Concepts learned:**
- Layered documentation for two audiences; limitations paired with mitigations; decisions written as choice / why / trade-off.
- Mermaid diagrams as code (GitHub renders them; VS Code preview doesn't by default).
- Video compression: CRF, resolution, frame rate, even dimensions, pixel format, faststart; screen content compresses very well.
- Remote ahead of local after a web edit → `git pull` before working.

**Next step:** Step 10 (part 3): add the project to the portfolio site (GitHub Pages), using `screenshot.png` and the demo video. Then the "stranger test" on the finished README.

## Entry 10b — Step 10 (part 3): Portfolio + resume updated (16 Dec 2026)
**Done:**
- Portfolio (`index.html`, GitHub Pages) updated across every section:
  - Hero: 3+ yrs, stats (3+ yrs / 575K records migrated / 6 live projects), new intro, title "Data Analyst & Data Scientist", meta/og descriptions.
  - About: rewritten (Brisbane, WS Audiology, agent as proof of approach); cards incl. full work rights.
  - Experience: WS Audiology added as current role; Zenatix/Accenture titles and bullets matched to the resume.
  - Projects: full-width featured card for the Data Analyst AI Agent (screenshot `images/agent-screenshot.png`, Live App / Demo Video / GitHub links); Movie Recommender removed; Nashville updated to PostgreSQL + dbt.
  - Skills: regrouped into 7 groups incl. new "AI & LLMs"; added T-SQL, SQL Server, SSMS, DuckDB, dbt, Azure, Altair, TensorFlow.
  - Resume download saves as `Samad_Zaheer_Resume.pdf`; Resume button added to Contact.
- Published via GitHub web upload (no local clone on this laptop): Add file → Upload files, screenshot into `images/`.
- Resume (`samad_zaheer.docx`): Data Analyst AI Agent added as first project (97% answer accuracy, 32/33 questions); Calories Burnt Prediction removed; skills updated (T-SQL, DuckDB, Gemini API, LLM Agents; line renamed "ML, AI & Libraries").
- Removed the leftover WSA "Restricted" sensitivity label from the resume (footer text boxes + hidden document properties).

**Decisions:**
- Kept "3+ years" (dates on the page add up to ~37–38 months; 3.5+ only from ~May 2027).
- Portfolio can hold more projects than the resume (Calories stays on the portfolio).
- Agent accuracy is reported as "96% dev, 6/6 holdout" on the portfolio and "97% (32/33)" on the resume: both come from the same results.
- Export resume PDFs on a personal machine so the work laptop doesn't re-apply the label.

**Next step:** "Stranger test" on the README, then Step 11: resume and interview prep (explain the agent, the loop, tool calling, guardrails, evaluation, why no framework, limitations).