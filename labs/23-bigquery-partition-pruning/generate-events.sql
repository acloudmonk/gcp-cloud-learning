SELECT
  event_date,
  MOD(sample_id, 5) + 1 AS units
FROM UNNEST(GENERATE_DATE_ARRAY(DATE_SUB(@lab_date, INTERVAL 29 DAY), @lab_date)) AS event_date
CROSS JOIN UNNEST(GENERATE_ARRAY(1, 1000)) AS sample_id;
