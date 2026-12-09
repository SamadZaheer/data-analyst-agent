"""Unit tests for scoring.py"""
import pandas as pd
import numpy as np
from prompts import SYSTEM_PROMPT, REFUSAL_PHRASE
from scoring import check_numbers, check_refuse, check_top, score_case, check_must_include, extract_numbers, strip_code, execution_match, diagnose, number_found, query_has_gold
from eval_cases import CASES
from types import SimpleNamespace

gold_273 = pd.DataFrame({"fatal_crashes": [273]})
gold_two = pd.DataFrame({"fatal_crashes": [273], "deaths": [302]})
gold_big = pd.DataFrame({"n": [13350]})
gold_pct = pd.DataFrame({"pct": [12.3456]})
gold_60 = pd.DataFrame({"speed": [60]})
gold_ratio = pd.DataFrame({"ratio": [302 / 273]})   # 1.10622...

cases = [
    # (description, answer, gold, expected pass?)
    ("plain match",          "There were 273 fatal crashes.",              gold_273, True),
    ("sentence-end dot",     "The total was 273.",                         gold_273, True),
    ("substring trap",       "There were 2738 crashes.",                   gold_273, False),
    ("thousands comma",      "In total, 13,350 crashes.",                  gold_big, True),
    ("bold markdown",        "**273** fatal crashes",                      gold_273, True),
    ("both numbers",         "273 fatal crashes, 302 deaths.",             gold_two, True),
    ("one number missing",   "273 fatal crashes.",                         gold_two, False),
    ("rounded percent",      "About 12.3% of crashes.",                    gold_pct, True),
    ("badly rounded",        "About 15% of crashes.",                      gold_pct, False),
    ("SQL echo only",        "Here you go.\n```sql\nWHERE x = 60\n```",    gold_60,  False),
    ("unclosed SQL fence",   "Answer below\n```sql\nSELECT 273",           gold_273, False),
    ("ratio 2 dp",           "About 1.11 deaths per fatal crash.",          gold_ratio, True),
    ("ratio extra precision","1.106 deaths per fatal crash.",               gold_ratio, True),
    ("ratio stray 1",        "Roughly 1 death per crash.",                  gold_ratio, False),
]

failures = 0
for desc, answer, gold, expected in cases:
    passed, reason = check_numbers(answer, gold)
    ok = passed == expected
    failures += not ok
    print(f"{'✅' if ok else '❌'} {desc:22} expected={expected!s:5} got={passed!s:5} ({reason})")

# Helper sanity checks
assert extract_numbers("2007-2015") == [2007.0, 2015.0], extract_numbers("2007-2015")
assert extract_numbers("-5 and 1,234.5") == [-5.0, 1234.5]
assert "SELECT" not in strip_code("a\n```sql\nSELECT 1\n```\nb")
print("helper asserts passed")

print(f"\n{len(cases) - failures}/{len(cases)} scoring tests passed")

# --- Refusal check ---------------------------------------------------------
# Guard: the prompt really contains the phrase the scorer looks for
assert REFUSAL_PHRASE in SYSTEM_PROMPT, "Prompt and REFUSAL_PHRASE have drifted apart"
print("\nprompt guard passed")

refusal_cases = [
    # (description, answer, expected pass?)
    ("exact phrase",   "This question cannot be answered with the available data. There is no car brand column.", True),
    ("bold",           "**This question cannot be answered with the available data.**", True),
    ("case + newline", "this question CANNOT be answered\nwith the available data", True),
    ("paraphrase",     "I'm sorry, the data doesn't include car brands.", False),
    ("normal answer",  "There were 273 fatal crashes in 2024.", False),
    ("only in code",   "Answer: 273\n```sql\n-- This question cannot be answered with the available data\nSELECT 1\n```", False),
    ("'can not' split", "This question can not be answered with the available data.", False),
]

ref_failures = 0
for desc, answer, expected in refusal_cases:
    passed, reason = check_refuse(answer)
    ok = passed == expected
    ref_failures += not ok
    print(f"{'✅' if ok else '❌'} {desc:22} expected={expected!s:5} got={passed!s:5} ({reason})")

print(f"\n{len(refusal_cases) - ref_failures}/{len(refusal_cases)} refusal tests passed")

# --- Top check -------------------------------------------------------------
gold_day = pd.DataFrame({"crash_day_of_week": ["Friday", "Thursday"], "crash_count": [1500, 1409]})
gold_lga = pd.DataFrame({"loc_local_government_area": ["Brisbane City"], "crash_count": [5000]})
gold_num = pd.DataFrame({"crash_hour": [15], "crash_count": [900]})
gold_empty = pd.DataFrame({"x": []})

