"""Print chosen rows from a saved results file: id, diagnosis, SQL run, answer."""
import sys
from eval_run import load_results

path, ids = sys.argv[1], set(sys.argv[2:])
for r in load_results(path):
    if ids and r["id"] not in ids:
        continue
    print("=" * 70)
    print(f"{r['id']} | {r['diagnosis']} | {r['reason']}")
    print("\nSQL actually run:")
    for sql in r['sql']:
        print("  ", sql)
    print("\nAnswer:\n", r['answer'])