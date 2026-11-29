SELECT
    b.activity_id,
    (lap->>'lap_index')::INTEGER             AS lap_index,
    (lap->>'elapsed_time')::INTEGER          AS elapsed_time,
    (lap->>'distance')::NUMERIC              AS distance,
    (lap->>'average_speed')::NUMERIC         AS average_speed,
    (lap->>'average_heartrate')::NUMERIC     AS average_heartrate,
    (lap->>'total_elevation_gain')::NUMERIC  AS total_elevation_gain,
    (lap->>'start_index')::INTEGER           AS start_index,
    (lap->>'end_index')::INTEGER             AS end_index
FROM {{ source('bronze', 'activity') }} b
-- INNER JOIN: Only rows whose activity_id in both tables
-- Keep only runs: silver.activity already decides what a run is
JOIN {{ ref('activity') }} a USING (activity_id)
-- One row per element of the laps array
-- For each activity in b, Postgres:
-- 1. takes that activity's payload->'laps' array,
-- 2. expands it into one row per lap,
-- 3. pairs each lap row with its own activity row (the CROSS JOIN).
CROSS JOIN LATERAL jsonb_array_elements(b.payload->'laps') AS lap
