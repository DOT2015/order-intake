#!/bin/sh
# Delete every order so the demo starts empty. Saves a backup first.
set -eu
cd "$(dirname "$0")"
run() { docker compose exec -T db psql -X -q -v ON_ERROR_STOP=1 -U orders "$@" < /dev/null; }

echo "Orders now: $(run -At -c 'SELECT count(*) FROM orders')"
printf 'This deletes all of them. Type DELETE to continue: '
read -r answer
[ "$answer" = "DELETE" ] || { echo "Stopped. Nothing was deleted."; exit 1; }

mkdir -p backups
file="backups/before-reset-$(date +%F-%H%M%S).sql"
docker compose exec -T db pg_dump -U orders orders < /dev/null > "$file"
tail -n 10 "$file" | grep -q "database dump complete" || { echo "Stopped: the backup is not complete."; exit 1; }
echo "Saved $file"

run -c "TRUNCATE orders, order_items RESTART IDENTITY"
run -At -F ': ' -c "SELECT 'orders', count(*) FROM orders UNION ALL
    SELECT 'order_items', count(*) FROM order_items UNION ALL
    SELECT 'customers', count(*) FROM customers UNION ALL
    SELECT 'products', count(*) FROM products"
