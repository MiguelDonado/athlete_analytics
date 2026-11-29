"""Weekly pipeline: Strava -> bronze (-> silver -> gold).

Runs every Monday at 10:30 UTC and covers the week before it
(Monday 10:30 -> Monday 10:30).

Bronze: Strava activities stored as raw JSON. Activities already stored are
skipped: their data doesn't change.

================================================================================
Monitoring
================================================================================
healthchecks.io, with the logic of "no news is bad news". We receive an email in two cases:
- The pipeline fails: a task that fails for good pings /fail, and the email is immediate.
- The pipeline doesn't even execute (computer off, Airflow not started...): no success
  ping arrives, and the check emails once its grace time is over.
"""

import json
import logging
import os
from datetime import timedelta

import requests
from airflow.providers.common.sql.operators.sql import SQLExecuteQueryOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook
from airflow.sdk import dag, task, task_group
from cosmos import DbtTaskGroup, ExecutionConfig, ProfileConfig, ProjectConfig
from cosmos.profiles import PostgresUserPasswordProfileMapping
from pendulum import datetime

from athlete_analytics.config import (
    CONN_ID,
    DBT_EXECUTABLE,
    DBT_PROJECT_DIR,
    SQL_DIR,
    STREAM_KEYS,
    read_sql,
)
from athlete_analytics.healthchecks import ping_failure
from athlete_analytics.strava_client import get_access_token, strava_get

logger = logging.getLogger(__name__)


def _on_task_ping_failure(context):
    """
    Alerts you right away. It also stops a failed catchup run from being hidden when another run succeeds in the same window.
    """
    ping_failure()


@dag(
    schedule="30 10 * * 1",  # Mondays at 10:30 UTC
    start_date=datetime(2026, 11, 1),
    catchup=True,
    max_active_runs=1,
    default_args={
        "retries": 3,
        "retry_delay": timedelta(minutes=2),          # first wait
        "retry_exponential_backoff": True,            # double the wait each time
        "max_retry_delay": timedelta(minutes=30),     # upper limit for any single wait,
        "on_failure_callback": _on_task_ping_failure,  # Called only when the task fails for good
    },
    tags=["strava"],
    is_paused_upon_creation=False,
    # Folder where Airflow looks for .sql files
    template_searchpath=str(SQL_DIR),
)
def athlete_pipeline():

    # A task group only groups tasks in the UI; it doesn't change execution order.
    @task_group
    def bronze():
        create_tables = SQLExecuteQueryOperator(
            task_id="create_tables",
            conn_id=CONN_ID,
            sql="create_bronze.sql",
        )

        @task
        def list_new_activity_ids(logical_date=None) -> list[int]:
            """
                 Parameters:
            - logical_date: We never pass logical_date. 
                            When Airflow runs a task, it looks at the functions parameter names,
                            and if one matches a value it knows about, it passes that value in.
                            logical_date = this run's date
            """
            token = get_access_token()
            activities = strava_get(
                "/athlete/activities", token,
                after=int((logical_date - timedelta(days=7)).timestamp()),
                before=int(logical_date.timestamp()),
                per_page=200,
            )
            ids = [a["id"] for a in activities]

            # Get id of stored activities
            # row[0]: just the id
            stored_ids = {
                row[0] for row in PostgresHook(postgres_conn_id=CONN_ID).get_records(
                    read_sql("select_bronze_stored_activity_ids.sql"),
                    parameters={"activity_ids": ids},
                )
            }
            new = [a for a in activities if a["id"] not in stored_ids]

            if not new:
                logger.info("No new activities: %d found in the week, all already stored", len(ids))
                return []
            logger.info("%d new activities (%d already stored):", len(new), len(stored_ids))
            for a in new:
                logger.info("  %s | %s | %s", a["id"], a["start_date_local"], a["name"])
            return [a["id"] for a in new]

        @task
        def load_activities(ids: list[int]):
            if not ids:
                logger.info("Nothing to load")
                return
            token = get_access_token()
            conn = PostgresHook(postgres_conn_id=CONN_ID).get_conn()
            try:
                for activity_id in ids:
                    activity = strava_get(f"/activities/{activity_id}", token)
                    streams = strava_get(
                        f"/activities/{activity_id}/streams", token,
                        keys=STREAM_KEYS, key_by_type="true",
                    )

                    with conn.cursor() as cur:
                        cur.execute(
                            read_sql("insert_bronze_activity.sql"),
                            {"activity_id": activity_id, "payload": json.dumps(activity)},
                        )
                        cur.execute(
                            read_sql("insert_bronze_activity_stream.sql"),
                            {"activity_id": activity_id, "payload": json.dumps(streams)},
                        )
                    # - cur.execute(): the INSERT changes the tables right away, inside an open transaction.
                    #   Until commit, only this connection sees the changes
                    # - conn.commit(): closes the transaction, the changes take effect and are visible to everyone.
                    #   Without commit (rollback, error, close), Postgres rolls them back
                    # One commit per activity: if a later one fails, earlier ones stay stored.
                    conn.commit()
                    logger.info("Stored activity %s", activity_id)
            finally:
                conn.close()

        create_tables >> load_activities(list_new_activity_ids())

    # DbtTaskGroup: Reads your dbt project and creates one Airflow task
    # group with tasks for every model, like your bronze() group. Cosmos 
    # works out the order between models from ref()/source()
    dbt = DbtTaskGroup(
        # One group for all dbt models
        group_id="dbt",
        # Where the dbt project is
        project_config=ProjectConfig(DBT_PROJECT_DIR),
        # Builds dbt's profile from the Airflow connection, so there's no profiles.yml
        profile_config=ProfileConfig(
            profile_name="athlete_analytics",   # must match `profile:` in dbt_project.yml
            target_name="prod",
            # Reads the athlete_db connection and builds the profile from it
            profile_mapping=PostgresUserPasswordProfileMapping(
                conn_id=CONN_ID,
                # Fallback schema for a model that doesnt say where it goes.
                profile_args={"schema": "public"},
            ),
        ),
        # Where the dbt program is (its own venv)
        execution_config=ExecutionConfig(dbt_executable_path=DBT_EXECUTABLE),
    )
    
    @task
    def ping_success():
        requests.get(os.environ["HEALTHCHECK_URL"], timeout=10).raise_for_status()

    bronze() >> dbt >> ping_success()


athlete_pipeline()