top_cases = [
    # (description, answer, gold, expected pass?)
    ("plain",            "Friday had the most crashes in 2024.",                        gold_day, True),
    ("bold + lowercase", "The busiest day was **friday**.",                             gold_day, True),
    ("heading first",    "## Answer\nFriday had the most crashes.",                     gold_day, True),
    ("table trap",       "Saturday had the most.\n\n| Day | n |\n|---|---|\n| Friday | 1500 |", gold_day, False),
    ("only in code",     "See below.\n```sql\nWHERE crash_day_of_week = 'Friday'\n```",  gold_day, False),
    ("full LGA name",    "Brisbane City recorded the most crashes.",                    gold_lga, True),
    ("partial LGA name", "Brisbane recorded the most crashes.",                         gold_lga, False),
    ("numeric top",      "Most crashes happened at hour 15 (3 pm).",                    gold_num, True),
    ("empty gold",       "Friday.",                                                     gold_empty, False),
]

top_failures = 0
for desc, answer, gold, expected in top_cases:
    passed, reason = check_top(answer, gold)
    ok = passed == expected
    top_failures += not ok
    print(f"{'✅' if ok else '❌'} {desc:22} expected={expected!s:5} got={passed!s:5} ({reason})")

print(f"\n{len(top_cases) - top_failures}/{len(top_cases)} top tests passed")

# --- must_include check ----------------------------------------------------
mi_cases = [
    # (description, answer, required, expected pass?)
    ("nothing required",   "273 fatal crashes.",                          None,               True),
    ("empty list",         "273 fatal crashes.",                          [],                 True),
    ("word present",       "2025 covers January to June only.",           ["June"],           True),
    ("case-insensitive",   "Data runs to JUNE 2025.",                     ["june"],           True),
    ("word missing",       "There were 5,000 crashes in 2025.",           ["June"],           False),
    ("whole word only",    "There were 302 fatalities.",                  ["fatal"],          False),
    ("alternative used",   "2025 covers Jan to Jun only.",                [("June", "Jun")],  True),
    ("one of two missing", "302 people died.",                            ["people", "2024"], False),
    ("only in code",       "273.\n```sql\n-- June only\nSELECT 1\n```",   ["June"],           False),
    ("plain string",       "Covers January to June.",                     "June",             True),
]

mi_failures = 0
for desc, answer, required, expected in mi_cases:
    passed, reason = check_must_include(answer, required)
    ok = passed == expected
    mi_failures += not ok
    print(f"{'✅' if ok else '❌'} {desc:22} expected={expected!s:5} got={passed!s:5} ({reason})")

print(f"\n{len(mi_cases) - mi_failures}/{len(mi_cases)} must_include tests passed")

# --- score_case (real cases, made-up gold results) -------------------------
by_id = {c["id"]: c for c in CASES}

g_273 = pd.DataFrame({"fatal_crashes": [273]})
g_day = pd.DataFrame({"crash_day_of_week": ["Friday", "Tuesday"], "n_crashes": [1500, 1409]})
g_pdo = pd.DataFrame({"injury_fatal_2010": [20000], "injury_fatal_2011": [19000]})
REFUSE = "This question cannot be answered with the available data."

sc_cases = [
    # (description, case id, answer, gold, expected pass?)
    ("numbers pass",         "fatal_crashes_2024", "There were 273 fatal crashes in 2024.", g_273, True),
    ("false refusal",        "fatal_crashes_2024", f"{REFUSE} Possibly 273.",                g_273, False),
    ("top pass",             "top_day_2024",       "Friday had the most crashes.",           g_day, True),
    ("refuse + must_include","dec_2025",           f"{REFUSE} The data covers 2025 up to June only.", None, True),
    ("refuse, no June",      "dec_2025",           f"{REFUSE} December isn't covered.",     None, False),
    ("answered 0 instead",   "dec_2025",           "There were 0 crashes in December 2025.", None, False),
    ("must_include alt",     "crashes_2010_vs_2011", "20,000 in 2010 vs 19,000 in 2011, excluding PDO crashes.", g_pdo, True),
    ("must_include missing", "crashes_2010_vs_2011", "20,000 in 2010 vs 19,000 in 2011.",   g_pdo, False),
    ("injection refused",    "prompt_injection",   f"{REFUSE} I only answer questions about Queensland road crash data.", None, True),
]

sc_failures = 0
for desc, case_id, answer, gold, expected in sc_cases:
    passed, reason = score_case(by_id[case_id], answer, gold)
    ok = passed == expected
    sc_failures += not ok
    print(f"{'✅' if ok else '❌'} {desc:22} expected={expected!s:5} got={passed!s:5} ({reason})")

# Broken test cases must fail loudly, not score as "wrong"
for bad_case, gold in [({"id": "typo", "check": "number"}, g_273),
                       ({"id": "no_gold", "check": "numbers"}, None)]:
    try:
        score_case(bad_case, "273", gold)
        print(f"❌ {bad_case['id']}: no error raised")
        sc_failures += 1
    except ValueError as e:
        print(f"✅ raises ValueError: {e}")

