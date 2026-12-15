# Begum Sultan Jahan Hall

Movement for one hall: who is inside, who is out, who is late, and who is still waiting on a decision.

Residents, gate staff, wardens, and the provost use the Expo app in `mobile/`. The hall API is FastAPI in `backend/`, under `/api/v1`. A laptop serves it at `http://localhost:8000`. Hosted dev phone builds call `https://bsj-hostel-api-dev.fly.dev`.

Work lands on `dev`. `main` is production and accepts pull requests only.

## How it fits together

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'fontFamily': 'ui-sans-serif, sans-serif', 'lineColor': '#1F4D3A', 'textColor': '#14261F'}}}%%
flowchart TB
  resident["Resident"]
  gate["Gate"]
  warden["Warden"]
  provost["Provost"]
  phone["Phone app"]
  browser["Browser"]
  api["Hall API"]
  records[("Hall records")]
  sms["Guardian notices"]
  push["Expo push"]

  resident --> phone
  gate --> phone
  warden --> phone
  provost --> phone
  provost --> browser
  phone -->|"sign-in, home, outings, permissions, guests, hall pass, history, inbox, scan, register, guest payments, hall office"| api
  browser -->|"Swagger, register, gate, hall office"| api
  api -->|"Turso when hosted, SQLite file on a laptop, receipt bytes included"| records
  api -->|"mock driver, no phone network"| sms
  api -->|"after the record is saved"| push
  push -->|"production driver only"| phone

  classDef person fill:#1F4D3A,stroke:#16382B,color:#FFFFFF
  classDef client fill:#FFFFFF,stroke:#1F4D3A,color:#14261F
  classDef core fill:#E5F0EA,stroke:#1F4D3A,color:#14261F
  classDef store fill:#F0E6C9,stroke:#A68438,color:#14261F
  class resident,gate,warden,provost person
  class phone,browser client
  class api core
  class records,sms,push store
```

The same data model is applied at startup. Hosted hall records live in Turso. A laptop and the checks use `backend/data/hostel.db`.

## Who opens what

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'fontFamily': 'ui-sans-serif, sans-serif', 'lineColor': '#1F4D3A'}}}%%
flowchart LR
  resident["Resident"] --> own["Own home, outing, permission, guest stay, hall pass, history, inbox"]
  gate["Gate"] --> night["Scan, guest arrival and departure, recent activity"]
  warden["Warden"] --> desk["Register, late list, requests"]
  provost["Provost"] --> office["The warden's desk, plus people, rooms, settings, audit, export"]

  classDef person fill:#1F4D3A,stroke:#16382B,color:#FFFFFF
  classDef work fill:#FFFFFF,stroke:#1F4D3A,color:#14261F
  class resident,gate,warden,provost person
  class own,night,desk,office work
```

| | Resident | Gate | Warden | Provost |
|---|---|---|---|---|
| Own outing, permission, guest stay, hall pass | Yes | | | |
| Scan a hall pass, record a guest in or out | | Yes | Yes | Yes |
| Register, late list, see requests, mark a guest paid | | | Yes | Yes |
| Approve or reject requests | | | | Yes |
| People, rooms, settings, audit, SMS log, register export | | | | Yes |

A resident can delete her own account. Parents have no login. Guests have no pass of their own.

## One outing

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'fontFamily': 'ui-sans-serif, sans-serif', 'lineColor': '#1F4D3A'}}}%%
flowchart LR
  plan["Ordinary plan, or an approved late-night or home-going permission"]
  qr["Hall pass QR opens in the lead window"]
  exit["Gate scans the exit"]
  back["Gate scans the return"]
  late["Past grace: late on the register, guardian notice, push"]

  plan --> qr --> exit --> back
  exit --> late --> back

  classDef step fill:#FFFFFF,stroke:#1F4D3A,color:#14261F
  classDef warn fill:#F6EBE3,stroke:#8C4A24,color:#14261F
  class plan,qr,exit,back step
  class late warn
