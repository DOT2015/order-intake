#!/bin/sh
# Print the daily report, using the prices in .env.
cd "$(dirname "$0")"
price() { grep "^$1=" .env | cut -d= -f2 | tr -d '\r'; }
docker compose exec -T db psql -U orders -v price_in="$(price PRICE_IN)" \
    -v price_out="$(price PRICE_OUT)" < metrics.sql
