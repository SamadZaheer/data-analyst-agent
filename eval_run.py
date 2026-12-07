"""Evaluation runner: runs the agent on test cases and scores the asnwers."""
import hashlib
import json
from datetime import datetime
from pathlib import Path
import pandas as pd
from agent import ask, MODEL
from prompts import SYSTEM_PROMPT
from tools import run_sql
from scoring import score_case, diagnose, execution_match
from eval_cases import CASES
import time
import argparse

# Short fingerprint of the system prompt. It changes whenever the prompt changes.
PROMPT_HASH = hashlib.sha256(SYSTEM_PROMPT.encode("utf-8")).hexdigest()[:8]

def get_gold(case):
    """Run the case's gold SQL. Returns a DataFrame, or None for refuse cases."""
    sql = case.get("gold_sql")
    if not sql:
        return None
    res = run_sql(sql)
    if not res["ok"]:
        raise RuntimeError(f"Gold SQL failed for {case['id']}: {res['error']}")
    return res["data"]

def run_case(case):
    """Run one test case end to end and return one result row (a dict)."""
    gold_df = get_gold(case)
    r = ask(case["question"], verbose=False)

    row = {
        "id": case["id"],
        "split": case.get("split"),
        "level": case.get("level"),
        "check": case["check"],
        "status": r.status,
        "steps": r.steps,
        "error": r.error_message,
        "failed_queries": r.failed_queries,
        "seconds": round(r.seconds, 1),
        "answer": r.answer,
        "sql": [q.sql for q in r.queries],
        "model": MODEL,
        "prompt_hash": PROMPT_HASH,
    }

    if r.status == "api_error":
        # Infrastructure failure: excluded from accuracy, re-run later.
        row.update(passed=None, reason=f"excluded: {r.error_code}", exec_match=None, diagnosis="excluded")
        return row

    passed, reason = score_case(case, r.answer, gold_df)
    exec_match = execution_match(case, r.queries, gold_df)
    row.update(passed=passed, reason=reason, exec_match=exec_match, diagnosis=diagnose(passed, exec_match))
    return row

RPM_LIMIT = 15
SECONDS_PER_REQUEST = 60 / RPM_LIMIT    # 4.0 seconds per request

RESULTS_DIR = Path(__file__).parent / "results"

def new_results_path(label):
    """A fresh results file name, e.g. results/20261127_1130_baseline_7af2154c.jsonl"""
    RESULTS_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    return RESULTS_DIR / f"{stamp}_{label}_{PROMPT_HASH}.jsonl"

def select_cases(split="dev", ids=None, limit=None):
    """Pick which ytest cases to run: one split, optionally only some ids or the first N."""
    cases = [c for c in CASES if c["split"] == split]
    if ids:
        cases = [c for c in cases if c["id"] in ids]
        missing = set(ids) - {c["id"] for c in cases}
        if missing:
            raise ValueError(f"Unknown case ids for split '{split}': {missing}")
    if limit:
        cases = cases[:limit]
    return cases

def _progress_label(row):
    """One short line summarising a finished case."""
    mark = {True: "PASS", False: "FAIL", None: "SKIP"}[row["passed"]]
    return f"{mark}  {row['diagnosis']}  ({row['steps']} steps, {row['seconds']}s)"

def run_eval(cases, out_path):
    """Run cases one by one with pacing. saving each row as it finihes."""
    if not cases:
        raise ValueError("No cases selected: check the split, ids and limit.")
    rows = []
    total = len(cases)
    for i, case in enumerate(cases, start=1):
        print(f"[{i}/{total}] {case['id']} ...", end=" ", flush=True)
        row = run_case(case)
        rows.append(row)

        with out_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")

        print(_progress_label(row))

        # Daily quota gone: every remaining case would fail too, so stop.
        if row["status"] == "api_error" and "PerDay" in (row["error"] or ""):
            print("\nDaily quota reached: stopping the run early.")
            break

        # Pacing: ive each request we just used 4 seconds of "budget".
        if i < total:
            wait = SECONDS_PER_REQUEST * row["steps"] - row["seconds"]
            if wait > 1:
                time.sleep(wait)

    return rows

def load_results(path):
    """Read a saved JSONL results file back into a list of row dicts."""
    with Path(path).open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]

def summarise(rows):
    """Print accuracy, a breakdown by level, diagnosis counts and failures."""
    df = pd.DataFrame(rows)
    scored = df[df["passed"].notna()].copy()
    scored["passed"] = scored["passed"].astype(bool)
    excluded = len(df) - len(scored)

    n, n_pass = len(scored), int(scored["passed"].sum())
    print(f"\nAnswer accuracy:  {n_pass}/{n} = {n_pass / n:.0%}" if n else "\nNo scored cases.")

    ex = scored[scored["exec_match"].notna()]
    if len(ex):
        n_ex = int(ex["exec_match"].astype(bool).sum())
        print(f"Execution accuracy: {n_ex}/{len(ex)} = {n_ex / len(ex):.0%} (answerable cases only)")
    print(f"Excluded (API errors): {excluded}")

    if n:
        print("\nBy level:")
        by_level = scored.groupby("level")["passed"].agg(["sum", "count"])
        for level, r in by_level.iterrows():
            print(f"  {level:13} {int(r['sum'])}/{int(r['count'])}")

    print("\nDiagnosis:")
    for label, count in df["diagnosis"].value_counts().items():
        print(f"  {label:13} {count}")

    failed = scored[~scored["passed"]]
    if len(failed):
        print("\nFailures:")
        for _, r in failed.iterrows():
            print(f"  {r['id']}: {r['diagnosis']} | {r['reason']}")

def parse_args():
    """Read options from the command line."""
    p = argparse.ArgumentParser(description="Run the agent on evaluation cases and score it.")
    p.add_argument("--split", default="dev", choices=["dev", "holdout"], help="which test set to run (default: dev)")
    p.add_argument("--ids", nargs="+", help="run only these case ids")
    p.add_argument("--limit", type=int, help="run only the first N cases")
    p.add_argument("--label", default="test", help="name for this run, used in the file name (e.g. baseline)")
    return p.parse_args()

if __name__ == "__main__":
    args = parse_args()
    cases = select_cases(args.split, args.ids, args.limit)

    if args.split == "holdout":
        print("The holdout set should be run ONCE, at the very end.")
        if input("Type 'yes' to continue: ").strip().lower() != "yes":
            raise SystemExit("Cancelled.")

    print(f"Prompt hash: {PROMPT_HASH}   Model: {MODEL}   "
          f"Split: {args.split}   Cases: {len(cases)}\n")
    out_path = new_results_path(args.label)
    rows = run_eval(cases, out_path)
    summarise(rows)
    print(f"\nSaved to {out_path}")