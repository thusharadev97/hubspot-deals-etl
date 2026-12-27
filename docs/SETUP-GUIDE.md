# Setup Guide

Prereqs: Ubuntu 22.04+ or WSL2, Docker Engine 24+ with Compose,
HubSpot Service Key with crm.objects.deals.read scope.

1. Clone repo, cd into it
2. cp .env.example .env — edit HUBSPOT_ACCESS_TOKEN and
   POSTGRES_PASSWORD (keep DATABASE_URL in sync)
3. sudo usermod -aG docker "$USER"; log out; back in
4. docker compose up -d --build
5. curl http://localhost:5200/health  → 200
6. curl -X POST http://localhost:5200/sync  → 5 records

7. DB verify:
   docker compose exec -T db psql -U postgres -d hubspot_deals \
     -c "SELECT COUNT(*), SUM(CAST(amount AS DECIMAL)) FROM
         hubspot_deals_data.hubspot_deals;"
   Expected: 5, 145000

## Troubleshooting
- permission denied docker.sock → usermod + session refresh
  (WSL2: wsl --shutdown from PowerShell)
- /health 503 psycopg → fixed via postgresql+psycopg2:// in app.py
- /validate 401/403 → reissue Service Key with deals read scope
- \dt empty → use \dt hubspot_deals_data.*
