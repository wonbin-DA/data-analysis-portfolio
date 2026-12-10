-- User-level binary flags; users with no return remain in the denominator.
WITH visits AS (
    SELECT DISTINCT user_id, event_date
    FROM events
    WHERE user_id IS NOT NULL AND event_type = 'impression'
      AND LOWER(channel) IN ('home', 'category_a', 'category_b')
)
SELECT c.week_start, c.user_id,
       MAX(CASE WHEN v.event_date BETWEEN date_add('day', 1, c.first_date)
                                      AND date_add('day', 7, c.first_date) THEN 1 ELSE 0 END) AS range1,
       MAX(CASE WHEN v.event_date BETWEEN date_add('day', 8, c.first_date)
                                      AND date_add('day', 14, c.first_date) THEN 1 ELSE 0 END) AS range2,
       MAX(CASE WHEN v.event_date BETWEEN date_add('day', 15, c.first_date)
                                      AND date_add('day', 21, c.first_date) THEN 1 ELSE 0 END) AS range3
FROM segmented_cohort c
LEFT JOIN visits v ON v.user_id = c.user_id
                  AND v.event_date BETWEEN date_add('day', 1, c.first_date)
                                       AND date_add('day', 21, c.first_date)
GROUP BY c.week_start, c.user_id;
