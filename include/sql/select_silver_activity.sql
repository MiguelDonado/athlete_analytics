SELECT
    activity_id,
    private_note,
    distance,
    moving_time,
    elapsed_time,
    total_elevation_gain,
    average_heartrate
FROM silver.activity
WHERE activity_id = %(activity_id)s;