```

The hall pass and the gate use one rule for which outing she can use now. An ordinary exit is refused until 30 minutes before it starts. A permission uses its own lead. An approved permission that overlaps another is refused. Back-to-back is allowed.

## A guest stay

```mermaid
%%{init: {'theme': 'base', 'themeVariables': {'fontFamily': 'ui-sans-serif, sans-serif', 'lineColor': '#1F4D3A'}}}%%
flowchart LR
  ask["Resident asks"]
  decide["Provost decides"]
  paid["Mark paid, receipt optional"]
  arrive["Gate records arrival"]
  leave["Gate records departure"]

  ask --> decide --> arrive --> leave
  decide --> paid

  classDef step fill:#FFFFFF,stroke:#1F4D3A,color:#14261F
  class ask,decide,paid,arrive,leave step
```

Payment is a mark on the stay, not a card charge. A receipt is optional bytes kept with the hall records. The client never sees a file path.

## Run it

From `backend/`, with Python 3.11 or newer:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Set `APP_SECRET_KEY` to at least 32 bytes. Keep `SMS_DRIVER=mock` unless `ENVIRONMENT` is `production`. Production refuses to start while `SMS_DRIVER` is mock. Leave `ONBOARD_ENABLED=true` while residents sign themselves up. Set it to false at launch so a new resident is asked to go to the hall office, and no new resident account can be created while it is off.

| | |
|---|---|
| Swagger | http://localhost:8000/docs |
| Health | http://localhost:8000/health |
| Ready | http://localhost:8000/ready |

### Local development

Seed local accounts from `backend/` with `.venv/bin/python -m app.dev_seed`. It runs only in development and refuses Render. Passwords come from `BSJ_SEED_PASSWORD` or a per-role `BSJ_SEED_PASSWORD_*` value, in the shell or in `backend/.env`. A missing one is generated and printed once. A password from settings is not printed. An account that already exists is left as it is. `--reset-passwords` sets the seed accounts again. Room B-204 is created for the sample resident. Passwords that once appeared in this repository are burned. Do not reuse them.

Create the first provost, from `backend/`, with `.venv/bin/python -m scripts.create_provost --username provost --full-name "Hall Provost"`. The password is typed at a hidden prompt and typed again. Do not pass it as an argument. A second run leaves the existing provost password unchanged. A laptop writes the local file. To write the hosted hall, run it where the process is hosted (`FLY_APP_NAME` or `RENDER=true`) and the Turso URL and token are already in the environment.

On a laptop, `.venv/bin/python -m scripts.create_provost --dev-defaults` creates the test provost `provost123`. Its password comes from `BSJ_SEED_PASSWORD_PROVOST` or `BSJ_SEED_PASSWORD` (not printed); when neither is set, a strong password is generated and printed once. The command refuses when `ENVIRONMENT` is `production` or when the database is a Turso URL (hosted process). It does not change a provost that already exists. The hidden prompt is still how a real account is created.

No password is written out in this repository, tests included. Backend tests use `role_credential()` or `fixture_password()` (`backend/app/shared/testing_env.py`); mobile tests use `testPassword()` (`mobile/src/testing/credentials.ts`). The secret scan (`.gitleaks.toml`, rule `written-out-password`) fails on a quoted password value of six or more characters. Mobile lint (`hall/no-banned-typography`) fails on all-caps UI text.

Checks, lint, and the docs guard, from `backend/`: `.venv/bin/pytest`, `.venv/bin/ruff check .`, and `.venv/bin/python scripts/check_docs.py`. A push to `dev`, and a pull request, runs all three on GitHub, plus the phone typecheck, lint, tests, and `expo-doctor`, and a secret scan.

Phone, from `mobile/`: `npx expo start`. Set `EXPO_PUBLIC_API_URL` when the phone should not use the default host. The Sentry DSN comes from `EXPO_PUBLIC_SENTRY_DSN` in the `preview`, `testflight` and `production` env in `mobile/eas.json`. Set it in `mobile/.env` to test locally.

## Read next

| Document | What it is |
|---|---|
| [`backend/openapi.yaml`](backend/openapi.yaml) | HTTP contract served at `/docs` |
| [`docs/database/database.md`](docs/database/database.md) | What the hall keeps, and the rules |
| [`docs/load.md`](docs/load.md) | Optional Locust load tests |
| [`e2e/README.md`](e2e/README.md) | iOS end-to-end tests |
| [`reference/hall-rules.md`](reference/hall-rules.md) | Printed hall notices |
| [`AGENTS.md`](AGENTS.md) | Build and check commands |

Swagger serves `backend/openapi.yaml`. A route must be in that file before it is registered.

## Left out of this version

Emergency alerts. A live SMS provider. A payment gateway. Parent accounts. Docker.
