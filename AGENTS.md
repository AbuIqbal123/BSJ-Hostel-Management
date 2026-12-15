# Begum Sultan Jahan Hall

- `backend/`: FastAPI service (`backend/openapi.yaml` is the HTTP contract; `docs/database/database.md` holds the hall data rules).
- `mobile/`: Expo Router app (`src/app/`).

To launch, drive and prove a change on a scratch DB, follow `.cursor/skills/verify-bsj-hostel-management/SKILL.md`.

Formal model: `backend/formal/Presence.tla` (presence vs outing at the gate; run `backend/formal/run-tlc.sh`, needs Java). Its invariant is property-tested in `backend/app/shared/tests/test_presence_property.py`. Change the model and the test together.

Checks:
- Backend (`cd backend`):
  - `export APP_SECRET_KEY="$(.venv/bin/python -c 'from app.shared.testing_env import signing_key_for_tests; print(signing_key_for_tests())')"`
  - `.venv/bin/ruff check . && .venv/bin/python scripts/check_docs.py && .venv/bin/pytest -q`
- Mobile (`cd mobile`):
  - `npx tsc --noEmit && npm run lint && npm test -- --watchAll=false`
