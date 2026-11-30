-- Index on activity_id:
-- The Shiny app filters streams by activity_id. Without an index, Postgres
-- would have to read all 1M+ rows to find one activity's samples, which is slow.
-- The index lets it find the streams for a given activity_id directly.
--
-- The model only creates the table, so to run extra SQL after the build we
-- use the post_hook option. Setting it with config() in this file means it
-- only affects this model.
--
-- { this } = the table this model has built (gold.fct_activity_stream).
{{ config(post_hook="CREATE INDEX ON {{ this }} (activity_id)") }}

SELECT
    s.activity_id,
    s.sample_index,
    to_char(a.start_date_local, 'YYYYMMDD')::INTEGER   AS date_id,
    s.time,
    {{ m_to_km('s.distance') }}                        AS distance_km,
    s.altitude,
    -- NULL while stopped (speed 0)
    {{ speed_to_pace_s('s.velocity_smooth') }}         AS pace_s_per_km,
    s.heartrate,
    s.grade_smooth
FROM {{ ref('activity_stream') }} s
JOIN {{ ref('activity') }} a USING (activity_id)
