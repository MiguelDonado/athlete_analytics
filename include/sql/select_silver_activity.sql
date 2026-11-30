SELECT
    activity_id,
    private_note,
    distance,
    moving_time,
    elapsed_time,
    total_elevation_gain,
    average_heartrate,
    start_lat,
    start_lng
FROM silver.activity
WHERE activity_id = %(activity_id)s;
