-- Daily report. Times are US Eastern. Prices are dollars per million tokens.
SELECT (created_at AT TIME ZONE 'America/New_York')::date AS day, model,
       count(*) AS orders,
       round(100.0 * count(*) FILTER (WHERE issues <> '[]') / count(*), 1) AS pct_flagged,
       round(percentile_cont(0.95) WITHIN GROUP (ORDER BY latency_ms)) AS p95_ms,
       round((sum(input_tokens) * :price_in + sum(output_tokens) * :price_out) / 1000000, 5)
           AS cost_usd
FROM orders GROUP BY 1, 2 ORDER BY 1 DESC, 2;
