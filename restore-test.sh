#!/bin/sh
# Restore the newest backup into a practice database and compare it with the live one.
set -eu
cd "$(dirname "$0")"
file=$(ls backups/orders-*.sql | tail -1)
work=$(mktemp -d)

run() { docker compose exec -T db psql -X -q -v ON_ERROR_STOP=1 -U orders "$@"; }
clean_up() {
    run -d orders -c "DROP DATABASE IF EXISTS restore_test" < /dev/null 2> /dev/null
    rm -rf "$work"
}
trap clean_up EXIT

# One line per table: its name, its row count, and a fingerprint of everything in it.
fingerprint() {
    for table in customers products orders order_items; do
        run -d "$1" -At -F ' ' -c "SELECT '$table', count(*),
            md5(coalesce(string_agg(t::text, '|' ORDER BY id), '')) FROM $table t" < /dev/null
    done
}

echo "Restoring $file into restore_test"
run -d orders -c "DROP DATABASE IF EXISTS restore_test" < /dev/null 2> /dev/null
run -d orders -c "CREATE DATABASE restore_test" < /dev/null
run -d restore_test < "$file" > /dev/null

fingerprint orders > "$work/live"
fingerprint restore_test > "$work/restored"
echo "Live database:"; cat "$work/live"
echo "Restored copy:"; cat "$work/restored"
if cmp -s "$work/live" "$work/restored"; then
    echo "PASS: the restored copy matches the live database"
else
    echo "FAIL: the restored copy is different"
    exit 1
fi
