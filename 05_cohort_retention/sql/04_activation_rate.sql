-- One flag per user-week, irrespective of how many apps were downloaded.
-- Convention for this example: NULL channel or download_status does not qualify.
-- Channel matching is case-insensitive, same as visit channels.
SELECT c.week_start, c.user_id,
       MAX(CASE WHEN d.user_id IS NOT NULL THEN 1 ELSE 0 END) AS activated
FROM segmented_cohort c
LEFT JOIN events d ON d.user_id = c.user_id AND d.event_date = c.first_date
                  AND d.event_type = 'download'
                  AND LOWER(d.channel) <> 'excluded_surface'
                  AND d.download_status NOT IN ('RETRY_USER', 'RETRY_SYSTEM')
GROUP BY c.week_start, c.user_id;
