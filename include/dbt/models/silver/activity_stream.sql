SELECT
    s.activity_id,
    -- Convert the position to a zero-based index
    (st.n - 1)::INTEGER              AS sample_index,
    st.time::INTEGER                 AS time,
    st.distance::NUMERIC             AS distance,
    st.altitude::NUMERIC             AS altitude,
    st.velocity_smooth::NUMERIC      AS velocity_smooth,
    st.heartrate::INTEGER            AS heartrate,
    st.grade_smooth::NUMERIC         AS grade_smooth
FROM {{ source('bronze', 'activity_stream') }} s
-- Keep only runs: silver.activity already decides what a run is
JOIN {{ ref('activity') }} a USING (activity_id)
-- Explanation:
-- 1. jsonb_array_elements_text(): Takes a JSON array and converts its elements into individual rows
-- 2. ROWS FROM (...): Expands all six arrays together. It combines their values by position
--                     First row: first element of every array
-- WITH ORDINALITY: Adds an extra column called n (count position of each element starting at 1)
CROSS JOIN LATERAL ROWS FROM (
    jsonb_array_elements_text(s.payload->'time'->'data'),
    jsonb_array_elements_text(s.payload->'distance'->'data'),
    jsonb_array_elements_text(s.payload->'altitude'->'data'),
    jsonb_array_elements_text(s.payload->'velocity_smooth'->'data'),
    jsonb_array_elements_text(s.payload->'heartrate'->'data'),
    jsonb_array_elements_text(s.payload->'grade_smooth'->'data')
) WITH ORDINALITY AS st(time, distance, altitude, velocity_smooth, heartrate, grade_smooth, n)