"""verify_new_cases.py: second-method and trap checks for new dev cases (no API)."""
from tools import run_sql

CHECKS = {
    "Brisbane: LGA (gold) vs police region (trap) - must differ": """
        SELECT
          SUM(CASE WHEN loc_local_government_area = 'Brisbane City' THEN 1 ELSE 0 END) AS lga_gold,
          SUM(CASE WHEN police_region = 'Brisbane' THEN 1 ELSE 0 END) AS region_trap
        FROM crashes WHERE crash_year = 2024
    """,
    "Fatal share by region via agg_crash_factors - should match gold": """
        SELECT police_region,
               100.0 * CAST(SUM(CASE WHEN crash_severity = 'Fatal' THEN count_crashes ELSE 0 END) AS DOUBLE)
               / SUM(count_crashes) AS pct_fatal
        FROM agg_crash_factors
        WHERE crash_year = 2024 AND police_region <> 'Unknown'
        GROUP BY police_region ORDER BY pct_fatal DESC
    """,
    "Fatal COUNT by region (trap) - top should NOT be Far Northern": """
        SELECT police_region, COUNT(*) AS fatal_crashes
        FROM crashes WHERE crash_year = 2024 AND crash_severity = 'Fatal'
        GROUP BY police_region ORDER BY fatal_crashes DESC
    """,
    "Hospitalised: people (gold) vs crashes (trap) vs agg_casualties (2nd method)": """
        SELECT
          (SELECT SUM(count_casualty_hospitalised) FROM crashes
            WHERE crash_year = 2024) AS people_gold,
          (SELECT COUNT(*) FROM crashes
            WHERE crash_year = 2024 AND crash_severity = 'Hospitalisation') AS crashes_trap,
          (SELECT SUM(casualty_count) FROM agg_casualties
            WHERE crash_year = 2024 AND casualty_severity = 'Hospitalisation') AS agg_check
    """,
    "Road surface values in 2024 - is 'Unsealed - Wet' > 0?": """
        SELECT crash_road_surface_condition, COUNT(*) AS n
        FROM crashes WHERE crash_year = 2024
        GROUP BY crash_road_surface_condition ORDER BY crash_road_surface_condition
    """,
}

for title, sql in CHECKS.items():
    res = run_sql(sql)
    print(f"\n=== {title}")
    print(res["data"].to_string(index=False) if res["ok"] else f"ERROR: {res['error']}")