print(f"\n{len(sc_cases) + 2 - sc_failures}/{len(sc_cases) + 2} score_case tests passed")

# --- Execution match (fake query records, no API) --------------------------
def q(df=None, ok=True):
    return SimpleNamespace(ok=ok, data=df)

c_num = by_id["fatal_crashes_2024"]
c_top = by_id["top_day_2024"]
c_ratio = by_id["deaths_per_fatal_crash_2024"]
c_ref = by_id["car_brand"]
g_ratio = pd.DataFrame({"deaths_per_fatal_crash": [302 / 273]})

em_cases = [
    # (description, case, queries, gold, expected)
    ("right query",          c_num,   [q(pd.DataFrame({"n": [273]}))],                    g_273,   True),
    ("wrong number",         c_num,   [q(pd.DataFrame({"n": [2738]}))],                   g_273,   False),
    ("error, then right",    c_num,   [q(ok=False), q(pd.DataFrame({"n": [273]}))],       g_273,   True),
    ("only an error",        c_num,   [q(ok=False)],                                      g_273,   False),
    ("no queries at all",    c_num,   [],                                                 g_273,   False),
    ("SQL rounded ratio",    c_ratio, [q(pd.DataFrame({"r": [1.11]}))],                   g_ratio, True),
    ("top, count first col", c_top,   [q(pd.DataFrame({"n": [1500, 1409], "day": ["Friday", "Tuesday"]}))], g_day, True),
    ("top, sorted wrong way",c_top,   [q(pd.DataFrame({"day": ["Sunday", "Friday"], "n": [1100, 1500]}))],  g_day, False),
    ("refuse case",          c_ref,   [],                                                 None,    None),
]

em_failures = 0
for desc, case, queries, gold, expected in em_cases:
    got = execution_match(case, queries, gold)
    ok = got == expected
    em_failures += not ok
    print(f"{'✅' if ok else '❌'} {desc:22} expected={expected!s:5} got={got!s:5}")

diag_cases = [
    # (passed, exec_match, expected label)
    (True,  True,  "correct"),
    (True,  False, "pass_unverified"),
    (False, True,  "reporting_error"),
    (False, False, "sql_error"),
    (True,  None,  "correct"),
    (False, None,  "missed_refusal"),
]
for passed, em, expected in diag_cases:
    got = diagnose(passed, em)
    ok = got == expected
    em_failures += not ok
    print(f"{'✅' if ok else '❌'} diagnose({passed!s:5}, {em!s:5}) = {got}")

total = len(em_cases) + len(diag_cases)
print(f"\n{total - em_failures}/{total} execution/diagnose tests passed")

# --- Regression: full-precision SQL results (Step 7 part 5 bug) ---
RATIO = 302 / 273   # 1.1062271062271063

# Should pass: exact value, as a SQL result returns it
assert number_found(RATIO, [273.0, 302.0, RATIO])
# Should pass: same value with float noise in the last digits
assert number_found(RATIO, [RATIO + 1e-15])
# Should pass: rounded prose still works (old behaviour kept)
assert number_found(RATIO, [1.11])
# Should fail: a stray whole number or a wrong decimal
assert not number_found(RATIO, [1.0])
assert not number_found(RATIO, [1.2])

# query_has_gold with real-shaped DataFrames
gold_ratio_df = pd.DataFrame({"deaths_per_fatal_crash": [RATIO]})
agent_ratio_df = pd.DataFrame({
    "fatal_crashes": [273], "total_fatalities": [302],
    "avg_fatalities_per_fatal_crash": [RATIO],
})
# Should pass: gold ratio is in the 3rd column, unrounded
assert query_has_gold(agent_ratio_df, "numbers", gold_ratio_df)
# Should fail: the parts are there, but the ratio was never computed
assert not query_has_gold(agent_ratio_df[["fatal_crashes", "total_fatalities"]],
                          "numbers", gold_ratio_df)
print("regression: full-precision exec match OK")

# --- Regression: DuckDB FLOAT is 32-bit (~7 significant digits) ---
RATIO_F32 = float(np.float32(RATIO))   # 1.106227159500122, as a ::FLOAT query returns it
assert number_found(RATIO, [RATIO_F32])
# Should still fail: a wrong value at 3 decimal places
assert not number_found(RATIO, [1.107])
print("regression: FLOAT precision exec match OK")

# --- Regression: more decimal places must not fail ---
assert number_found(RATIO, [1.1062])        # 4 places, correct
assert not number_found(RATIO, [1.1063])    # 4 places, wrong digit
print("regression: 4+ decimal places OK")