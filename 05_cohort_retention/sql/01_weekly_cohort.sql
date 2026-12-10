-- New, independent demonstration. One row per (week_start, user_id).
-- Dates are DATE in Athena; ISO-8601 strings in the SQLite test harness.
-- All input weeks must have complete 84-day history and D21 follow-up.
WITH visits AS (
    SELECT DISTINCT user_id, event_date
    FROM events
    WHERE user_id IS NOT NULL
      AND event_type = 'impression'
      AND LOWER(channel) IN ('home', 'category_a', 'category_b')
), per_user AS (
    SELECT w.week_start, v.user_id,
           MAX(CASE WHEN v.event_date < w.week_start THEN 1 ELSE 0 END) AS had_prior_visit,
           MIN(CASE WHEN v.event_date >= w.week_start THEN v.event_date END) AS first_date
    FROM analysis_weeks w
    JOIN visits v ON v.event_date BETWEEN date_add('day', -84, w.week_start)
                                     AND date_add('day', 6, w.week_start)
    GROUP BY w.week_start, v.user_id
)
SELECT week_start, user_id, first_date
FROM per_user
WHERE had_prior_visit = 0 AND first_date IS NOT NULL;
