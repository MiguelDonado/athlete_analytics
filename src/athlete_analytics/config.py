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
