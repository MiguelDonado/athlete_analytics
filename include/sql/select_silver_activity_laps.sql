SELECT
    lap_index,
    distance,
    elapsed_time,
    average_speed,
    average_heartrate,
    total_elevation_gain
FROM silver.activity_lap
WHERE activity_id = %(activity_id)s
ORDER BY lap_index;
