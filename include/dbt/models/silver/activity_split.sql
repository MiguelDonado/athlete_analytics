SELECT
    b.activity_id,
    (split->>'split')::INTEGER                           AS split,
    (split->>'distance')::NUMERIC                        AS distance,
    (split->>'elapsed_time')::INTEGER                    AS elapsed_time,
    (split->>'average_speed')::NUMERIC                   AS average_speed,
    (split->>'average_grade_adjusted_speed')::NUMERIC    AS average_grade_adjusted_speed,
    (split->>'average_heartrate')::NUMERIC               AS average_heartrate,
    (split->>'elevation_difference')::NUMERIC            AS elevation_difference
FROM {{ source('bronze', 'activity') }} b
-- Keep only runs: silver.activity already decides what a run is
JOIN {{ ref('activity') }} a USING (activity_id)
-- One row per element of the splits_metric array (one per km)
CROSS JOIN LATERAL jsonb_array_elements(b.payload->'splits_metric') AS split