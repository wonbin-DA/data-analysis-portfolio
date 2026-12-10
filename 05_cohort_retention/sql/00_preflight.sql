-- Run before 01-06. Continue only when this query returns zero rows.
-- Limitation: MIN/MAX of event_date show the date RANGE only. They cannot prove that
-- every day, channel or event type in between was logged completely.
WITH weeks AS (
    SELECT week_start, LAG(week_start) OVER (ORDER BY week_start) AS prev_start
    FROM analysis_weeks
    WHERE week_start IS NOT NULL
), bounds AS (
    SELECT MIN(event_date) AS min_date, MAX(event_date) AS max_date FROM events
)
SELECT 'no_analysis_week' AS issue, CAST(NULL AS DATE) AS week_start
FROM (SELECT COUNT(*) AS n FROM analysis_weeks) t
WHERE t.n = 0
UNION ALL
SELECT 'null_week_start', week_start FROM analysis_weeks WHERE week_start IS NULL
UNION ALL
SELECT 'duplicate_or_gap_week', week_start FROM weeks
WHERE prev_start IS NOT NULL AND date_diff('day', prev_start, week_start) <> 7
UNION ALL
SELECT 'missing_content_mapping', a.week_start FROM analysis_weeks a
WHERE a.week_start IS NOT NULL
  AND NOT EXISTS (
      SELECT 1 FROM onboarding_contents o
      WHERE o.week_start = a.week_start AND o.content_id IS NOT NULL
  )
UNION ALL
SELECT 'insufficient_history', a.week_start FROM analysis_weeks a CROSS JOIN bounds b
WHERE a.week_start IS NOT NULL
  AND (b.min_date IS NULL OR b.min_date > date_add('day', -84, a.week_start))
UNION ALL
SELECT 'insufficient_followup', a.week_start FROM analysis_weeks a CROSS JOIN bounds b
WHERE a.week_start IS NOT NULL
  AND (b.max_date IS NULL OR b.max_date < date_add('day', 27, a.week_start));
