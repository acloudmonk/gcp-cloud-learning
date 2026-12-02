SELECT
  event_date,
  SUM(units) AS total_units
FROM events
WHERE event_date = @lab_date
GROUP BY event_date
ORDER BY event_date;
