SELECT
    activity_id,
    to_char(start_date_local, 'YYYYMMDD')::INTEGER   AS date_id,
    {{ m_to_km('distance') }}                        AS distance_km,
    moving_time                                      AS moving_time_s,
    elapsed_time                                     AS elapsed_time_s,
    total_elevation_gain,
    calories,
    average_heartrate
FROM {{ ref('activity') }}
