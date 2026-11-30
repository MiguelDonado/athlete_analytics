"""Check the enrichment prompt on real runs, before it goes into the DAG.

Runs on the host (not in Airflow), reading silver from athlete-db on localhost:5439.
Each run is one API call.

    uv run python scripts/try_llm_enrichment.py
"""

from pathlib import Path

import psycopg
from dotenv import dotenv_values, load_dotenv
from psycopg.rows import dict_row

from athlete_analytics.llm import PROMPT_HASH, enrich_activity

load_dotenv()  # Reads ANTHROPIC_API_KEY from .env
DB = dotenv_values("athlete-db.env")
SQL_DIR = Path("include/sql")

# One run of each kind of session
ACTIVITY_IDS = [
    20782441244,  # Easy R0
    20803393934,  # CACO (continuous_hills)
    20996472215,  # 3 h trail with 5' surges
    20755632884,  # Fartlek 8x(400 R3 + 400 R1)
    21111466732,  # FARTLEK 6x800 R3+ / 400 R1
    21025749051,  # ONDULADO CAMBIOS RITMO UMBRAL 5x(8' R3 + 3' R1)
    20815972871,  # Series 10x(30'' R4 + 30'' rec parado) x2
    21069464555,  # Series 10x200 R3+ + 2x1000 R3+
    20860960500,  # TRIANGULAR
]

print(f"Prompt hash: {PROMPT_HASH}\n")
with psycopg.connect(
    host="localhost", port=5439, dbname=DB["POSTGRES_DB"],
    user=DB["POSTGRES_USER"], password=DB["POSTGRES_PASSWORD"], row_factory=dict_row,
) as conn:
    for activity_id in ACTIVITY_IDS:
        params = {"activity_id": activity_id}
        activity = conn.execute((SQL_DIR / "select_silver_activity.sql").read_text(), params).fetchone()
        laps = conn.execute((SQL_DIR / "select_silver_activity_laps.sql").read_text(), params).fetchall()

        result, model = enrich_activity(activity, laps)

        print("=" * 80)
        print(activity["private_note"].replace("\r", "").replace("\n", " | "))
        print(f"-> {result.session_type} | {result.intensity} | execution: {result.execution} | model: {model}")
        if result.insights:
            print(result.insights)
        print()
