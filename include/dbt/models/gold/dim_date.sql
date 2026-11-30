-- One row per date that has a run
SELECT
    to_char(full_date, 'YYYYMMDD')::INTEGER   AS date_id,
    full_date,
    EXTRACT(DAY FROM full_date)::INTEGER      AS day,
    -- ISO week (weeks start on Monday)
    EXTRACT(WEEK FROM full_date)::INTEGER     AS week,
    EXTRACT(MONTH FROM full_date)::INTEGER    AS month,
    EXTRACT(YEAR FROM full_date)::INTEGER     AS year
FROM (
    SELECT DISTINCT start_date_local::DATE AS full_date
    FROM {{ ref('activity') }}
) dates
