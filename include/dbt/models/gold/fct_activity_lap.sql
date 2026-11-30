SELECT
    l.activity_id,
    l.lap_index,
    -- date_id on every fact, so no fact-to-fact join is needed to filter by date
    to_char(a.start_date_local, 'YYYYMMDD')::INTEGER   AS date_id,
    l.elapsed_time                                     AS elapsed_time_s,
    {{ m_to_km('l.distance') }}                        AS distance_km,
    {{ speed_to_pace_s('l.average_speed') }}           AS pace_s_per_km,
    l.average_heartrate,
    l.total_elevation_gain,
    l.start_index,
    l.end_index
FROM {{ ref('activity_lap') }} l
JOIN {{ ref('activity') }} a USING (activity_id)
