-- Unit conversions for gold.
-- Silver keeps Strava's units (metres, seconds, m/s), gold converts them here.
-- Gold stores numbers only, display formatting ('4:35') is done in the R app.

-- Metres -> kilometres, 2 decimals
{% macro m_to_km(col) -%}
    ROUND(({{ col }}) / 1000, 2)
{%- endmacro %}

-- Speed (m/s) -> pace in seconds per km (275 = 4:35 min/km)
-- Speed 0 (stopped) has no pace (1000 / 0 is infinite), so NULLIF makes it NULL.
-- Why NULL and not a big value (e.g. 900 s/km = 15:00 min/km):
-- - An arbitrary value would be treated as a real measurement. Aggregations
--   would count it (AVG() and R's mean(na.rm = TRUE) skip NULLs, but not 900),
--   pulling averages up.
-- - Charts would show a spike at every stop. With NULL the line just has a gap,
--   which is what happened.
{% macro speed_to_pace_s(col) -%}
    ROUND(1000 / NULLIF({{ col }}, 0))::INTEGER
{%- endmacro %}
