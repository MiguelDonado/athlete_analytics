"""
Stores constants
"""

from pathlib import Path

##########################
# SQL
##########################
# Where the project's include/ folder is inside the Airflow containers
SQL_DIR = Path("/usr/local/airflow/include/sql")


def read_sql(filename: str) -> str:
    return (SQL_DIR / filename).read_text()

##########################
# Airflow
##########################
# Airflow connection id: Airflow reads it from AIRFLOW_CONN_ATHLETE_DB in .env
CONN_ID = "athlete_db"

##########################
# Strava
##########################
# Streams requested from GET /activities/{id}/streams
STREAM_KEYS = "time,distance,altitude,velocity_smooth,heartrate,grade_smooth"
# Refresh token file, inside the Airflow containers (include/ is mounted)
TOKEN_FILE = Path("/usr/local/airflow/include/strava_token.json")

##########################
# Heart rate (to turn the coach's %FCR zones into bpm for the LLM)
##########################
HR_MAX = 190   # theoretical maximum
# Assumed, not measured: typical for a trained runner. With it R3 is ~170-180 bpm,
# which matches how R3 feels. Update it if it gets measured.
HR_REST = 50

##########################
# dbt
##########################
# dbt project folder, inside the Airflow containers (include/ is mounted)
DBT_PROJECT_DIR = Path("/usr/local/airflow/include/dbt")
# dbt program, installed in its own venv by the Dockerfile
DBT_EXECUTABLE = Path("/usr/local/airflow/dbt_venv/bin/dbt")