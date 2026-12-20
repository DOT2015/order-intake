SELECT created_at::date AS day, count(*) AS orders,
       round(100.0 * count(*) FILTER (WHERE issues <> '[]') / count(*), 1) AS pct_flagged,
       percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms) AS p95_ms,
       sum(input_tokens) AS tokens_in, sum(output_tokens) AS tokens_out
FROM orders GROUP BY 1 ORDER BY 1 DESC;
