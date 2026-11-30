-- Units stay as Strava sends them: distance in metres, 
-- times in seconds. Converting to km 
-- is presentation, so it belongs in gold.

SELECT
    activity_id,
    (payload->>'start_date_local')::TIMESTAMP     AS start_date_local,
    (payload->>'distance')::NUMERIC               AS distance,
    (payload->>'moving_time')::INTEGER            AS moving_time,
    (payload->>'elapsed_time')::INTEGER           AS elapsed_time,
    (payload->>'total_elevation_gain')::NUMERIC   AS total_elevation_gain,
    (payload->>'calories')::NUMERIC               AS calories,
    (payload->>'average_heartrate')::NUMERIC      AS average_heartrate,
    payload->>'private_note'                      AS private_note
FROM {{ source('bronze', 'activity') }}
WHERE payload->>'sport_type' = 'Run'