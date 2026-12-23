#!/bin/sh
# Save the n8n workflow in the project, without addresses, credentials or test emails.
set -e
cd "$(dirname "$0")/.."
trap 'rm -f /tmp/n8n-workflows.json' EXIT
docker compose exec -T n8n n8n export:workflow --all --output=/tmp/workflows.json \
    < /dev/null > /dev/null 2>&1
docker compose exec -T n8n cat /tmp/workflows.json < /dev/null > /tmp/n8n-workflows.json
python3 - <<'PY'
import json, re

OUT = "n8n/order-intake.json"
SAFE = {"orders@example.com", "reviewer@example.com"}
SECRETS = ("API_KEY", "ANTHROPIC_API_KEY", "POSTGRES_PASSWORD")

workflows = json.load(open("/tmp/n8n-workflows.json"))
found = [w for w in workflows
         if any(n["type"].endswith("emailReadImap") for n in w["nodes"])]
if len(found) != 1:
    raise SystemExit(f"Not saved: found {len(found)} email workflows")

# Copy only what is needed to rebuild it. Pinned data, owner and history stay out.
w = found[0]
nodes = []
for n in w["nodes"]:
    n = {k: v for k, v in n.items() if k != "webhookId"}
    if "credentials" in n:
        n["credentials"] = {kind: {"id": "", "name": kind} for kind in n["credentials"]}
    if n["type"].endswith("emailSend"):
        n["parameters"]["fromEmail"] = "orders@example.com"
        n["parameters"]["toEmail"] = "reviewer@example.com"
    nodes.append(n)
text = json.dumps({"name": "Order intake", "nodes": nodes,
                   "connections": w["connections"], "settings": w.get("settings", {})}, indent=2)

env = dict(line.strip().split("=", 1) for line in open(".env") if "=" in line)
leaks = [name for name in SECRETS if len(env.get(name, "")) >= 8 and env[name] in text]
if "sk-ant" in text:
    leaks.append("a Claude key")
if set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", text)) - SAFE:
    leaks.append("a real email address")
if leaks:
    raise SystemExit("Not saved. Found inside: " + ", ".join(leaks))

open(OUT, "w").write(text + "\n")
print(f"Saved {len(nodes)} nodes. No keys, passwords or real addresses found.")
PY
