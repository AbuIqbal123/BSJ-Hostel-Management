---
name: verify-bsj-hostel-management
description: >-
  Launch, drive and prove changes to the BSJ hall system
  (AbuIqbal123/BSJ-Hostel-Management: FastAPI/SQLite API in backend/, Expo
  resident and staff app in mobile/) on a scratch database. Use when checking
  a fix, PR or audit finding.
---
# Verify BSJ-Hostel-Management

Surfaces: the hall HTTP API under `/api/v1` (residents, gate, warden and office, provost) and the Expo phone app (resident tabs, and a staff app at `/staff` for gate, warden and provost). The office is API-only.

## Sync
Verify in a clean checkout of the ref you mean, not one a fix branch is using: `git fetch origin +refs/heads/dev:refs/remotes/origin/dev && git checkout --detach origin/dev`, or for a PR `git fetch origin pull/<n>/head && git checkout --detach FETCH_HEAD`. Name the SHA in your report.

## Launch (API)
From the repo root:
```sh
V="${TMPDIR:-/tmp}/bsj-verify"; mkdir -p "$V"
[ -x "$V/venv/bin/python" ] || python3 -m venv "$V/venv"
"$V/venv/bin/pip" install -q -r backend/requirements.txt
[ -s "$V/key" ] || (head -c 48 /dev/urandom | base64 > "$V/key"; chmod 600 "$V/key")
export ENVIRONMENT=development SMS_DRIVER=mock DATABASE_PATH="$V/hostel.db" APP_SECRET_KEY="$(cat "$V/key")"
cd backend
[ -s "$V/seed-accounts.txt" ] || ("$V/venv/bin/python" -m app.dev_seed > "$V/seed-accounts.txt"; chmod 600 "$V/seed-accounts.txt")   # generated passwords; never paste them
setsid "$V/venv/bin/uvicorn" app.main:app --port 8010 >"$V/server.log" 2>&1 & echo $! >"$V/pid"
```
Configure with env vars only: do not create `backend/.env` or use `backend/data/hostel.db`. Ready when `curl -sf localhost:8010/health` answers. Port 8010 avoids a developer's 8000. Seeded accounts: resident `24-GLLB-118`, `gate.fatima`, `gate.suspended`, `warden.sara`, `provost.halima`.

## Doctor
```sh
kill -0 "$(cat "$V/pid")" && curl -s -o /dev/null -w '%{http_code} ' localhost:8010/health && curl -s -o /dev/null -w '%{http_code}\n' localhost:8010/ready && git log -1 --oneline
```
Expect `200 200` and the SHA you mean to verify.

## Drive
- **Checks:** the commands in `AGENTS.md` (ruff, `scripts/check_docs.py`, pytest, mobile tsc, lint and jest). Run pytest without `DATABASE_PATH` and `APP_SECRET_KEY` from the launch, so tests use their own env.
- **Role smoke:** `BSJ_PASS_FILE="$V/seed-accounts.txt" .cursor/skills/verify-bsj-hostel-management/scripts/smoke.sh` prints one PASS or FAIL line per check across auth, role gates, resident, gate, register, the permissions queue and the office. It writes to the scratch DB only. Expect `0 fail`; on a failure read the saved body in `$BSJ_OUT`.
- **API as a real user:** `.cursor/skills/verify-bsj-hostel-management/scripts/api.sh <username> <METHOD> <path> [json]` signs in through `/api/v1/auth/login`, caches the token (mode 600), prints `<status> <method> <path>` and the body, and saves the body to `$BSJ_OUT`. Example: `api.sh 24-GLLB-118 GET /api/v1/me/home` returns 200; `api.sh 24-GLLB-118 GET /api/v1/gate/occupancy` returns 403. Delete the token folder after a restart or key change.
- **Contract:** `/docs` and `/openapi.json` are served from `backend/openapi.yaml`; every route there must exist or startup fails.
- **Gate presence:** `backend/formal/Presence.tla` models presence against outing status; `backend/app/shared/tests/test_presence_property.py` checks the presence writer on the real code (run TLC with `backend/formal/run-tlc.sh`, needs Java).
- **Mobile:** signed-in screens need Expo Go or a simulator (`e2e/README.md`); `expo-secure-store` has no web implementation, so sign-in cannot run on web. Prove data paths with `api.sh`.

## Evidence
API bodies in `$BSJ_OUT` plus test output. For a mutation, follow the write with a second read through another role, such as a resident POST, then a warden GET of the list and a provost `GET /api/v1/admin/audit`. A PR description is not proof of wiring: drive the path. Never paste passwords, tokens or `APP_SECRET_KEY`.

## Cleanup
`kill -- -"$(cat "$V/pid")"` stops only what you started. For a fresh hall, delete `$V/hostel.db*`, `$V/seed-accounts.txt` and the token folder. `git status` must be clean.
