SELECT
    s.activity_id,
    s.split,
    -- date_id on every fact, so no fact-to-fact join is needed to filter by date
    to_char(a.start_date_local, 'YYYYMMDD')::INTEGER   AS date_id,
    {{ m_to_km('s.distance') }}                               AS distance_km,
    s.elapsed_time                                            AS elapsed_time_s,
    {{ speed_to_pace_s('s.average_speed') }}                  AS pace_s_per_km,
    {{ speed_to_pace_s('s.average_grade_adjusted_speed') }}   AS grade_adjusted_pace_s_per_km,
    s.average_heartrate,
    s.elevation_difference
FROM {{ ref('activity_split') }} s
JOIN {{ ref('activity') }} a USING (activity_id)
