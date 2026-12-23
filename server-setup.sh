#!/bin/bash
# Create .env on the server. Secrets are typed here and never shown.
set -eu
cd "$(dirname "$0")"
umask 077
if [ -e .env ]; then
    echo "Stopped: .env already exists, and replacing it would lock you out of the database."
    exit 1
fi

read -rp "Web address (for example orders.example.com): " DOMAIN
read -rp "Login name for the review screen: " LOGIN_USER
read -rsp "Login password, at least 16 characters: " PASSWORD; echo
read -rsp "Same password again: " AGAIN; echo
[ "$PASSWORD" = "$AGAIN" ] || { echo "Stopped: the passwords do not match."; exit 1; }
[ "${#PASSWORD}" -ge 16 ] || { echo "Stopped: the password is too short."; exit 1; }
read -rsp "Claude key: " CLAUDE; echo
CLAUDE="${CLAUDE//[[:space:]]/}"
[ "$(grep -o 'sk-ant' <<< "$CLAUDE" | wc -l)" = 1 ] || { echo "Stopped: paste one Claude key, once."; exit 1; }

echo "Preparing the login..."
HASH=$(printf '%s\n' "$PASSWORD" | docker run --rm -i caddy:2 caddy hash-password | tr -d '\r')
[[ "$HASH" == '$2'* ]] || { echo "Stopped: could not prepare the login."; exit 1; }
DB=$(openssl rand -hex 24)

cat > .env <<END
COMPOSE_PROFILES=live
DOMAIN=$DOMAIN
LOGIN_USER=$LOGIN_USER
LOGIN_HASH='$HASH'
POSTGRES_PASSWORD=$DB
DATABASE_URL=postgresql://orders:$DB@localhost:5433/orders
ANTHROPIC_API_KEY=$CLAUDE
MODEL=claude-haiku-5-5
EXTRACTOR=llm
API_KEY=$(openssl rand -hex 24)
API_URL=http://localhost:8000
PRICE_IN=0.10
PRICE_OUT=0.50
END
echo "Saved .env with $(grep -c = .env) settings."
