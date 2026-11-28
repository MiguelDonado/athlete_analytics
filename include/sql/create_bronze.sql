-- =============================================================================
-- Schema "bronze": Strava responses stored as received (raw JSON), so silver
-- can be rebuilt without calling the API again.
-- =============================================================================

CREATE SCHEMA IF NOT EXISTS bronze;

-- One row per activity: GET /activities/{id} (includes laps, splits, private note)
CREATE TABLE IF NOT EXISTS bronze.activity (
    activity_id BIGINT      PRIMARY KEY,
    payload     JSONB       NOT NULL,
    fetched_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- One row per activity: GET /activities/{id}/streams (key_by_type=true)
CREATE TABLE IF NOT EXISTS bronze.activity_stream (
    activity_id BIGINT      PRIMARY KEY,
    payload     JSONB       NOT NULL,
    fetched_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
