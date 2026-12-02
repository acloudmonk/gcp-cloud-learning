SELECT
  event_date,
  SUM(units) AS total_units
FROM events
GROUP BY event_date
ORDER BY event_date;
