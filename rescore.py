"""rescore.py: re-apply the current scorer to saved results files (no API calls).

Re-runs each saved SQL query through run_sql to rebuild its result, then scores
again with score_case / execution_match / diagnose. Prints only; never edits files.
"""
import argparse
from types import SimpleNamespace

from eval_cases import CASES
from eval_run import get_gold, load_results, summarise
from scoring import diagnose, execution_match, score_case
from tools import run_sql

SQL_KEY = "sql"   
CASES_BY_ID = {c["id"]: c for c in CASES}


def rescore_row(row: dict) -> dict:
    """Score one saved row again with the current scorer."""
    if row["status"] == "api_error":
        return row                       # still excluded, nothing to score
    case = CASES_BY_ID[row["id"]]
    gold_df = get_gold(case)
    queries = []
    for sql in row[SQL_KEY]:
        res = run_sql(sql)
        queries.append(SimpleNamespace(ok=res["ok"], data=res.get("data")))
    passed, reason = score_case(case, row["answer"], gold_df)
    exec_match = execution_match(case, queries, gold_df)
    return {**row, "passed": passed, "reason": reason,
            "exec_match": exec_match, "diagnosis": diagnose(passed, exec_match)}


def main():
    parser = argparse.ArgumentParser(description="Re-score saved eval results.")
    parser.add_argument("paths", nargs="+", help="results .jsonl files")
    args = parser.parse_args()

    for path in args.paths:
        old_rows = load_results(path)
        unknown = [r["id"] for r in old_rows if r["id"] not in CASES_BY_ID]
        if unknown:
            raise ValueError(f"{path}: case ids no longer in eval_cases.py: {unknown}")
        new_rows = [rescore_row(r) for r in old_rows]

        print(f"\n########## {path}")
        changed = [(o["id"], o["diagnosis"], n["diagnosis"])
                   for o, n in zip(old_rows, new_rows) if o["diagnosis"] != n["diagnosis"]]
        for case_id, before, after in changed:
            print(f"  changed: {case_id}: {before} -> {after}")
        if not changed:
            print("  no diagnosis changes")
        out = summarise(new_rows)
        if out:
            print(out)


if __name__ == "__main__":
    main()