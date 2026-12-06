# Test catalog

Document version: **1**

Status: 133 recorded tests. A resident can self-onboard at `POST /api/v1/auth/onboard` and sign in immediately. Signup sends the identity document with the account, and the two are created together, so a self-onboarded resident has her document from the start. A resident with no document on file finds `/api/v1/me` routes return 403 `identity_document_required`, except the upload and the metadata read. When she signs in without a stored identity document, Profile and Home tell her to upload her student ID and take her to the upload screen, instead of a retry that cannot work. A warden or the provost can store and download that file. While signup is on, the onboard form lists resident blocks A–D at `GET /api/v1/auth/onboard/options`, with active rooms that still have a free bed from the seeded inventory. While signup is off, that call returns 403 `onboard_closed` and does not list rooms. Startup creates the hall. Startup refuses a router route that `backend/openapi.yaml` does not list. A third-late guardian notice is recorded when a resident's late outings in the academic year reach three. No guardian notice is recorded on the first or second late, or on a late return. Shared clock helpers parse a UTC instant and the hall calendar date. Shared upload helpers recognize a JPEG, PNG, or PDF from its header, refuse an empty, truncated, unsupported, or oversized file, and strip a path from the display name. The signing key must be at least 32 bytes. Sign-in keeps a session. An access token whose `ver` claim is missing, malformed, or not the account's `token_version` is refused. Sign-in is limited per client address and per username, and refresh attempts are rate-limited. A missing account and a wrong password share that generic refusal. A development command adds local accounts. A laptop can create the local test provost, and that command refuses production and a Turso URL. Resident home reads the resident's own screen, including her planned future ordinary outings. She can change a planned ordinary outing until its show window opens. The destination list shows the active ordinary-outing choices, with Other last. A resident can plan an ordinary outing before the gate scan. She can read the outing that is still planned or outside. She can cancel that plan before the gate scan. A warden or the provost can read the register presence board: hall and block counts, the resident list with filters, one resident's record, and the late list. A resident can submit, list, read, change while pending, and cancel late-night and home-going permissions. A late-night return is the same hall day, or 12:00 AM the next hall day. A warden or the provost can read the permission queue and decide a pending request. The staff permission queue sorts by created_at (newest default) and accepts optional filters for block, permission_type, and created_at date range. A warden or the provost can read current and past late returns, read and mark read a staff inbox derived from requests and late outings, and search permissions and guest stays by name or room. A resident can read her own finished and unused history, one row per outing, permission, or guest stay, filtered by kind and by `on`, or by `from` and `to`, on the Asia/Kolkata hall calendar. A resident can read her hall-pass QR only inside the window of the outing she can use now (ordinary, late-night, or home-going). The gate scan and the hall pass use the same rule, the gate refuses an ordinary exit before 30 minutes ahead of its start, and the provost cannot approve a permission that overlaps another approved one. A resident can apply for, list, read, edit, and cancel her own guest stays, and list them as upcoming or past. Creating a stay does not tell roommates or staff until she stores the guest's identity document. A decision or a gate arrival without that file returns 409 `identity_document_required`. The host, a warden, or the provost can read that file. A roommate cannot. Reading a stay returns each recorded decision (role, actor, yes or no, when, and note) and whether the stay is still waiting on a roommate or the provost. Required roommates for a guest stay are the other active residents on the host's room, and none when she is alone. A recorded yes or no is kept. The stay stays waiting until every current roommate and the provost have approved. Either no rejects it, and a roommate's no leaves the staff decision empty. A warden or the provost can list guest stays by bucket (terminal cancelled/rejected omitted by default; `include_terminal=true` opts them back in), mark payment before arrival, and optionally upload payment evidence; a warden or the provost can decide a pending stay. When the host shares her room, that approval leaves the stay pending, records the hall-office yes with role `provost`, and does not tell the host the stay is approved; the staff queue keeps that stay and the review sheet shows the new decision. With no roommate, the provost's yes approves it and notifies the host. The same provost deciding again while the stay is still pending returns 409 `already_decided`. A provost no still rejects at once. A current roommate lists the pending stays awaiting her and records her yes or no. Her yes leaves the stay waiting until the provost has also approved, and that later yes approves it and tells the host. Her no rejects it, leaves the staff decision empty, and tells the host. Deciding again while it is still waiting returns 409 `already_decided`. A resident who is not a current roommate receives 403. Applying for a stay writes one inbox row for each current roommate and sends her one push whose body is the sentence and whose notification id is that row. Her yes or no tells the host and leaves a lasting line for both, in the inbox and on History. The provost's guest-stay decision line stays. Gate staff can scan a hall pass to record an exit or return, and read recent gate activity (resident lines use `resident_name` and `room_label`; guest lines use `guest_name`, `host_name`, and `host_room_label`). Gate staff can list expected and in-hall guests (optional `payment_status` filter, `limit`, `offset`, and `q`) and record guest arrival and departure (response includes `recorded_by` and `arrival_time`/`departure_time` equal to `recorded_at`, and does not include `guests_in_hall_count`). Gate staff can read guest dining occupancy counts for the gate home strip. The provost can read and update hall settings. The provost can read and update hall notification SMS templates. The provost can list, create, and update blocks. The provost can list, create, and update rooms. The provost can list, create, and update destinations. The provost can list, read, and update residents, and reissue a hall pass. The office cannot create a resident; self-signup is the only way in. The provost can list, create, and update staff accounts. The provost can reset a user password. The provost can read the audit log. The provost can read the SMS log. A third late notice in the academic year, an approved late-night or home-going permission, and the guest-approval digest record mock SMS. The digest is once per hall date. Fly cron is not enabled. The provost can export the register as CSV. A duplicate create returns its conflict message, not a 500, on plain SQLite and on Turso. Phone lists share one paging rule: a failed first page can be retried, a failed later page keeps the rows, and a retried page does not repeat them. A filtered list that does not fill the screen keeps loading until it can scroll or the list ends. Every route depends on the signed-in account except health, readiness, the docs pages, and sign-in, refresh, and onboard. A list skeleton waits 200ms and then stays at least 400ms, and an error shows its retry at once. Every list uses one page, with limit 1 to 500 and a default of 50. A failed call says she is offline when the phone has no connection and that the hall could not be reached otherwise. A refused hall-pass scan tells gate staff what to do next for that refusal, and a late return says to let her in, the late is recorded automatically, and not to turn her away.
Each test has an entry here and a file next to the business area it covers. Write the failing check for one behavior, see it fail, then make it pass. Update the entry in that same change. The entry names the test file. It does not copy every payload when the test already states them. A migration is not part of this loop unless the stored records change.

The rules that require this file are in `AGENTS.md` under Engineering rules.

## Entry format

Copy this block for each test and fill every field.

### `<id>` `<short name>`

| Field | Content |
|---|---|
| Test | Path of the test file. |
| Purpose | Why this test exists. Same role as an operation summary in Swagger. |
| Actor | Who performs the action: resident, gate, warden, provost, or a system job. |
| Preconditions | Records, clock, and settings that must already exist. |
| Action | The call or user step, including method, path, and payload. |
| Expected response | Status, the response fields that must match, and the stored state after the action. |
| Failure cases | Required before any isolated test. Each way this behavior can fail, and the expected error. For an E2E test, write "E2E; failure cases are covered by the expected response." |
| Artifact | Path of the verifiable, repeatable output written when the test passes. A later run must be able to check this file again. |

## Catalog

### `hall-created` Hall records exist after startup

| Field | Content |
|---|---|
| Test | `backend/tests/test_hall_created.py` |
| Purpose | Starting the service creates the hall in `docs/database/database.md`. `GET /health` still only reports that the process is up. |
| Actor | System job. Service startup. |
| Preconditions | The database file is absent. No people, permissions, outings, guest stays, guardian messages, or audit entries exist. Resident-block rooms are created by the hall migration. |
| Action | Start the service on that empty file. `GET /health` with no payload. Start the service a second time on the same file. `GET /health` again. |
| Expected response | Both calls return 200 and `{"status":"ok"}`. The body contains no hall data. The file then matches the artifact: schema version 1, one settings record (ordinary hours 6:00 AM–6:30 PM for both summer and winter seasons for now, from 1 April / 1 October, grace 30 minutes), five blocks with the published room counts, resident-block rooms A-1…A-50, B-1…B-58, C-1…C-42, and D-1…D-40 (Utility has no rooms), and the destinations in alphabetical order with Other as the only free-text choice. The other tables exist and are empty. The second start does not add another copy. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/tests/artifacts/hall-inventory.json` |

### `guardian-sms` Mock late and return notices

| Field | Content |
|---|---|
| Test | `backend/app/shared/tests/test_guardian_sms.py` |
| Purpose | A first late in the academic year records no guardian message, on the register read or on the return scan. A third late records exactly one third-late message, and the return adds no second text. The student is still told by her own late inbox row on every late. |
| Actor | Warden (register), then gate staff (return scan). A return with no register read is gate staff only. |
| Preconditions | Hall exists. One resident is outside past grace with no guardian messages yet. SMS driver is mock. |
| Action | `GET /api/v1/register/late` as warden. Then `POST /api/v1/gate/scans` with that resident's hall pass as gate. Separately, the same outside resident is returned by the gate with no register read first. Separately again, a resident with two earlier late outings this year is read on the late list and returned by the gate. Separately again, three residents outside past grace, on their first, second, and third late this year, are counted by one direct `consider_late_notices` call that records the SQL it runs. |
| Expected response | Late list succeeds. No `late_notice` row is written, and no `return_notice` row is written after the return scan. One `resident_late` inbox row is written for the outing. A return with no register read also writes no guardian message. On the third late this year, one `third_late` row is `sent` via `mock`, and the return scan leaves exactly that one guardian message. A second insert of the same notice leaves the outing `returned`, keeps one message, and writes one audit entry. The three-resident count sends exactly one message, to the resident on her third late, and runs exactly one `COUNT(*)` query for all three. |
| Failure cases | Isolated for the overlapping insert: the unique `(outing_id, notice_type)` index is hit after the return is marked, which two HTTP calls cannot freeze between the existence check and the insert. The second insert does not raise, and the return stays recorded. |
| Artifact | none |

### `internal-late-notices` Cron late notices and evidence retention

| Field | Content |
|---|---|
| Test | `backend/app/shared/tests/test_late_notices_internal.py` |
| Purpose | GitHub Actions can wake Fly every 10 minutes to record due late notices and delete aged guest evidence blobs without opening the register. |
| Actor | System job with `INTERNAL_CRON_TOKEN`. |
| Preconditions | Hall exists. `INTERNAL_CRON_TOKEN` is set for the HTTP check. A cancelled stay with identity and payment blobs older than the retention window for the purge check. |
| Action | `POST /api/v1/internal/late-notices` without a token, with Bearer, and with `X-Internal-Cron-Token`. Call `purge_guest_evidence_blobs` inside and after the retention window. |
| Expected response | Missing token is 401. Valid token is 200 with `late_notices` `ok` and purge counts. Blobs remain inside the window and are deleted after it; stay metadata stays. |
| Failure cases | Isolated: concurrent cron calls are covered by the same idempotent writers as register read. |
| Artifact | none |

### `observability` Error reporting seam without a DSN

| Field | Content |
|---|---|
| Test | `backend/app/shared/tests/test_observability.py` |
| Purpose | With no `SENTRY_DSN`, reporting an exception is quiet. `/health` and `/ready` are not sampled for traces. Pytest forces an empty DSN so the suite never opens the real project. |
| Actor | System job. |
| Preconditions | Settings load with an empty Sentry DSN (conftest clears it for every test). |
| Action | Call `report_exception` with a RuntimeError. Ask the traces sampler for `/health` and `/ready`. Call `init_observability` under pytest. |
| Expected response | `report_exception` returns without raising. Both probe paths sample at `0.0`. `init_observability` leaves Sentry uninitialized. |
| Failure cases | Isolated: a DSN that sends network traffic is not exercised here. |
| Artifact | none |

### `sentry-scrub` Sentry events drop request PII and secret pairs

| Field | Content |
|---|---|
| Test | `backend/app/shared/tests/test_sentry_scrub.py` |
| Purpose | before_send and before_breadcrumb strip request bodies, cookies, Authorization, query strings, and user fields, and redact key=value secrets in messages. |
| Actor | System job. |
| Preconditions | None. |
| Action | Scrub a message with token and password pairs. Scrub a message carrying an Authorization value with a Bearer, Basic, or token scheme. Scrub an event that carries user and request payloads. Scrub a breadcrumb with Authorization data. |
| Expected response | Secret pairs become `[redacted]`. An Authorization value is fully redacted, scheme word and token together, so no credential survives. User and request payloads are removed. Breadcrumb data that looks like a request is cleared. |
| Failure cases | Isolated: the live Sentry transport is not opened. |
| Artifact | none |

### `presence-moves` Resident presence uses one compare-and-set writer

| Field | Content |
|---|---|
| Test | `backend/app/shared/tests/test_presence.py` |
| Purpose | Gate exit/return and residency end move inside/outside through one writer, so a raw UPDATE cannot diverge. |
| Actor | System job. |
| Preconditions | Hall from migrate. One inside resident. |
| Action | Move inside→outside. Refuse an unknown target. Retry inside→outside after she is already outside. Confirm outside→outside. |
| Expected response | The first move returns the outside row. An unknown target raises PresenceRefused. A stale from-presence matches zero rows. Same-state confirm succeeds. |
| Failure cases | Isolated: HTTP gate paths are covered by gate scan tests. |
| Artifact | none |

### `main-import` Importing the API needs no secrets

| Field | Content |
|---|---|
| Test | `backend/tests/test_main_import.py` |
| Purpose | `import app.main` must not call `get_settings` at module load. Starting the process still refuses an empty `APP_SECRET_KEY`. |
| Actor | System / tooling. |
| Preconditions | `APP_SECRET_KEY` cleared in the environment. |
| Action | Reload `app.main`. Call `get_settings`. |
| Expected response | The module loads and exposes `app`. `get_settings` raises RuntimeError naming `APP_SECRET_KEY`. |
| Failure cases | Isolated: lifespan start with a missing key is the refusal. |
| Artifact | none |

### `reset-provost-password` Host CLI resets the provost password

| Field | Content |
|---|---|
| Test | `backend/scripts/tests/test_reset_provost_password.py` |
| Purpose | Operators on Fly SSH or a Render shell can reset the provost password without email. The password is never a CLI argument. |
| Actor | Operator on the host. |
| Preconditions | One active provost with a live session. |
| Action | Call `reset_provost_password` with a strong password. Try `--password` on the CLI helper. |
| Expected response | `token_version` rises by one, sessions are revoked, the new password matches, and `user.password_reset` is audited. A `--password` flag exits. |
| Failure cases | Isolated: the interactive prompt is not driven here. |
| Artifact | none |

### `ready` Database readiness beside health

| Field | Content |
|---|---|
| Test | `backend/tests/test_ready.py` |
| Purpose | `GET /ready` opens an existing hall database and returns `user_version`. `GET /health` stays shallow and does not create a database. |
| Actor | System job / operator. |
| Preconditions | The hall from startup exists on the test database file. A second path is missing, a third path is a directory, and a fourth path is a text file. |
| Action | `GET /health`. `GET /ready` on the migrated file, then on the missing path, the directory, and the text file. `GET /health` again after the missing path. |
| Expected response | Health returns 200 `{"status":"ok"}` with no hall data, including while the database path is missing, and that missing file is not created. `e2e_scratch` is absent unless `E2E_SCRATCH=1`, and then health is `{"status":"ok","e2e_scratch":true}`. Ready on the migrated file returns 200 with `status` `ready` and `user_version` matching the migrated schema. |
| Failure cases | A missing file, a directory, a file that is not a database, or a database timeout returns 503 `not_ready` and says the hall database could not be opened. The timeout text is not in the response. The missing file and its parent directory stay absent. The text file is left unchanged. |
| Artifact | none |

### `production-safety` Production docs and unsafe hosting

| Field | Content |
|---|---|
| Test | `backend/tests/test_production_safety.py` |
| Purpose | Production hides `/docs`, `/redoc`, and `/openapi.json` unless docs are turned on, and the process refuses to start with debug on, a wildcard CORS origin, a known or short signing key, mock SMS, a Turso URL without a token, a zero Turso timeout, a local database path on Render, a file URL, or `E2E_SCRATCH`. |
| Actor | System job. Service startup and a browser opening the contract pages. |
| Preconditions | The hall from startup exists for the docs check. Settings are switched to production with a non-default signing key. A separate check uses the test signing key, debug, a wildcard origin, Render, a database path, and a file URL. |
| Action | `GET /docs` in development, then the same call and `GET /redoc` and `GET /openapi.json` in production, then `GET /health`, then `GET /docs` with docs enabled. Load settings for each unsafe combination. Boot the app with `ENVIRONMENT=production` and, one at a time, a short signing key, `SMS_DRIVER=mock`, a Turso URL with no token, a wildcard CORS origin, and `E2E_SCRATCH=1`. Post one Turso request through the timeout wrapper. |
| Expected response | Development `/docs` is 200. Production docs paths are 404 `not_found` in the shared JSON shape, with the request id echoed, and `/health` stays 200. Turning docs on restores `/docs`. A zero timeout, debug, a wildcard, the test signing key, a short key, mock SMS, a Turso URL without a token, `DATABASE_PATH` on Render, a file URL, and `E2E_SCRATCH` each raise before the process serves traffic. A Turso post uses the configured timeout and turns a timeout into a protocol error. |
| Failure cases | E2E for the docs pages. The startup refusals are isolated because the process must not start. |
| Artifact | none |

### `hosted-database` Hosted hall database is Turso

| Field | Content |
|---|---|
| Test | `backend/tests/test_hosted_database.py` |
| Purpose | The hosted API keeps the hall database on Turso. A production process does not create or open a SQLite file. |
| Actor | System job. Service startup and `GET /ready`. |
| Preconditions | `ENVIRONMENT` is `production`. A database path is set for the refusal, then cleared for the Turso open. No Turso credentials are present until a check sets them. The Turso client is replaced so the check does not reach the network. |
| Action | On a hosted process (`RENDER=true` or `FLY_APP_NAME` set), open a connection with no Turso credentials, with a `file:` URL, and with a Turso URL and token. Start the service with startup skipped, then `GET /health` and `GET /ready` while Turso cannot be opened. With only `FLY_APP_NAME`, open Turso the same way. On a laptop, set Turso credentials and open a connection. Read the migration files. |
| Expected response | On a hosted process, missing credentials raise and name Turso. A file URL raises and names a database file. A Turso URL opens that URL with the token, turns foreign keys on, and does not set a journal mode. Fly with `FLY_APP_NAME` is hosted and opens Turso the same way. Ready returns 503 `not_ready` and says the hall database could not be opened. The database path is not created. Health still returns 200 `{"status":"ok"}`. A laptop with Turso credentials opens the SQLite file and does not call Turso. No migration file assigns `PRAGMA user_version`. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | none |

### `shared-clock` Hall clock helpers

| Field | Content |
|---|---|
| Test | `backend/app/shared/tests/test_clock.py` |
| Purpose | A UTC instant parses only as `YYYY-MM-DDTHH:MM:SSZ`. A request instant in any other form is refused with the API error. The hall date and the 12-hour hall time are that instant in Asia/Kolkata, the zone that `hall_settings` pins. |
| Actor | None. These are the shared clock helpers. |
| Preconditions | None. |
| Action | Parse `2026-09-30T13:00:00Z`. Parse `2026-09-30T13:00:00+00:00`. Read `2026-09-30T13:00:00Z`, `2026-09-30T13:00:00+00:00`, and `2026-9-30T13:00:00Z` as request instants for `departure_at`. Ask for the hall date of `2026-09-30T18:30:00Z`, and the hall time of `18:30Z` and `13:00Z`. |
| Expected response | The Z instant round-trips through `format_instant`. The offset form raises `ValueError`. The Z request instant is read. `18:30Z` is `2026-10-01` in Asia/Kolkata, at `12:00 AM`. `13:00Z` is `6:30 PM`. |
| Failure cases | The offset form raises `ValueError`. As a request instant, the offset form and the unpadded date are 422 `validation_error` "Use a UTC instant, such as 2026-09-30T13:00:00Z." on `departure_at`. |
| Artifact | none |

### `shared-upload` Shared file sniff and multipart cap

| Field | Content |
|---|---|
| Test | `backend/app/shared/documents/tests/test_uploads.py` |
| Purpose | A JPEG, PNG, or PDF is recognized from its header. An empty, truncated, unsupported, or oversized file is refused on the caller's field, with the caller's sentence. A path in the display name is stripped. Multipart reading returns one named file and stops once that file passes 2 MiB. A stored blob reads back as bytes, and a download is a private, uncached attachment. |
| Actor | None. These are the shared upload helpers. |
| Preconditions | None. No guest stay is stored. |
| Action | Sniff a JPEG, a PNG, a PDF, and a JPEG of exactly 2 MiB. Sniff empty bytes, a short JPEG prefix, a short PNG prefix, a short PDF prefix, `GIF89a`, and a JPEG longer than 2 MiB. Ask for the display name of a path, a Windows path, a name with a null, a blank name, a missing name, and a 300-character name. Read a multipart body whose file field is `document`, including a file of exactly 2 MiB, and ignore a part named `evidence`. Read text parts `kind` and `note` beside that file. Read a note with no file, and a body that is not multipart. Declare a `Content-Length` one byte above 2 MiB plus the multipart allowance, and one equal to that allowance. Stream a file over 2 MiB in 256 KiB chunks with no `Content-Length`. Read a stored blob given as a memoryview and as bytes, and build a PDF download named `identity-document-u1.pdf`. |
| Expected response | The three files are `image/jpeg`, `image/png`, and `application/pdf`, and their extensions are `jpg`, `png`, and `pdf`. A file of exactly 2 MiB is accepted. Empty and truncated files are 422 `validation_error` with the caller's empty or truncated sentence on field `document`. `GIF89a` is 415 `unsupported_media_type`. The oversized JPEG is 413 `payload_too_large` with the caller's size sentence on `document`. A path keeps only the last segment. A blank or missing name is `upload`. An explicit fallback is kept. The name is at most 255 characters. The multipart read returns that file's bytes and its filename, not the other part. Text parts beside the file are returned with it. The oversized `Content-Length` is 413 before the body is read. A declared length equal to the allowance still returns the file. The chunked oversized body is 413 and stops before the last chunk. Both blobs come back as the same bytes. The download keeps the bytes and type, with `Cache-Control: private, no-store` and `Content-Disposition: attachment; filename="identity-document-u1.pdf"`. |
| Failure cases | Empty, truncated, unsupported, and oversized bytes. A missing file part, a body that is not multipart, a `Content-Length` above the cap, and a chunked body over 2 MiB. |
| Artifact | none |

### `shared-turso-keepalive` One Turso connection per request

| Field | Content |
|---|---|
| Test | `backend/app/shared/tests/test_turso_keepalive.py` |
| Purpose | The statements of one request share one Turso connection, so a home load pays one TLS handshake instead of one per query. A failed request is never retried and the connection is dropped, so the caller sees the same ProtocolError the per-statement connection raised. |
| Actor | System job. The Turso transport patch in `app.shared.db`. |
| Preconditions | A local HTTP server counts the TCP connections it accepts. A Turso session points at that server with the timeout patch installed. |
| Action | Post twice on one session. Post once, then post with the server returning 500 `{"error": "boom"}`, then post again. Post with the server answering `Connection: close`, then post again. Post to a server that is no longer listening. |
| Expected response | Two posts use one accepted connection. The 500 raises `ProtocolError` with `HTTP status 500: boom`, the stream is reset, and the next post opens a second connection. After `Connection: close` the next post opens a second connection. A refused connection raises `ProtocolError` starting `request to <url> failed: ` and the stream is reset. |
| Failure cases | A second post opening a second connection; an HTTP error with a different message or a reused connection; a refused connection with a different message. |
| Artifact | none |

### `contract-guard` Startup refuses an undocumented router route

| Field | Content |
|---|---|
| Test | `backend/tests/test_contract_guard.py` |
| Purpose | Every route registered in `backend/app`, including routes on included routers, must be a path in `backend/openapi.yaml`. |
| Actor | System job. Service startup. |
| Preconditions | The contract is loaded with `/api/v1/auth/login` removed. The auth router still serves that path. |
| Action | Start the service. |
| Expected response | Startup raises and names `/api/v1/auth/login` as missing from `openapi.yaml`. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | none |

### `route-auth` Every route names who may call it

| Field | Content |
|---|---|
| Test | `backend/app/shared/auth/tests/test_route_auth.py` |
| Purpose | A route that forgets its auth dependency is refused by this check. Public routes are an explicit allowlist: health, readiness, the docs pages, sign-in, refresh, and onboard. |
| Actor | System job. |
| Preconditions | The app and its routers are imported. No request is sent. |
| Action | Walk every route. A route passes when `current_user` is in its dependency tree, or `digest_caller` is (the guest digest: provost session or `SMS_DIGEST_TOKEN`), or when its method and path are on the allowlist. |
| Expected response | No route is open, and every allowlist entry is a real route. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | none |

### `page-size` One page size for every list

| Field | Content |
|---|---|
| Test | `backend/tests/test_page_size.py` |
| Purpose | A route that sets its own `Query` upper bound on a page is refused. Every list reads `limit` and `offset` from the shared page dependency. |
| Actor | System job. |
| Preconditions | The backend tree is on disk. No request is sent. |
| Action | Read every Python file outside tests and outside `app/shared/page.py`. A line that contains both `Query(` and `le=` is a private cap. |
| Expected response | No such line. `limit` is 1 to 500 and defaults to 50. `offset` starts at 0. |
| Failure cases | Isolated: the check reads source. A second `Query(le=` on a list route would let that route drift from the shared page. |
| Artifact | none |

### `app-secret-length` Signing key length at startup

| Field | Content |
|---|---|
| Test | `backend/tests/test_secret_key.py` |
| Purpose | The process refuses to start when `APP_SECRET_KEY` is shorter than 32 bytes, so JWT HS256 does not warn or run with a weak key. |
| Actor | System job. Settings load. |
| Preconditions | `ENVIRONMENT` is development and `SMS_DRIVER` is mock. |
| Action | Load settings with a short key, then with a key of at least 32 bytes. |
| Expected response | The short key raises. The long key is accepted. |
| Failure cases | Isolated; short key is refused before the HTTP app starts. |
| Artifact | none |

### `auth-session` Sign in, refresh, sign out, and change password

| Field | Content |
|---|---|
| Test | `backend/app/shared/auth/tests/test_session.py` |
| Purpose | A hall-issued account can sign in, stay signed in, sign out, and change its own password. The password and the session secret are never stored. |
| Actor | Gate staff, then a resident. A suspended gate account is refused. |
| Preconditions | The hall from `hall-created` exists. The clock is frozen and moved only where a step below names a time. Three accounts exist, created at 2026-09-30T00:00:00Z. Fatima Khan is active gate staff, username `gate.fatima`, job title Gatekeeper. Aisha Khan is an active resident, username `24-GLLB-118`, room B-204, course B.A. LL.B. (Hons.), guardian Rashid Khan at +919876543210, presence inside. Noor Ali is suspended gate staff, username `gate.suspended`. No sessions or audit entries exist yet. |
| Action | At 00:01, `POST /api/v1/auth/login` with a wrong password, an unknown username, the suspended account's password, and a body that omits the password. Then sign in as `GATE.FATIMA`. `GET /api/v1/auth/me` with that access token, with no token, and with a token that is not a session. At 00:02, `POST /api/v1/auth/refresh` with the refresh token, then again with the token just replaced. At 00:03, sign in a second time. At 00:04, `POST /api/v1/auth/logout`. Repeat both refresh tokens. At 00:05, sign in again. `POST /api/v1/auth/change-password` with the wrong current password, with a new password shorter than 10 characters, with a new password of at least 10 characters that misses a character class, and then with the current password and a new password of at least 10 characters that includes an uppercase letter, a lowercase letter, a number, and a symbol. Sign in with the old password. At 00:07, sign in with the new password. At 00:08, sign in as `24-gllb-118` and `GET /api/v1/auth/me`. At 00:09, sign in as the gate account again. Move the clock to 00:25 and call `GET /api/v1/auth/me` with the 00:07 access token. Move the clock to 2026-10-30T00:09:01Z and refresh the 00:09 token. |
| Expected response | Wrong, unknown, and suspended sign-in return 401 `unauthenticated`. An unknown username and a known username with the wrong password both say username or password is wrong. The suspended attempt (correct password) says the account is suspended and to contact the Hall Office. A missing password returns 422 `validation_error` on `password`. A successful sign-in returns 200 with `token_type` `bearer`, `expires_in` 900, an access token, a refresh token, and the user summary. The username in the response is the stored spelling. `GET /api/v1/auth/me` returns the gate job title or the resident room, and the other profile is null. A missing, unknown, expired, rotated, or signed-out token returns 401 `unauthenticated` and says to sign in again. Refresh returns a new pair and the presented refresh token then fails. Logout returns 204 and both live refresh tokens then fail. The access token from before logout still opens `GET /api/v1/auth/me` until its 15 minutes pass. A wrong current password returns 401. A short new password returns 422 on `new_password` and says to use at least 10 characters. A new password missing an uppercase letter, a lowercase letter, a number, or a symbol returns 422 on `new_password` and says to include an uppercase letter, a lowercase letter, a number, and a symbol. A successful change returns 204, the old password then fails, the refresh token from before the change fails, and the access token from before the change fails on `GET /api/v1/auth/me`. The stored state matches the artifact: sessions and audit entries at the times above, no password and no session secret in the file, and the new password kept as Argon2id. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/shared/auth/tests/artifacts/auth-session.json` |

### `auth-token-version` An access token must carry the current token_version

| Field | Content |
|---|---|
| Test | `backend/app/shared/auth/tests/test_token_version.py` |
| Purpose | An access token is accepted only when its `ver` claim is an integer equal to the account's `token_version`, so a token from before that claim existed, or one with a forged version, is refused. |
| Actor | A resident. |
| Preconditions | The hall from `hall-created` exists, with the people from `admin-password-reset`. The clock is frozen. |
| Action | Sign in as Aisha Khan. Re-sign her access token with the hall signing key: unchanged, without `ver`, with `ver` as the string `"0"`, with `ver` as `true`, with `ver` 1, and without `iat`. Call `GET /api/v1/auth/me` with each. |
| Expected response | The unchanged token returns 200. Every other token returns 401 `unauthenticated`. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | none |

### `admin-password-reset-gate` Only the provost resets a gate account

| Field | Content |
|---|---|
| Test | `backend/app/shared/auth/tests/test_token_version.py` |
| Purpose | A warden cannot office-reset a gate account's password. The provost can, and the gate account's old access token and password then stop working. |
| Actor | Warden Sara Malik, provost Halima Begum, gate staff Fatima Khan. |
| Preconditions | The hall from `hall-created` exists, with the people from `admin-password-reset` and active gate staff Fatima Khan, username `gate.fatima`. The clock is frozen. |
| Action | Sign in as Fatima, Sara, and Halima. Sara posts a temporary password to `POST /api/v1/admin/users/{fatima_id}/password`. Fatima calls `GET /api/v1/auth/me`. Halima posts the same request. Fatima calls `GET /api/v1/auth/me` with her old access token, signs in with her old password, then with the temporary password. |
| Expected response | Sara's reset returns 403 `forbidden` and Fatima's token still returns 200. Halima's reset returns 204. Fatima's old access token and old password then return 401 `unauthenticated`. The temporary password signs in. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | none |

### `auth-refresh-overlap` One refresh secret under overlapping calls

| Field | Content |
|---|---|
| Test | `backend/app/shared/auth/tests/test_session.py` |
| Purpose | A refresh secret is spent once. Overlapping reuse yields one live session. |
| Actor | Gate staff. |
| Preconditions | The hall from `hall-created` exists. Fatima Khan can sign in. The clock is frozen. |
| Action | Sign in. Start eight overlapping `POST /api/v1/auth/refresh` calls with that refresh token. Then refresh again with the winning new secret. |
| Expected response | Exactly one overlapping response is 200; the others are 401 `unauthenticated`. Exactly one session for that user has `revoked_at` null. The later refresh with the winning secret returns 200 and leaves one live session. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | none |

### `auth-commit` A failed save is not told as success

| Field | Content |
|---|---|
| Test | `backend/app/shared/auth/tests/test_session.py` |
| Purpose | A write is committed before the success status is sent. If that commit fails, the caller does not get success and the session stays live. |
| Actor | Gate staff. |
| Preconditions | The hall from `hall-created` exists. Fatima Khan can sign in. The commit for the logout request fails. |
| Action | Sign in as `gate.fatima`. `POST /api/v1/auth/logout` while the commit fails. |
| Expected response | Logout returns 500 and does not say she is signed out. Her session is still live. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | none |

### `auth-delete-account` A resident deletes her account

| Field | Content |
|---|---|
| Test | `backend/app/residents/tests/test_delete_account.py` |
| Purpose | A resident who created an account can delete it from the phone. The hall frees her room and she cannot sign in again. |
| Actor | A resident. A gate account is refused. |
| Preconditions | The hall from `hall-created` exists. Aisha Khan is an active resident on B-204. Fatima Khan is active gate staff. |
| Action | `POST /api/v1/me/account/delete` as Fatima, then as Aisha with the wrong password, then as Aisha with her password. Separately, while Aisha is outside. Separately, a newly onboarded resident with no identity document deletes her account. |
| Expected response | The gate account returns 403 `forbidden`. The wrong password returns 401 `unauthenticated` and says the current password is wrong. The correct password returns 204 with an empty body. Her old access token then returns 401 `unauthenticated` and says to sign in again. Sign-in with `24-GLLB-118` then returns 401 and says username or password is wrong. Her stored name is `Deleted account`, her status is suspended, her username and enrolment start with `deleted-`, her phone is empty, her guardian name is `Deleted`, her hall pass changed, her old room has no resident, and she has no live session. While she is outside the same call returns 409 `account_in_use` and says to return to the hall first. The audit log records `resident.deleted`, not `auth.logout`. A resident who has not uploaded an identity document still receives 204 on delete (the identity gate allows that route). |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | none |

### `auth-rate-limit` Sign-in and refresh attempt limit

| Field | Content |
|---|---|
| Test | `backend/app/shared/auth/tests/test_rate_limit.py` |
| Purpose | Repeated sign-in or refresh attempts from one client are refused with 429 so password guessing stays slow. The per-address limit counts every attempt. The per-username limit counts only a failed password, so a correct password still signs in until those failures reach the threshold, and a successful sign-in does not spend that budget. A missing name and a real name get the same generic refusal, and one username cannot lock out another. On Fly (`FLY_APP_NAME` set), the key is `Fly-Client-IP` (edge-owned), so two visitors get separate buckets and a faked `X-Forwarded-For` cannot reset one. Off Fly, only the last `X-Forwarded-For` hop counts, and only when the TCP peer is listed in `FORWARDED_ALLOW_IPS`, so a non-proxy peer cannot rotate the bucket by spoofing the header. Distinct attempt keys are pruned when their window ends and capped so a flood of unique usernames cannot retain unbounded in-process state. |
| Actor | Anyone calling login or refresh. |
| Preconditions | The hall from `hall-created` exists. One active gate account exists. The in-process limit is set low for the check. |
| Action | Call `POST /api/v1/auth/login` with a wrong password until the limit is exceeded, then once more. Separately, after a successful sign-in, call `POST /api/v1/auth/refresh` with a bad token until the limit is exceeded, then once more. With `TRUST_FORWARDED_FOR=1` and `FORWARDED_ALLOW_IPS=127.0.0.1`, from `127.0.0.1`, one client (`198.51.100.1, 203.0.113.10`) signs in with a wrong password up to a limit of 2, then retries with a faked first entry (`198.51.100.99, 203.0.113.10`). A second client (`203.0.113.20`) then tries once. From a non-allowlisted peer (`198.51.100.50`), send two wrong passwords with a spoofed last hop, then a third with a different spoofed hop. With `FLY_APP_NAME` set and TCP peer `172.19.59.177`, exhaust the limit for `Fly-Client-IP` `203.0.113.10`, then try `203.0.113.20`, then retry the first visitor with a faked `X-Forwarded-For`. From proxy peer `10.0.0.1` with `FORWARDED_ALLOW_IPS=*`, send two wrong passwords each carrying a caller line `198.51.100.N` followed by a separate proxy line `203.0.113.7`, then a third with caller line `198.51.100.9`. On Fly, retry with two `Fly-Client-IP` lines, a faked `198.51.100.77` first and `203.0.113.10` last. With the address limit high and the username limit at 2, sign in twice as the same gate username in different case, then once more, then twice as a missing username and once more, then once as a different username. With the address limit at 2 and the username limit at 4, send two wrong passwords from `198.51.100.10`, then the correct password from `198.51.100.20`. With the address limit high and the username limit at 2, sign in correctly four times, then twice with the wrong password, then once more with the correct password. Drive `AttemptLimiter` directly: record many distinct keys, advance the clock past the window and record one fresh key; record more distinct keys than `max_keys`. |
| Expected response | Calls within the limit return 401 `unauthenticated`. The next call returns 429 `rate_limited` and says too many attempts. Off Fly, the limit bucket is only the last hop, `203.0.113.10`. The faked first entry is still 429. The second client is still 401. The non-allowlisted peer is keyed as `198.51.100.50` (not the spoofed hop), reaches 429 on the third try, and never opens a spoofed hop bucket. On Fly, `203.0.113.10` reaches 429, `203.0.113.20` is still 401, and a faked `X-Forwarded-For` does not open a new bucket or key the private proxy peer. Repeated `X-Forwarded-For` lines are read as one comma list, so the bucket is only `203.0.113.7`, the third try is 429, and no caller line opens a bucket. A repeated `Fly-Client-IP` uses its last line, so the faked first line is still 429 and never keyed. The third try for one username is 429 and the body does not contain that username. A missing username reaches the same 429 sentence. A different username is still 401. Two wrong passwords from one address block that address only. The correct password from the other address still returns 200, and the username bucket holds those two failures. Four correct sign-ins stay 200 and leave the username bucket empty. Two wrong passwords after that are 401, and the next correct password is 429. After the window, only the fresh key remains. Under a low `max_keys` cap, the live key count stays at or below the cap and the newest key is kept. |
| Failure cases | E2E for HTTP limits; key prune and cap are isolated on `AttemptLimiter`. |
| Artifact | none |

### `auth-resident-onboard` Resident self-onboard

| Field | Content |
|---|---|
| Test | `backend/app/shared/auth/tests/test_onboard.py` |
| Purpose | A resident can self-onboard with full name, enrolment, password, own phone, guardian details, block, and room, and the identity document in the same request; the account is active immediately and the document is stored with it. A refused document means no account is created, and a refused account means no document is stored. When `ONBOARD_ENABLED` is false, signup and the enrolment check both ask her to go to the hall office and do not say whether the number is already an account. An existing resident can still sign in. |
| Actor | Anyone (no token) for onboard and later resident sign-in. |
| Preconditions | Empty enrolment. An active room exists in the selected block. Clock frozen at 2026-09-30T12:00:00Z. |
| Action | `POST /api/v1/auth/onboard/enrolment` for a free number. `POST /api/v1/auth/onboard` as multipart, with required fields and optional course and a student ID document; a body that omits phone; a password shorter than 10 characters; passwords of at least 10 characters that each miss one character class; a resident phone and a guardian phone that are not +91 followed by exactly 10 digits; a room that is not in the selected block; the same enrolment with different capitals. A request with no document, one with a GIF for a document, and one with `kind` `aadhaar`. A request to a room that already holds two residents, with a document. Check that enrolment again. Then sign in. Then repeat the taken enrolment until the sign-in attempt limit is exceeded. With the bed check forced to pass on a room that already holds two residents, submit again. |
| Expected response | A free enrolment check returns 204 and no body. Onboard returns 201 with `enrolment_number`, `status` `active`, and the ready message, and no tokens. The stored resident is active, inside, on that room, with a hall pass that is not in the artifact, and her student ID document is stored with her as the uploader. Sign-in then opens her home at once. A request with no document returns 422 `validation_error` on `document` and creates no account, and signing in with those credentials then returns 401 `unauthenticated`. A GIF for a document returns 415 `unsupported_media_type` and creates no account, and signing in with those credentials then returns 401 `unauthenticated`. A non-`student_id` kind returns 422 `validation_error` on `kind` and creates no account or document. A request to a full room returns 422 `validation_error` on `room_id` and stores neither the account nor the document. A missing phone and a short password return 422 `validation_error`. A password missing a character class returns 422 `validation_error` on `password` and says to include an uppercase letter, a lowercase letter, a number, and a symbol. A resident phone or guardian phone that is not an Indian mobile (+91 and exactly 10 digits) returns 422 `validation_error` on that field and says to use an Indian mobile: +91 and exactly 10 digits. A room outside the block returns 422 `validation_error`. A taken enrolment, ignoring capitals, returns 422 `validation_error` on `enrolment_number` and says that enrolment number is already an account. It does not say username or password is wrong. The same sentence is returned by `POST /api/v1/auth/onboard/enrolment` before signup is finished, and by `POST /api/v1/auth/onboard` if that number is sent anyway. Sign-in returns 200 tokens immediately. After the attempt limit, the next onboard returns 429 `rate_limited`. One `auth.onboard` audit entry names the new resident as actor and entity. When the room is already full and the earlier bed check is forced to pass, signup returns 422 `validation_error` on `room_id` and says the room already has as many residents as it has beds. The two residents already in the room stay; a third row is not stored. With `ONBOARD_ENABLED` false, a new enrolment and an existing enrolment both return 403 `onboard_closed` and the same sentence, on signup and on the enrolment check. No account is added. The existing resident can sign in. Turning the switch back on lets a free enrolment check return 204. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/shared/auth/tests/artifacts/auth-resident-onboard.json` |

### `resident-identity-document` A resident needs an identity document

| Field | Content |
|---|---|
| Test | `backend/app/residents/identity/tests/test_identity_document.py` |
| Purpose | A resident who has no identity document on file can sign in, and resident routes under `/api/v1/me` stay closed until she stores an identity document. The upload and the metadata read stay open so she can finish. A warden or the provost can store and download the file for a resident who has none on file. Gate staff cannot. Deleting the account removes the file. |
| Actor | Resident for her own file. Warden for the office upload and download. Gate staff are refused. |
| Preconditions | An active room in the selected block. Clock frozen at 2026-09-30T12:00:00Z. Provost, warden, and gate accounts exist for the office checks. |
| Action | Seed an active resident with no identity document, sign in, `GET /api/v1/auth/me`, `GET /api/v1/me/home`, `GET /api/v1/me/identity-document`, `GET /api/v1/me/identity-document/file`, and `POST /api/v1/auth/logout`. Sign in again and `POST /api/v1/me/identity-document` with a GIF, a bad kind, a note over 200 characters, a JPEG over 2 MiB, then a JPEG with kind `aadhaar`. `GET /api/v1/me/home` and download the file. Replace it with a passport PDF. A warden downloads the file and lists residents. A gate account downloads the file. The resident deletes her account. Separately, seed a resident with no document, confirm her home is refused, and a warden uploads a student ID. |
| Expected response | Sign-in and `GET /api/v1/auth/me` succeed with no document. Home and the file download return 403 `identity_document_required`. Metadata returns 404. Logout returns 204. A GIF is 415 `unsupported_media_type`. A bad kind and a long note are 422 `validation_error`. An oversized JPEG is 413 `payload_too_large`. The first JPEG is 201 and matches the artifact, with `uploaded_by` the resident, and no file bytes. Home is then 200 and its body does not contain the file. The download is the JPEG, `Cache-Control: private, no-store`, `X-Content-Type-Options: nosniff`, and `Content-Disposition` `identity-document-<id>.jpg`. The PDF replacement is 200. The warden download is those PDF bytes with the same headers and a `.pdf` name. The resident list body does not contain the file. Gate staff receive 403 `forbidden`. The stored `size_bytes` equals the PDF length. After deletion the blob row is gone and the metadata columns are empty. The office path returns 403 until the warden upload, which is 201, and home is then 200. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/residents/identity/tests/artifacts/resident-identity-document.json` |

### `identity-metadata-row` Identity metadata row reader

| Field | Content |
|---|---|
| Test | `backend/app/residents/identity/tests/test_metadata_row.py` |
| Purpose | The resident row (`identity_document_` columns) and the guest-stay row (`guest_identity_` columns) are read by one helper, so both say "no document" for the same incomplete sets. |
| Actor | None (domain). |
| Preconditions | None. Rows are built in memory. |
| Action | Read a complete passport PDF row under each prefix. Read guest rows with an unknown kind, a GIF type, an empty original name, no upload time, and no uploader. Read a missing row, and a complete row with no note. |
| Expected response | Both complete rows give the same metadata. Each incomplete row and the missing row give no document. A row with no note keeps an empty note. |
| Failure cases | Unknown kind, unsupported type, and any missing name, time, or uploader read as no document. |
| Artifact | none |

### `auth-onboard-options` Onboard room picker

| Field | Content |
|---|---|
| Test | `backend/app/shared/auth/tests/test_onboard_options.py` |
| Purpose | The onboard form always lists resident blocks A–D and the active rooms that still have a free bed, without a token and without office fields. When `ONBOARD_ENABLED` is false, the same call is not available. |
| Actor | Anyone (no token). |
| Preconditions | The hall from `hall-created` exists, including seeded rooms A-1…A-50, B-1…B-58, C-1…C-42, and D-1…D-40. Utility has no rooms. |
| Action | `GET /api/v1/auth/onboard/options` with no token on the fresh inventory. Deactivate A-1, assign one resident to B-1 (two beds), and fill every bed in Block-C. Call options again. Repeat until the sign-in attempt limit is exceeded. On a fresh hall, put one resident in A-2, then a second, then one resident in A-3 after setting that room to one bed. With `ONBOARD_ENABLED` false, call options, then turn the switch back on and call it again. Count the SQL statements for one options call, add 25 active rooms in Block-A, and count again. |
| Expected response | 200 list matching the artifact. The four blocks A–D are always present in code order; Utility is absent. Fresh inventory lists every seeded room as `id` and `label` only, ordered by door number. After the mutations, A-1 is omitted, B-1 stays because one bed is free, Block-C has an empty `rooms` array, and Block-D is unchanged. No office fields. The call past its own attempt limit returns 429 `rate_limited`, and the sign-in budget is untouched: an enrolment check right after still returns 204. One resident in a 2-bed room leaves the room listed. A second resident hides it. One resident in a 1-bed room hides it. With `ONBOARD_ENABLED` false, options returns 403 `onboard_closed` and says to ask the hall office to create the account. The body does not list blocks or rooms. Turning the switch back on returns 200 with Block-A and its rooms. Adding rooms does not add SQL statements: both options calls run the same number. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/shared/auth/tests/artifacts/auth-onboard-options.json` |


### `dev-accounts` Local sign-in accounts

| Field | Content |
|---|---|
| Test | `backend/tests/test_dev_seed.py` |
| Purpose | A development command adds the local sign-in accounts from settings (shell env or the untracked `backend/.env`) or one-time generated passwords. Starting the service does not add them, and the command does not replace an account that is already there unless `--reset-passwords` is passed. A password that came from settings is never printed. The seed source embeds no password literals, and the command refuses Render as well as non-development environments. |
| Actor | System job. The development seed command. |
| Preconditions | The database file may be absent. `ENVIRONMENT` is `development` for the accounts, then anything else for the refusal. The clock is frozen at 2026-09-30T00:00:00Z while the accounts are added. Resident blocks already have seeded rooms 1 through each published count; room B-204 is added by this command for the local resident. |
| Action | Assert the seed module source has no reconstructable password literals. Set per-role `BSJ_SEED_PASSWORD_*` values, run the seed, and check values written only to a temporary `.env` file are used (the shared `BSJ_SEED_PASSWORD` and a per-role override too), and that the report never contains them. With nothing configured, check generated passwords log in and appear once in the report; a second run reports "Left unchanged" and prints no password; `--reset-passwords` replaces them and refuses old access tokens for those accounts. `POST /api/v1/auth/login` as `gate.fatima` with the wrong password, as `nobody`, as `gate.suspended` with that account's password, then as `GATE.FATIMA`, `24-gllb-118`, `warden.sara`, and `provost.halima` with the env passwords. Run the seed again. Run the seed with `RENDER=true`, then with `ENVIRONMENT` set to `production`. |
| Expected response | The first run matches the artifact: room B-204, Fatima Khan (`gate.fatima`, Gatekeeper), Aisha Khan (`24-GLLB-118`, B.A. LL.B. (Hons.), guardian Rashid Khan at +919876543210, inside), Noor Ali (`gate.suspended`, suspended), Sara Malik (`warden.sara`, Warden), and Halima Begum (`provost.halima`, Provost). No password, hall-pass code, or session secret is in the artifact. The wrong password and an unknown username both return 401 and say username or password is wrong. The suspended account returns 401 and says the account is suspended and to contact the Hall Office. Each active account returns 200 with that account's stored username and role. The second run leaves the password, the last sign-in, the sessions, and the audit log as they were. After `--reset-passwords`, an access token issued before the reset returns 401 and says to sign in again; the old password returns 401 and the new password signs in. On Render, and outside development, the command raises and does not create the database. The seed module source has no joined password helper and no pass string fragments used to build seed passwords. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/tests/artifacts/dev-accounts.json` |

### `first-provost` Create the first provost

| Field | Content |
|---|---|
| Test | `backend/tests/test_create_provost.py` |
| Purpose | An operator can create the first provost from a hidden password prompt. A second run does not change that password. The password is never an argument and is never printed. |
| Actor | System job / operator. |
| Preconditions | The hall from startup exists. No provost account exists yet. |
| Action | Call the script function with a strong password, then again with a different username and password. Sign in as the provost. Run the script with `--password`, then run it with a hidden prompt twice. |
| Expected response | The first call creates one provost with job title Provost and that password. The second call reports that a provost exists and leaves the password unchanged. Sign-in returns 200 and role `provost`. `--password` exits without creating an account and without printing the password. The prompted run prints that the account was created and does not print the password. The next run prints that a provost already exists and does not ask again. |
| Failure cases | E2E for the created account. The refused argument is isolated because the password must not be accepted on the command line. |
| Artifact | none |

### `dev-provost` Local test provost

| Field | Content |
|---|---|
| Test | `backend/tests/test_create_provost.py` |
| Purpose | A laptop can create the local test provost with `--dev-defaults`. The same command refuses production and a Turso URL, and it does not replace a provost that already exists. The hidden prompt still rejects that password. |
| Actor | System job / operator. |
| Preconditions | No provost exists for the create and the refusals. One strong provost exists for the leave-unchanged run. `ENVIRONMENT` is development and the database is the local file for the allowed run. |
| Action | Run the script with `--dev-defaults`, sign in as `provost123`, and run it again. Run `--dev-defaults` after a real provost exists. Run `--dev-defaults` with `ENVIRONMENT=production`, then with `RENDER=true` and a `libsql://` Turso URL. Call the normal create with password `provost123`, then run the hidden prompt with that password in production. |
| Expected response | The first run creates one provost, username `provost123`, job title Provost, and that password can sign in with role `provost`. The password is not printed. The second run reports that a provost already exists and leaves the password hash unchanged. An existing real provost is left on that username and password. Production exits with an error that names production and creates no database file. A Turso URL exits with an error that names Turso and creates no database file. The normal create and the production prompt both refuse the password and store no provost. |
| Failure cases | E2E for the local account. The refusals are isolated because the command must not open the hosted database. |
| Artifact | none |

### `resident-home` What the resident sees on opening the phone

| Field | Content |
|---|---|
| Test | `backend/app/residents/home/tests/test_home.py` |
| Purpose | A resident opening the phone sees her name, block, and room, whether an ordinary outing is inside its show window, the posted ordinary-hours clocks, whether she is inside, the outing that is still planned or outside, her planned future ordinary outings, the newest permission she is waiting on or cleared to use, and her last ten exits and returns. Her open outings and approved permissions are read once per home load, and the window, the pass type, the current outing, and the upcoming plans are derived from those rows. |
| Actor | A resident. A gate account is refused. |
| Preconditions | The hall from `hall-created` exists. The clock is frozen at 2026-09-30T13:00:00Z. Aisha Khan is an active resident, username `24-GLLB-118`, room B-204, course B.A. LL.B. (Hons.), presence inside. Fatima Khan is active gate staff. No outing, permission, or history exists yet. |
| Action | `GET /api/v1/me/home` with no access token, then as Fatima Khan, then as Aisha Khan. Store an outside ordinary outing for Aisha whose grace ended at 12:30, five returned outings, a cancelled plan, a pending late-night permission, an older approved permission, a newer rejected permission, a newer completed permission, and another resident's open outing and pending permission. `GET /api/v1/me/home` again as Aisha. Set the open outing's grace end to 13:00:00Z and call again, then to 12:59:59Z and call again. Store a planned library outing whose window is already open, planned outings to Women's College and Shamshad Market on later days, and a planned outing whose expected return has passed. `GET /api/v1/me/home` again. Separately, read her open outings and approved permissions once behind a counting connection and derive the window, the pass type, the current outing, and the upcoming plans from those rows. |
| Expected response | No token returns 401 `unauthenticated` and says to sign in again. The gate account returns 403 `forbidden` and says this account cannot do that. Aisha's first call matches the `empty` object in the artifact: Aisha Khan, Begum Sultan Jahan Hall, room B-204, Block-B, inside, no requests yet, `ordinary_outing_active` false, no outing, no upcoming outing, no permission, and no history. The outside call reports four permissions requested, one rejected, and five ordinary returns. The second call matches `outside`: she is outside, `ordinary_outing_active` is true, the open outing is the library with `lateness` `late`, the active permission is the pending late-night request, and the history is the ten newest of her own exits and returns (`exited_at`/`returned_at`/`recorded_by` shape, no `occurred_at`). The other resident's records are absent. The cancelled plan is absent. At the grace instant `lateness` is `on_time`. One second after grace it is `late`. The call does not add an audit entry and does not change the outing. `upcoming_outings` on that outside screen is empty. After the later plans are stored, `upcoming_outings` is the library (window open, `can_modify` false), then Women's College (`can_modify` true), then Shamshad Market (`can_modify` true). The passed plan, the cancelled plan, the returned outings, and the outing she is outside on are not in that list. The separate read returns exactly her one outside outing and her four planned outings in one `execute()` call, and her one approved permission; the derived window is true, the pass type is `ordinary`, the current outing is the library outing, and the upcoming plans are the same three in the same order with the same `can_modify` values. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/residents/home/tests/artifacts/resident-home.json` |

### `resident-notifications` Permission decision inbox

| Field | Content |
|---|---|
| Test | `backend/app/residents/notifications/tests/test_inbox.py` |
| Purpose | Approving or rejecting a permission writes one inbox row for that resident. She lists a page without marking them read. A separate call marks every unread row read and returns her unread count. Home shows whether any are unread. |
| Actor | Resident, and the provost who decides. |
| Preconditions | The hall from `hall-created` exists. The clock starts at 2026-09-30T13:00:00Z and advances one second between decisions. Aisha Khan and Zara Ahmed are active residents. Sara Malik is warden. |
| Action | `GET /api/v1/me/notifications` and `GET /api/v1/me/home` with no token, as Sara, as Aisha (empty), then after Sara approves Aisha's late-night permission, after Sara approves Zara's late-night permission, and after Sara rejects Aisha's home-going permission. Repeat the decision on the rejected permission. `POST /api/v1/me/notifications/read` as Aisha, then again. Store 51 newer unread rows for Aisha and list again, then mark read. |
| Expected response | No token returns 401 `unauthenticated`. Sara returns 403 `forbidden`. Aisha's empty list is `{"items":[],"next_cursor":null}` and home `notifications_unread` is false. After her late-night approval the list has one unread row and home is true; listing again leaves the row unread. Zara does not see Aisha's row. A second decision on the same permission returns 409 and does not add a row. After the rejection the list is newest first and matches the artifact, including each permission's departure, expected return, and the decider's name. Mark-read returns `{"marked":2,"unread_count":0}`; the next list is all read and home is false; a second mark returns `{"marked":0,"unread_count":0}`. Zara's home stays true. With `limit=50` the list returns 50 rows and a `next_cursor`, not the older decisions. Mark-read returns `{"marked":51,"unread_count":0}` and home is false. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/residents/notifications/tests/artifacts/resident-notifications.json` |

### `destinations` Active ordinary outing choices

| Field | Content |
|---|---|
| Test | `backend/app/residents/outings/tests/test_destinations.py` |
| Purpose | Anyone signed in can read the destinations a resident may choose before an ordinary outing. Named places are alphabetical, ignoring capitals, and the free-text choice Other is always last. A retired destination stays on file and is left off the list. |
| Actor | A resident, and a gate account. |
| Preconditions | The hall from `hall-created` exists, including its five destinations. The clock is frozen at 2026-09-30T13:00:00Z. Aisha Khan is an active resident, username `24-GLLB-118`. Fatima Khan is active gate staff. An active destination named `city clinic` and a retired destination named Aligarh Fort are also on file. |
| Action | `GET /api/v1/destinations` with no access token, then as Aisha Khan, then as Fatima Khan. |
| Expected response | No token returns 401 `unauthenticated` and says to sign in again. Both signed-in calls return 200 and match the artifact: `city clinic`, J.N. Medical College, Maulana Azad Library, Shamshad Market, Women's College, and Other last. Aligarh Fort is absent. The call does not add an audit entry and does not change the destination rows. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/residents/outings/tests/artifacts/destinations.json` |

### `plan-outing` Plan an ordinary outing

| Field | Content |
|---|---|
| Test | `backend/app/residents/outings/tests/test_plan.py` |
| Purpose | A resident saves a destination, a start, and an expected return before the gate scan. No warden approval. She may save several future outings, including two on the same hall day. She may plan a later future outing while one ordinary outing is inside its show window; she cannot plan a second outing whose show window would also be open now. The call does not record the exit. The start and the expected return must be in the future, the return after the start, on the same hall day, and inside ordinary hours. The start and the end of ordinary hours are both included. A time after the window needs late-night permission or home going. A second plan for the same expected return is refused. Other stores the words she types and no list id. A planned outing whose expected return has already passed is cancelled by the system, with no staff member, and her other plans stay. |
| Actor | A resident. A gate account is refused. |
| Preconditions | The hall from `hall-created` exists. The clock is frozen at 2026-09-30T00:30:00Z, which is 6:00 AM in India. Aisha Khan is an active resident, username `24-GLLB-118`, inside, with no outing. Fatima Khan is active gate staff. Grace is 30 minutes. |
| Action | `POST /api/v1/me/outings` with no access token, then as Fatima Khan, then as Aisha Khan with a return that is not in the future, a return one minute before 6:00 AM on 1 October, a return one second after 6:30 PM, a return one minute after 6:30 PM on 1 October, an unknown destination, and Other with no words. Also a start that is not in the future, a return that is not after the start, a start one minute before 6:00 AM on 1 October, and a start and return on different hall days. Mark Aisha outside and plan Shamshad Market for 4:00 PM on 2 October. Mark her inside, store a library plan whose expected return was 29 September, and plan the library at 6:30 PM with an extra text field. Plan Women's College for 12:00 PM the same day. Plan the library again for 6:30 PM. Read `GET /api/v1/me/outings` and `GET /api/v1/me/outings/current`. Clear the planned rows and plan Women's College for exactly 6:30 PM on 1 October. Clear those rows and plan Other as City bookshop for 5:30 PM on 30 September. Then set grace to 60 minutes. Edge cases on 1 October: start at exactly 6:00 AM (accepted), return one minute before 6:00 AM, exactly 6:30 PM (accepted), and one minute after 6:30 PM. With the clock at 7:30 AM, plan a library outing that starts in four minutes, accept a later Shamshad plan whose window is not yet open, refuse a second plan whose window would also be open now, and refuse cancelling the first. With the clock at 1:30 PM, store an older library plan with no `starts_at` for that hall day, confirm home `ordinary_outing_active` and hall-pass QR, and refuse a Shamshad plan whose window would also be open. |
| Expected response | No token returns 401 `unauthenticated` and says to sign in again. The gate account returns 403 `forbidden` and says this account cannot do that. A return that is not in the future returns 422 `validation_error` and says the expected return must be in the future. One minute before 6:00 AM returns 409 `outside_ordinary_hours` and says that return is outside ordinary hours. One second after 6:30 PM, and one minute after 6:30 PM on 1 October, return 409 `permission_required` and say that return is outside ordinary hours. Please submit a permission request. An unknown destination returns 422 and says to choose a destination from the list. Other without words returns 422 and says destination text is required. A start that is not in the future returns 422 and says the outing start must be in the future. A return that is not after the start returns 422 and says the expected return must be after the start. A start one minute before 6:00 AM returns 409 `outside_ordinary_hours` and says that start is outside ordinary hours. A start and return on different hall days returns 422 and says an ordinary outing starts and returns on the same hall day. While her presence is outside and no outing window is open, Shamshad Market on 2 October returns 201 and matches `ahead`. The library plan returns 201 and matches `library` in the artifact, apart from the new id. The passed plan is cancelled at 2026-09-30T00:30:00Z. The extra text is ignored. Women's College at 12:00 PM returns 201 and matches `same_day`. A second library plan for the same 6:30 PM returns 409 `return_already_planned` and says she already has an outing ending at that time. The plan list is paginated (`total`/`limit`/`offset`) and is Women's College, then the library, then Shamshad Market. The open outing is Women's College, because that is the soonest plan for today. The later plan today and the 2 October plan stay on the list. The winter plan at exactly 6:30 PM on 1 October returns 201 and matches `winter_end` (the end of ordinary hours is included). The Other plan matches `other`, and its stored destination id is empty. Each saved row stores `starts_at` and the hall day of its expected return. Edge cases: exactly 6:00 AM as the start returns 201; one minute before 6:00 AM returns 409 `outside_ordinary_hours`; exactly 6:30 PM returns 201; one minute after 6:30 PM returns 409 `permission_required`. At 7:30 AM a start four minutes later returns 201 with `qr_visible` true. A later Shamshad plan whose window is not yet open also returns 201. A second plan whose window would also be open now returns 409 `outing_window_open`. Cancelling the outing whose window is open returns 409 `outing_window_open` and says she cannot change this outing while its window is open. An older plan with no `starts_at` keeps the hall-pass QR and `ordinary_outing_active` true, and a second open window returns 409 `outing_window_open`. She is inside again after the outside plan, with the presence time restored by the test. Raising grace does not change the outing already saved. The audit log gains one system `outing.cancelled` for the passed plan and one `outing.planned` for each saved plan. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/residents/outings/tests/artifacts/plan-outing.json` |

### `current-outing` The open outing

| Field | Content |
|---|---|
| Test | `backend/app/residents/outings/tests/test_current.py` |
| Purpose | A resident reads the outing she is outside on, or the soonest plan whose return falls on today's hall date. A later day is not this outing. When a planned return has passed, `POST /api/v1/me/expire-passed` (or plan/cancel/scan) cancels that plan with no staff member; GET does not. An outside outing stays outside after its expected return. It is late only after grace. |
| Actor | A resident. A gate account is refused. |
| Preconditions | The hall from `hall-created` exists. The clock starts at 2026-09-30T08:00:00Z. Aisha Khan is an active resident, username `24-GLLB-118`, inside, with no outing. Fatima Khan is active gate staff. |
| Action | `GET /api/v1/me/outings/current` with no access token, then as Fatima Khan, then as Aisha Khan. Plan the library for 6:30 PM and read it again. Move the clock to that return, sign in again because the access token lasts 15 minutes, then one second later, and read it again. Store an outside outing to Shamshad Market whose grace ends at 7:00 PM. Move the clock to 7:00 PM, sign in again, and read it at that grace instant and one second later. Read `GET /api/v1/me/home` at that later instant. |
| Expected response | No token returns 401 `unauthenticated` and says to sign in again. The gate account returns 403 `forbidden` and says this account cannot do that. The first read matches `empty`. After the plan, the read matches `library` apart from the new id. At the exact expected return the plan is still open. One second later the read matches `empty`, and the plan is cancelled at 2026-09-30T13:00:01Z by an audit entry with no actor. The outside outing matches `outside` and has `lateness` `on_time` at 7:00 PM. One second later `lateness` is `late` and it is still outside. Home shows that same late outing. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/residents/outings/tests/artifacts/current-outing.json` |

### `cancel-outing` Cancel a planned outing

| Field | Content |
|---|---|
| Test | `backend/app/residents/outings/tests/test_cancel.py` |
| Purpose | A resident cancels one ordinary outing while it is still planned and its show window is shut. Another plan the same day, and a later day, stay. The exit is not recorded and she stays inside. A plan whose expected return has already passed is cancelled by the system first, so cancelling that id finds nothing planned. Once that outing's show window is open, cancel is refused. An outing that is already outside is closed by a return scan, not by this call. |
| Actor | A resident. A gate account is refused. |
| Preconditions | The hall from `hall-created` exists. The clock is frozen at 2026-09-30T08:00:00Z. Aisha Khan is an active resident, username `24-GLLB-118`, inside, with no outing. Fatima Khan is active gate staff. |
| Action | `POST /api/v1/me/outings/{outing_id}/cancel` with no access token, then as Fatima Khan, then as Aisha Khan for an id that is not on file. Store a library plan whose expected return was 29 September and cancel that id. Plan the library for 6:30 PM, Shamshad Market for 4:00 PM on 2 October, and Women's College for 4:00 PM the same day as the library. Cancel the library. Read the open outing and the plan list. Cancel the library again, then cancel Women's College, and read both again. Cancel Shamshad Market. Plan the library to start in four minutes, so its window is already open, and cancel that id. Store an outside outing to Shamshad Market, mark her outside, and cancel that id. |
| Expected response | No token returns 401 `unauthenticated` and says to sign in again. The gate account returns 403 `forbidden` and says this account cannot do that. An unknown id returns 404 `not_found` and says that record was not found. The passed plan is cancelled at 2026-09-30T08:00:00Z by an audit entry with no actor, and cancelling that id returns 409 `no_outing_planned` and says there is no planned outing. The library cancel returns 200 and matches `cancelled` in the artifact, apart from the new id. The stored destination id is the library, `cancelled_at` is 2026-09-30T08:00:00Z, and she stays inside. The audit entry is `outing.cancelled` by Aisha Khan. The open outing is Women's College, and the plan list is Women's College then Shamshad Market. Cancelling the library id again returns 409 `no_outing_planned`. Cancelling Women's College returns 200 with status `cancelled`. The open outing is then empty, because the remaining plan is for 2 October, and that plan is the only row on the plan list. Cancelling the 2 October plan returns 200 with status `cancelled`. The plan whose window is open returns 409 `outing_window_open` and says she cannot change this outing while its window is open. That plan stays planned. The outside outing returns 409 `already_outside` and says she is already outside. That outing stays outside. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/residents/outings/tests/artifacts/cancel-outing.json` |


### `update-outing` Change a planned outing

| Field | Content |
|---|---|
| Test | `backend/app/residents/outings/tests/test_update.py` |
| Purpose | A resident changes the destination, start, and expected return of one ordinary outing while it is still planned and its show window is shut. She can still change that plan when a different outing's window is open, as long as the new start does not open a second show window. She cannot change the outing whose window is open, or an outing she is already outside on. |
| Actor | A resident. A gate account is refused. |
| Preconditions | The hall from `hall-created` exists. The clock is frozen at 2026-09-30T08:00:00Z. Aisha Khan is an active resident, username `24-GLLB-118`, inside, with no outing. Fatima Khan is active gate staff. Grace is 30 minutes. |
| Action | `PATCH /api/v1/me/outings/{outing_id}` with no access token, then as Fatima Khan, then as Aisha Khan for an id that is not on file. Plan the library for 6:30 PM and Shamshad Market for 4:00 PM on 2 October. Change the library to Women's College, leaving at 3:00 PM and returning at 5:30 PM. Change it again to end when the Shamshad plan ends. Change it so the return is not after the start. Plan the library to start in four minutes and change that id. Change the Women's College plan while that window is open. Store an outside outing and change that id. Separately, plan a later library outing and a Shamshad outing whose window is already open, then move the library start into that open lead. |
| Expected response | No token returns 401 `unauthenticated` and says to sign in again. The gate account returns 403 `forbidden` and says this account cannot do that. An unknown id returns 404 `not_found` and says that record was not found. The Women's College change returns 200 and matches `updated` in the artifact, apart from the new id. The stored destination is Women's College, grace ends 30 minutes after the new return, the hall day is 30 September, and she stays inside. The audit entry is `outing.updated` by Aisha Khan. Ending at the Shamshad instant returns 409 `return_already_planned`. A return that is not after the start returns 422 `validation_error`. The row is unchanged. The plan whose window is open returns 409 `outing_window_open` and says she cannot change this outing while its window is open. The other plan still changes. Moving that other plan so its show window would also be open returns 409 `outing_window_open` and says she cannot start another outing while one is inside its window, and the later start is unchanged. The outside outing returns 409 `already_outside` and says she is already outside. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/residents/outings/tests/artifacts/update-outing.json` |

### `register-presence` Register presence board

| Field | Content |
|---|---|
| Test | `backend/app/staff/register/tests/test_presence.py` |
| Purpose | A warden or the provost reads who is inside, outside, or late, the same counts for each block, and one resident's open outside outing (or null when she is inside). A suspended resident who is inside is left out of the counts; one who is outside stays visible (covered by `suspension-outside`). Guests and waiting permissions follow `docs/database/database.md`. The resident record also shows whether the guardian was told: a late on the third late this year shows told even with no per-outing late notice, and a first late shows nothing due. The summary reads in one query, whatever the number of blocks. |
| Actor | A warden. A gate or resident account is refused. The provost may call the same routes. |
| Preconditions | The hall from `hall-created` exists. The clock is frozen at 2026-09-30T13:00:00Z. Fatima Khan is active gate staff. Sara Malik is an active warden. Halima Begum is an active provost. Active residents: Aisha Khan in B-204 (inside, with one cancelled outing, one returned outing, and one pending late-night permission), Maryam Siddiqui in B-205 (outside to the library, grace ends at 14:00), and Zara Ahmed in A-101 (outside to Shamshad Market, grace ended at 12:30, late notice sent). Noor Fatima is a suspended resident in A-102 and is inside. Guest stays: one pending for Aisha, one arrived in Aisha's block whose end date was yesterday, and one arrived in Maryam's block whose end date is tomorrow. Zara also has a pending permission. |
| Action | `GET /api/v1/register/summary`, `GET /api/v1/register/residents`, `GET /api/v1/register/residents/{resident_id}`, and `GET /api/v1/register/late` with no token, as Fatima Khan, as Aisha Khan, then as Sara Malik. As Sara, read the summary on the empty hall before the people are stored, then after they are stored. Filter residents by `q`, `state`, and `block_id`. Read Aisha, Maryam, Zara, an unknown id, and the late list. As Halima Begum, read the summary once. Separately, call `load_summary` on the stored hall behind a counting connection. Separately again, after migrate, assert the `guardian_messages_resident_notice_year` index exists and the third-late lookup in `guardian_notice_for` reads by it. |
| Expected response | No token returns 401 `unauthenticated` and says to sign in again. Gate and resident accounts return 403 `forbidden` and say this account cannot do that. The empty summary matches `empty` in the artifact: every count is 0 and each published block appears. The filled summary matches `summary`: hall totals are the sum of the blocks; Block-B has Aisha inside, Maryam outside, one pending permission, two guests in hall including one who should have left, and one pending guest stay; Block-A has Zara late and one pending permission; the suspended resident is absent from every count. The unfiltered resident list matches `residents` (Aisha, Maryam, Zara by name); each row uses `outside_destination` for the open outing place and `outing_type` for its source (both null when inside), and carries `block_name`. The summary carries `notifications_unread`. The direct `load_summary` call returns the same counts and blocks as the filled summary, with `notifications_unread` false and `notifications_unread_count` 0, and makes exactly one `execute()` call. Search, `state=late`, and Block-A each match their artifact slices. The late list is Zara only. `state=outside` includes Maryam and omits Zara. Aisha's record matches `aisha` (inside, `outing` null despite cancelled and returned outings on file, guardian notice not due). Maryam's matches `maryam` (outside, `outing` is that outside outing, not late, notice not due). Zara's matches `zara` (late, `outing` is that outside outing, notice sent). An unknown id returns 404 `not_found`. The provost summary matches the warden summary. Separately, a first late read as a single resident record shows notice not due, and a late with a third-late message this year and no per-outing late notice shows notice sent. The register reads do not add an audit entry; only the sign-ins do. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/staff/register/tests/artifacts/register-presence.json` |

### `permission-lifecycle` Late-night and home-going permissions

| Field | Content |
|---|---|
| Test | `backend/app/residents/permissions/tests/test_lifecycle.py` |
| Purpose | A resident submits late-night and home-going requests (departure not in the past, return after departure, no maximum-ahead cap), lists and reads her own, and cancels while pending or approved. A warden or the provost reads the queue and decides a pending request; a second decision is refused with the current status named. Approval does not create an outing. Several permissions may overlap, including late-night and home going on the same dates. An approved permission past its expected return expires on `POST /api/v1/me/expire-passed` / `POST /api/v1/permissions/expire-passed` (and on write paths and the staff queue list). A same-day home-going stays decidable past departure+5m and expires at end of hall day. A 409 after expiry keeps the row expired so the queue drops it. Cancel is refused with `permission_in_use` after the gate has recorded an exit against it. |
| Actor | A resident. A warden or the provost decides. A gate account is refused on resident routes, the queue, and the decision. |
| Preconditions | The hall from `hall-created` exists. The clock is frozen at 2026-09-30T13:00:00Z. Aisha Khan is an active resident, username `24-GLLB-118`, room B-204, inside. Fatima Khan is active gate staff. Sara Malik is an active warden. Halima Begum is an active provost. Maryam Siddiqui is another active resident in B-205. |
| Action | Resident routes with no token, as Fatima, then as Aisha: `POST /api/v1/me/permissions` late-night and home going, including a second late-night that overlaps the first, and a home going that overlaps the late-night dates; refuse a departure clearly in the past; accept a departure a few minutes before now (clock skew); refuse return not after departure; list and get own (a prior submit already expired the unused approved permission past its return; resident GET does not write; `POST /api/v1/me/expire-passed` is idempotent); get another resident's id; cancel pending; submit and cancel approved; refuse cancel on `in_use` with `permission_in_use`. Staff routes with no token, as Fatima, as Aisha, then as Sara: list queue (default pending; queue GET expires stale rows; `POST /api/v1/permissions/expire-passed` expires another unused approved permission past its return), get one. Fatima is refused on the decision. Sara approves with an empty note, `decided_by` is her user id, and the response names her. Confirm no outing row. Halima's second decision is refused with a message that names the current status. Halima rejects another pending and approves one more. Look again at an expired permission. Submit a same-day home-going, move past departure+5m and approve; submit another and move past end of hall day so decide returns 409 `not_pending` with status expired. Decide a late-night after departure skew so 409 keeps expiry and the queue omits that id. |
| Expected response | No token returns 401 `unauthenticated`. Gate on resident routes and gate or resident on staff routes return 403 `forbidden`. A departure clearly in the past returns 422 `validation_error` on `departure_at`. A departure a few minutes before now is accepted. Return not after departure returns 422 `validation_error`. Overlapping late-night and home-going submissions return 201. Own list is newest first and each item is a Permission (no resident_id/name/room); resident GET does not expire; submit (and `POST /api/v1/me/expire-passed`) expire that resident's unused approved permission past its return. Another resident's id returns 404 on get and on cancel, and cancel does not expire that other resident's overdue approved permission. Cancel pending or approved returns 200 `cancelled`. Cancel after exit returns 409 `permission_in_use`. Staff default list is pending; staff queue GET expires stale rows; `POST /api/v1/permissions/expire-passed` expires unused approved permissions past their return. Approve returns 200 `approved`, stores the decider, writes `permission.approved`, and leaves outings empty for that permission. A second decision returns 409 `not_pending` and says only a pending permission can be approved or rejected, naming the current status. Reject returns 200 `rejected`. Expired permissions stay `expired` when looked at again, with a system `permission.expired` audit entry from the first look. A pending change records `permission.updated`. Same-day home-going remains decidable after departure+5m and is `expired` after end of hall day. A 409 after expiry leaves the row `expired` and omits it from the pending queue. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/residents/permissions/tests/artifacts/permission-lifecycle.json` |

### `permission-expire-on-scan-plan` Passed approved permissions expire on gate scan and plan

| Field | Content |
|---|---|
| Test | `backend/app/residents/permissions/tests/test_lifecycle.py` |
| Purpose | An unused approved permission past `expected_return_at` expires on gate scan and on `POST /api/v1/me/outings`, including when that write is then refused. GET stays read-only. Pending permissions and still-valid approved permissions are unchanged. |
| Actor | Resident and gate staff. |
| Preconditions | The hall from `hall-created` exists. The clock is frozen at 2026-09-30T13:00:00Z. Aisha Khan holds an unused approved permission past its return and a pending permission. |
| Action | GET the past permission (still approved). `POST /api/v1/gate/scans` with no usable outing. GET again. Plan an outing while another show window is open so the plan is refused. Leave on an ordinary plan while a later approved permission remains inside its window. |
| Expected response | The refused scan returns 409 `no_outing_planned` and leaves the past permission `expired` with audit `permission.expired` and a null actor. The refused plan also expires a fresh past permission. The later still-valid permission stays `approved`. The pending permission stays `pending`. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | none |

### `permission-pending-edit` Change a pending permission

| Field | Content |
|---|---|
| Test | `backend/app/residents/permissions/tests/test_lifecycle.py` |
| Purpose | A resident may replace the details of her own permission only while it is pending. The same checks as a new request apply, and the permission stays pending. Once a warden has approved it, a further change is refused. |
| Actor | A resident changes her request. A warden approves it. |
| Preconditions | The hall from `hall-created` exists. The clock is frozen at 2026-09-30T13:00:00Z. Aisha Khan is an active resident, username `24-GLLB-118`. Sara Malik is an active warden. |
| Action | As Aisha, `POST /api/v1/me/permissions` a late-night request, then `PATCH /api/v1/me/permissions/{permission_id}` with a new place, reason, departure, and return. Patch again with the return equal to the departure. As Sara, `POST /api/v1/permissions/{permission_id}/decision` with `approved`. As Aisha, patch the same body again. |
| Expected response | The first patch returns 200, status stays `pending`, and the new place, reason, and times are stored. A return that is not after the departure returns 422 `validation_error`. After approval, the patch returns 409 `not_editable`. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | none |

### `late-night-same-night` Late-night returns the same night

| Field | Content |
|---|---|
| Test | `backend/app/residents/permissions/tests/test_lifecycle.py` |
| Purpose | A late-night return is the same hall day as the departure. 12:00 AM on the next hall day is allowed. A later time the next day is refused. Home going may still cover several dates. |
| Actor | A resident. |
| Preconditions | The hall from `hall-created` exists. The clock is frozen at 2026-09-30T13:00:00Z. Aisha Khan is an active resident, username `24-GLLB-118`. The hall timezone is Asia/Kolkata. |
| Action | As Aisha, `POST /api/v1/me/permissions` a late-night request that returns the same evening, one that returns at 12:00 AM the next hall day, and one that returns at 12:30 AM the next hall day. `PATCH` the same-evening request to that 12:30 AM return. `POST` a home-going request that spans several hall dates. |
| Expected response | The same-evening request and the 12:00 AM return each return 201. The 12:30 AM return, including the patch, returns 422 `validation_error` on `expected_return_at`. The home-going request returns 201. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | none |

### `permission-queue` Staff permission queue filters and sort

| Field | Content |
|---|---|
| Test | `backend/app/staff/register/tests/test_permission_queue.py` |
| Purpose | A warden or the provost lists permissions sorted by `created_at` (newest first by default, or oldest), and may filter by the resident's current-room `block_id`, by `permission_type` (late_night or home_going), and by an inclusive `created_at` range (`created_from` / `created_to`). Status still defaults to pending. |
| Actor | A warden. A gate or resident account is refused. The provost may call the same route. |
| Preconditions | The hall from `hall-created` exists. The clock is frozen at 2026-09-30T13:00:00Z. Fatima Khan is active gate staff. Sara Malik is an active warden. Halima Begum is an active provost. Active residents: Aisha Khan in B-204 (Block-B) and Zara Ahmed in A-101 (Block-A). Four pending permissions exist with known created_at times and types so filters and sort order are visible. |
| Action | `GET /api/v1/permissions` with no token, as Fatima, as Aisha, then as Sara: default pending list (newest first); `order=oldest`; filter `permission_type=home_going`; filter `block_id` for Block-A; filter `created_from` and `created_to`; combine `permission_type` and `block_id`. As Halima, read the default list once. |
| Expected response | No token returns 401 `unauthenticated`. Gate and resident return 403 `forbidden`. The default list matches `default` in the artifact (newest `created_at` first). `order=oldest` matches `oldest`. `permission_type=home_going` matches `home_going`. Block-A matches `block_a`. The created_at window matches `created_range`. Combined `permission_type` and block matches `home_going_block_a`. The provost default list matches the warden default. The reads do not add an audit entry beyond sign-in. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/staff/register/tests/artifacts/permission-queue.json` |


### `late-returns` Late returns, current and past

| Field | Content |
|---|---|
| Test | `backend/app/staff/register/tests/test_late_returns.py` |
| Purpose | A warden or the provost reads every outing that went past grace: still out (`state=now`) or returned after grace (`state=past`), with source, due time, return time, and minutes late. The list is driven from outings, so at hall scale the currently-late rows are read by the grace index instead of a scan over users or residents. |
| Actor | A warden and the provost. Gate staff are refused. |
| Preconditions | The `permission-queue` people. Clock 2026-09-30T13:00:00Z. Aisha is outside on an ordinary outing due 12:00 (grace 12:15). Zara returned at 16:45 from a late-night outing due 2026-09-29T16:00 (grace 16:15), and returned on time from an ordinary outing on 2026-09-28. |
| Action | `GET /api/v1/register/late-returns` as gate, then unfiltered, `state=now`, `state=past`, `source=late_night`, `from=to=2026-09-30`, `limit=1&offset=1`, `from` after `to`, and an unknown `source`. The plan check seeds two hundred more residents with twenty-five cancelled outings each and runs `ANALYZE`, then reads the query plan for each state. |
| Expected response | Gate returns 403. Each page matches the artifact: Aisha 60 minutes late with `returned_at` null, Zara 45 minutes late; the on-time outing never appears. `from` after `to` and an unknown source return 422 `validation_error`. The plan check returns the same two rows, and no state scans users or residents; the `state=now` plan uses the `outings_grace_ends_at` index. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/staff/register/tests/artifacts/late-returns.json` |

### `staff-notifications` Staff inbox

| Field | Content |
|---|---|
| Test | `backend/app/staff/register/tests/test_staff_notifications.py` |
| Purpose | A warden's inbox lists requested permissions and guest stays and outings that passed grace, newest first, a page at a time, each with its outcome so far. She marks one event read, or all up to an instant, for herself only. A new staff account starts with nothing unread. The register summary carries `notifications_unread` and `notifications_unread_count`. |
| Actor | A warden and the provost, and the provost creating a new warden. Gate staff are refused. |
| Preconditions | The `permission-queue` people (created 2026-09-30T00:00:00Z) and pending permissions, the `late-returns` outings, and two pending guest stays. Clock 2026-09-30T13:00:00Z. |
| Action | List and mark read as gate. As Sara: summary; list; walk the list three at a time; a bad cursor; `filter=unread`, `filter=needs_action`, `q=b-204`, `q=zara&from=2026-09-29&to=2026-09-29`; Halima declines Zara's home-going request and Sara lists one; Sara marks one late event read twice and an unknown id once; marks up to 11:00; marks all; summary; marks again. As Halima: summary. The provost creates warden Nadia, who signs in and reads her summary and list (`test_new_staff_inbox_starts_read`). |
| Expected response | Gate returns 403. The summary is unread with count 7. The list matches `before`: seven events after the accounts were created are unread and need action; the two before are read at 2026-09-30T00:00:00Z, the late one `returned` by Fatima Khan and the permission `approved` by Sara Malik. Walking pages returns the same list; a bad cursor is 422. Filters return the expected ids. After the decline the top event is `declined` by Halima Begum at 13:00 and no longer needs action, with a `next_cursor`. One read returns `{"unread_count":6}` twice; an unknown event is 404. Marking up to 11:00 returns `{"marked":4,"unread_count":2}`, then all `{"marked":2,"unread_count":0}`; the summary is false with count 0; a further call marks 0. Halima still has 7 unread. Nadia has nothing unread although the list has events. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/staff/register/tests/artifacts/staff-notifications.json` |

### `push-messages` Push tokens and the pushes each event sends

| Field | Content |
|---|---|
| Test | `backend/app/shared/devices/tests/test_push.py` (`test_push_tokens_and_messages`) |
| Purpose | Any account registers and removes its Expo push token. A new permission request is pushed to warden phones only; the provost can still list that permission and approve it. Wardens and the provost are pushed a resident becoming late; a resident is pushed her decisions and her own late notice, which also writes her inbox row. A late push goes once per outing. The data carries `notification_id`, `kind`, `record_id`, `resident_id`; the badge is the unread count. |
| Actor | Resident Aisha, warden Sara, provost Halima, gate Fatima. |
| Preconditions | The `permission-queue` people, the `late-returns` outings (Aisha out and late since 12:15), two pending guest stays. Clock 2026-09-30T13:00:00Z. Mock push driver. |
| Action | Register with no token; with three malformed tokens; with a bad platform. Sara registers a token, then Aisha registers the same token (twice); Sara, Halima, and Fatima register their own. Sara deletes Aisha's token. Sara and then Halima open the summary. Aisha lists her inbox. Halima declines Aisha's guest stay. Aisha asks for a late-night permission. Halima lists the permission queue and sees it. Fatima scans Aisha back in. Aisha lists, reads home, filters `needs_action`, marks her late row read, and marks an unknown row. Aisha deletes her token; Halima approves the permission. |
| Expected response | 401, then 422 for each bad token and platform; registrations return 204 and the shared token moves to Aisha; Sara's delete of it changes nothing. The first summary sends three pushes (Aisha "You are late" badge 1 with her row id; Sara and Halima "Resident late" badge 3 with `resident_late:<outing>`); the second sends none. Her late row needs action. The decline pushes Aisha "Guest stay for Noor Khan declined" badge 2. The request pushes Sara "New request" badge 4 and does not push Halima. Halima's queue includes that permission. The return scan sends nothing new; her late row is `returned` by Fatima Khan, the guest-stay row `declined` by Halima Begum; home count 2; `needs_action` empty; one read returns `{"unread_count":1}`; the unknown row 404. After sign-out, Halima's approval is `approved` and no push is sent. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/shared/devices/tests/artifacts/push-messages.json` (generated ids replaced) |

### `push-expo` Expo push API answers

| Field | Content |
|---|---|
| Test | `backend/app/shared/devices/tests/test_push.py` (`test_expo_tickets_name_dead_tokens`, `test_expo_failure_never_raises`, `test_expo_driver_refused_outside_production`) |
| Purpose | The Expo HTTP API cannot be called from a test, so the ticket handling is checked in isolation against a recorded Expo response body. |
| Actor | System job: push delivery. |
| Preconditions | An httpx mock transport stands in for `https://exp.host/--/api/v2/push/send`. |
| Action | Send three messages and answer with tickets ok, `DeviceNotRegistered`, and `MessageTooBig`. Then answer 500, a non-JSON body, and a read timeout. Build settings with `PUSH_DRIVER=expo` outside and inside production. |
| Expected response | Only the `DeviceNotRegistered` token is returned for deletion and the request went to the Expo URL. Each failure returns no tokens and raises nothing. The expo driver is refused outside production and accepted in production. |
| Failure cases | Expo down (5xx); a body that is not JSON; a timeout; a ticket error other than `DeviceNotRegistered` (logged, token kept); the live driver on a non-production process (refused at startup). |
| Artifact | None; the recorded Expo body is in the test file. |

### `notifications-upgrade` Inbox upgrade on a live hall

| Field | Content |
|---|---|
| Test | `backend/tests/test_migrate.py` (`test_notifications_upgrade_keeps_her_inbox_and_quiets_the_past`) |
| Purpose | The notifications migration keeps every existing decision row, leaves no staff member with an empty mark-all instant, and gives a resident who is already late a read late row, so the deploy sends no burst of late pushes. |
| Actor | System job: startup migration. |
| Preconditions | A hall migrated through 0017 with the `permission-queue` people, the `late-returns` outings, and one stored permission decision row. |
| Action | Run the remaining migrations. |
| Expected response | Her decision row is now `permission_decided` with the same record and still unread; Aisha's current late outing has a `resident_late` row that is read; no staff row has an empty `notifications_read_at`. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | None; the expected rows are in the test. |

### `staff-search` Staff search and sort

| Field | Content |
|---|---|
| Test | `backend/app/staff/register/tests/test_staff_search.py` |
| Purpose | `q` on the permission queue and guest stays, `block_id` on guest stays, `order=departure` on permissions, and `state=out`, `order=back_by`, `outing_type`, and `block_name` on the register. |
| Actor | A warden. |
| Preconditions | Same records as `staff-notifications`; Aisha is marked outside. |
| Action | `GET /api/v1/permissions` with `q` by name, by room, and a quote-and-comment string, and `order=departure`; `GET /api/v1/guest-stays` with `q` by guest and host name and `block_id`; `GET /api/v1/register/residents` with `state=out` and `order=back_by`; `q` longer than 80 characters. |
| Expected response | Each id list matches the artifact. The quote string matches nothing and is not run as SQL. The out row is Aisha, `outing_type` ordinary, state late. An 81-character `q` returns 422. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/staff/register/tests/artifacts/staff-search.json` |


### `like-search` Search treats underscore and percent as characters

| Field | Content |
|---|---|
| Test | `backend/app/staff/register/tests/test_like_search.py` |
| Purpose | Register, staff inbox, office resident search, the permission queue, and guest stays escape `%` and `_` in LIKE, so those characters match only rows that contain them. |
| Actor | A warden, and the provost for the office list. |
| Preconditions | The `permission-queue` people and pending permissions, plus two pending guest stays. Aisha's name is `Ann_Lee`. Zara's name is `Pam%Poe`. Clock 2026-09-30T13:00:00Z. |
| Action | `GET /api/v1/register/residents`, `GET /api/v1/register/notifications`, `GET /api/v1/admin/residents`, `GET /api/v1/permissions`, and `GET /api/v1/guest-stays`, each with `q=_` and with `q=%`. |
| Expected response | `q=_` returns only Ann_Lee (and her permission and guest stay). `q=%` returns only Pam%Poe (and her permission and guest stay). Neither query returns the other resident. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | None. The test states each id set. |

### `resident-history` Own finished and unused history

| Field | Content |
|---|---|
| Test | `backend/app/residents/home/tests/test_history.py` |
| Purpose | A resident reads one history row per ordinary outing, late-night permission, home-going permission, or guest stay that is finished or unused, and one row per guest-stay decision notice she holds. Newest `ended_at` first. Optional `kind`, one Asia/Kolkata hall date `on`, or a `from` and `to` range. No page control and no status field. |
| Actor | A resident. A gate account is refused. |
| Preconditions | The hall from `hall-created` exists. The clock is frozen at 2026-09-30T13:00:00Z, which is 30 September 2026 in Asia/Kolkata. Aisha Khan is an active resident, username `24-GLLB-118`. Fatima Khan is active gate staff. Sara Malik is an active warden. Maryam Siddiqui is another active resident. |
| Action | `GET /api/v1/me/history` with no token, as Fatima, then as Aisha when empty; again after the seeded rows exist; with `kind=all`, `kind=outing`, `kind=late_night`, `kind=home_going`, and `kind=guest_stay`; with `on` on a start day, a middle day, an end day, the day outside a span, and the hall day of a gate return whose UTC date is the day before; with `kind` and `on` together, and with `from` and `to`. Walk the full list two rows at a time with `limit` and `cursor`, and send a bad cursor. A second seed holds twenty-three rows across kinds and dates, including two guest-stay decision notices that share an `ended_at` with their stay; the full list, each `kind`, `on`, `from` and `to`, and `kind` with `on` return the same rows in the same order, and the list walks three at a time and the guest-stay subset two at a time. A direct call with `limit=2` proves each source query returns at most three rows. |
| Expected response | No token returns 401 `unauthenticated`. Gate returns 403 `forbidden`. Empty is `{ "items": [] }`. The full list is the twelve rows in the test, newest `ended_at` first. A finished outing uses gate exit and return times and the two staff names, with `unused` false. An unused outing whose planned return has passed, including one stored as cancelled, uses the planned leave and planned return, with both recorder names null and `unused` true. A cancelled plan whose return is still in the future is the same unused row. An exit with no return is absent even though the planned return has passed. A future plan she has not cancelled is absent. An expired late-night permission, a cancelled late-night permission, a rejected late-night permission, and an approved home-going permission whose window has ended are unused rows on the permission window. A completed late-night permission is `unused` false on that same window, and names the gate staff from its outing. A pending, still-open approved, or in-use permission is absent. An approved guest stay whose dates ended without an arrival, and a rejected guest stay, have `who` set to the guest name, `place` null, and `unused` true. A departed guest stay is `unused` false on the stay dates, with both recorder names null. A stay still inside its dates, and an arrived stay that has not departed, are absent. Another resident's outing is absent. `kind=all` matches the unfiltered list. `on` matches the hall calendar day of `started_at`, of `ended_at`, or a day between them. Omitting `on` does not filter by date. The reads do not add an audit entry beyond sign-in. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | None. The test states each row. |


### `resident-hall-pass` Hall pass inside the outing window

| Field | Content |
|---|---|
| Test | `backend/app/residents/hall_pass/tests/test_hall_pass.py` |
| Purpose | A resident reads the hall-pass QR for one outing. The code is her permanent token. It is returned only inside the show window. The gate scan still decides the movement. |
| Actor | A resident. Gate and warden accounts are refused. |
| Preconditions | The hall from `hall-created` exists. The clock is frozen at 2026-09-30T13:00:00Z. Aisha Khan is an active resident, username `24-GLLB-118`, room B-204, hall-pass token `bsj:v1:test-resident-hall-pass`. Fatima Khan is active gate staff. Sara Malik is an active warden. |
| Action | `GET /api/v1/me/hall-pass` with no token, as Fatima, as Sara, then as Aisha with no outing. Store a planned ordinary outing that starts at 7:30 PM and read again. Move that start to 6:34 PM and read again. |
| Expected response | No token returns 401 `unauthenticated`. Gate and warden return 403 `forbidden`. With no outing, Aisha's call matches `hidden`: `qr_payload` is null, `qr_visible` is false, `outing_type` and `permission_id` are null, and `place`, `starts_at`, and `expected_return_at` are null. The later start matches `waiting`: the outing id and window are set, `qr_payload` is still null, and `place`, `starts_at`, and `expected_return_at` are the stored outing lines. The start inside the 30-minute lead matches `showing`: `qr_payload` is the stored `qr_token`, and those three lines are still the outing's place, leave, and return. The read does not change the token and does not add an audit entry beyond sign-in. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/residents/hall_pass/tests/artifacts/resident-hall-pass.json` |


### `guest-stays-resident` Own guest stay applications

| Field | Content |
|---|---|
| Test | `backend/app/residents/guests/tests/test_lifecycle.py` |
| Purpose | A resident applies for a guest stay (lead days and inclusive length from hall settings), lists and reads her own, edits only while pending and before arrival (the stay stays pending), and cancels while pending or approved before arrival. An approved stay and a stay after arrival cannot be edited. Another resident's stay is not visible. |
| Actor | A resident. A gate account is refused. |
| Preconditions | The hall from `hall-created` exists. The clock is frozen at 2026-09-30T13:00:00Z (hall date 30 September 2026). Aisha Khan is an active resident in B-204. Maryam Siddiqui is another active resident. Fatima Khan is active gate staff. Sara Malik is an active warden (used only to seed an approved stay and an arrived stay in the fixture). Hall settings keep `guest_min_lead_days` 1 and `guest_max_inclusive_days` 7. |
| Action | `POST/GET /api/v1/me/guest-stays`, `GET/PATCH /api/v1/me/guest-stays/{id}`, `POST .../cancel` with no token, as Fatima, then as Aisha: refuse start on today and over-long stays; submit a valid stay; list and get; cancel pending; submit again and cancel; cancel a seeded approved stay before arrival; refuse cancel after arrival; refuse get/cancel of Maryam's stay. Also `GET` three seeded approved stays that have not arrived: paid from 30 September through 2 October, unpaid on those dates, and paid from 20 September through 28 September. |
| Expected response | No token returns 401 `unauthenticated`. Gate returns 403 `forbidden`. Request and response stay fields are `guest_start_date` / `guest_end_date`. Start on today's hall date, end before start, and inclusive length over 7 return 422 `validation_error`. A valid apply returns 201 `pending` / `unpaid` / bucket `pending`, `guest_identity_provided` false, and matches `submitted` in the artifact (apart from the new id). Own list is newest first and each list item is a GuestStaySummary card (no reason, decision note, or staff recorder ids). Get by id returns the full GuestStay (`decided_by`, `arrived_recorded_by`, and `departed_recorded_by` are staff user UUIDs or null, not display names). On a new stay she hosts alone, `decisions` is empty, `roommate_approval_required` and `waiting_on_roommate` are false, and `waiting_on_provost` is true. Get another host's id returns 404. PATCH of her own pending stay, before arrival, with all five fields returns 200 and the stay stays `pending` (decision empty, payment unchanged). PATCH of an approved stay returns 409 `not_editable` and leaves it approved. PATCH after arrival returns 409 `not_editable`, including when the stay is still pending and when only a date is sent. PATCH on rejected returns 409 `not_editable`. Cancel pending or approved (before arrival) returns 200 `cancelled`. Cancel after arrival, or cancel a terminal stay, returns 409 `not_cancellable`. Audit gains `guest_stay.submitted`, `guest_stay.edited`, and `guest_stay.cancelled` for the resident's own actions. A paid approved stay that has not arrived, from 30 September 2026 through 2 October 2026, is bucket `expected`. The same dates unpaid are bucket `not_expected`. A paid approved stay that has not arrived, from 20 September 2026 through 28 September 2026, is bucket `not_expected`. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/residents/guests/tests/artifacts/guest-stays-resident.json` |


### `guest-stay-identity-document` A guest stay needs the guest's identity document

| Field | Content |
|---|---|
| Test | `backend/app/residents/guests/tests/test_identity_document.py` |
| Purpose | Applying stores a pending stay without telling roommates or staff. The host then uploads the guest's identity document. Until that file exists, a roommate or hall-office decision and a gate arrival are refused. The host, a warden, or the provost can read the file. A roommate and gate staff cannot. |
| Actor | The host uploads. A roommate and a warden try to decide. Gate staff try to record arrival. |
| Preconditions | The hall from `hall-created` exists. The clock is frozen at 2026-09-30T13:00:00Z. Aisha Khan and Zaynab Ali are active residents in B-204. Sara Malik is an active warden. Fatima Khan is active gate staff. |
| Action | Aisha applies for a stay, then a roommate and Sara try to decide it. Aisha uploads a GIF, a bad kind, then a passport PDF. Zaynab and Fatima try to read the file. Aisha and Sara download it. Aisha uploads the same stay again. A separate approved paid stay covering today has its file removed, Fatima tries to record arrival, Aisha uploads the file, and Fatima records arrival. |
| Expected response | Apply returns 201 with `guest_identity_provided` false. No roommate inbox row and no `guest_stay_requested` push yet. The stay is absent from the roommate waiting list and from the staff pending bucket. Both decisions return 409 `identity_document_required`. A GIF is 415 `unsupported_media_type`. A bad kind is 422 `validation_error`. The PDF is 201 and matches the artifact, with `uploaded_by` Aisha, and no file bytes. `guest_identity_provided` is then true. The host list body does not contain the file. Zaynab receives 404 `not_found`. Fatima receives 403 `forbidden`. Aisha's download and Sara's download are the PDF bytes, `Cache-Control: private, no-store`, and `Content-Disposition` `guest-identity-<id>.pdf`. The replacement is 200 and does not add another roommate request. Arrival without the file returns 409 `identity_document_required`. After the upload, arrival returns 200. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/residents/guests/tests/artifacts/guest-stay-identity-document.json` |


### `guest-stay-roommates` Required roommates on the host's room

| Field | Content |
|---|---|
| Test | `backend/app/residents/guests/tests/test_decisions_logic.py` |
| Purpose | Required roommates are the other active residents on the host's room; empty when alone. Two active roommates are both required. |
| Actor | None (pure). |
| Preconditions | The hall from `hall-created` exists. Aisha Khan, Zaynab Ali, and Nadira Qureshi are active residents in B-204. Hiba Noor is a suspended resident still assigned to B-204. Maryam Siddiqui is an active resident alone in B-205. |
| Action | Ask for the active roommates of Aisha, of Zaynab, of Nadira, of Maryam, and of a resident id that is not on file. |
| Expected response | Aisha's roommates are Zaynab's user id and Nadira's user id, in user-id order. Zaynab's roommates are Aisha and Nadira. Nadira's roommates are Aisha and Zaynab. Maryam's list is empty. The unknown id returns an empty list. Hiba is on no list. |
| Failure cases | A resident on another room is not a roommate. A suspended resident on the host's room is not a roommate. The host is not included in her own list. An unknown host id returns an empty list and raises nothing. |
| Artifact | none |


### `guest-stay-decision-records` A decision promotes or rejects the stay

| Field | Content |
|---|---|
| Test | `backend/app/residents/guests/tests/test_decisions_logic.py` |
| Purpose | Recording a roommate or provost yes or no keeps that row. The stay stays pending until every roommate on the room now, and a provost, have approved. Either no rejects it at once. A roommate's no leaves the staff decision empty. A provost's no, or the yes that completes approval, records that provost. A roommate who moves out no longer counts, and her row stays. Editing the stay does not remove decisions. |
| Actor | None (domain). The roommate and the provost are the people named on the rows. |
| Preconditions | The hall from `hall-created` exists. Aisha Khan hosts from B-204, with Zaynab Ali and Nadira Qureshi active on that room and Hiba Noor suspended there. Maryam Siddiqui is alone in B-205. Halima Begum is provost. B-206 is empty so a roommate can be moved. A pending unpaid stay is stored for the case. |
| Action | Record decisions through the domain function, in these orders: Zaynab approves alone; Zaynab then Halima approve; Halima then Zaynab approve; Zaynab rejects; Halima rejects with no roommate yes yet; Halima approves Maryam's stay; both Zaynab and Nadira must approve with Halima; Zaynab approves, moves to B-206, Nadira moves into B-204, then Halima and Nadira approve. The same person and role records a second decision. The host fields of a stay are edited after a decision. A cancelled stay and a missing stay are offered a decision. A stored decision row is deleted and edited. After Zaynab and Halima have both approved, the provost ends Zaynab's residency. Separately, Halima approves first while Zaynab is still required, then Zaynab is offboarded so the stay is re-checked. Separately, Halima approves first, then Aisha moves alone into B-206 so her stay is re-checked on the new room. |
| Expected response | Zaynab's yes alone leaves the stay pending, with no staff decision, and one approved roommate row. Halima's later yes approves it, sets `decided_by` and `decided_at` to Halima and that later instant, and stores her note on the stay. Halima's yes first leaves the stay pending with an empty staff decision; Zaynab's later yes approves it and names Halima, at Zaynab's instant, with Halima's note. Zaynab's no sets the stay rejected and leaves `decided_by` and `decided_at` empty; her note stays on the decision row. Halima's no sets the stay rejected and records Halima, that instant, and her note. Maryam's stay, with no roommate, is approved by Halima alone. With both roommates still on the room, one roommate yes and Halima's yes leave the stay pending until the other roommate approves. After Zaynab has approved and left, the stay stays pending until Nadira and Halima have both approved; Zaynab's row is still there. After the stay is approved and the last required roommate is offboarded, the stay stays `approved` and an empty roommate list still counts as approved. When Halima has already said yes and the only required roommate is then offboarded, the stay becomes `approved` with `guest_stay.approved` audit and a host `guest_stay_decided` notice. When the host moves alone into an empty room after Halima's yes, refreshing the new room approves the stay the same way; refreshing only the vacated room does not. |
| Failure cases | The same person and role a second time raises a duplicate-decision error, adds no row, and leaves the stay pending. A stay that is not pending raises a not-pending error and adds no row. A missing stay raises a not-found error and adds no row. Deleting a decision row is refused, and editing one is refused. The host edit does not call a clear, and the decision row remains. |
| Artifact | none |


### `guest-stays-staff` Staff guest stay queue, decision, and payment

| Field | Content |
|---|---|
| Test | `backend/app/residents/guests/tests/test_staff_queue.py` |
| Purpose | A warden or the provost lists guest stays filtered by derived bucket (`in_hall` is the dining set and includes `should_have_left`). By default the list omits terminal buckets `cancelled` and `rejected`; `include_terminal=true` includes them. An explicit `bucket=cancelled` or `bucket=rejected` returns that subset without the flag. Reads one stay. A warden or the provost approves or rejects while pending. The hall-office decision row keeps `role` `provost`. Either marks payment paid or unpaid before arrival on pending or approved stays, recording a free-text `payment_note` for off-system proof when marking paid. |
| Actor | A warden lists, decides, and marks payment. The provost may call the same routes. Gate and resident accounts are refused. |
| Preconditions | The hall from `hall-created` exists. The clock is frozen at 2026-09-30T13:00:00Z. Seeded stays cover pending, upcoming, in-hall, should-have-left, departed, rejected, and cancelled. Fatima Khan is gate staff. Sara Malik is warden. Halima Begum is provost. |
| Action | `GET /api/v1/guest-stays` (default, `include_terminal=true`, and with `bucket`), including `bucket=approved` (a stay status, not a GuestBucket), `GET /api/v1/guest-stays/{id}`, `POST .../decision`, `POST .../payment` with no token, as Fatima, as Aisha, then as Sara; as Halima read upcoming once. Payment paid sends a non-empty `payment_note`; paid without a note is refused; unpaid clears the note. |
| Expected response | No token returns 401. Gate and resident return 403. Default list excludes cancelled and rejected ids; `include_terminal=true` includes them; `bucket=rejected` and `bucket=cancelled` return those subsets without the flag. `bucket=approved` returns 422 `validation_error` with "The request is not valid." List items are GuestStaySummary cards; GET by id returns the full GuestStay including `payment_note`. Pending bucket matches the artifact id order. `bucket=in_hall` includes in-hall and should-have-left; `should_have_left` is that subset alone. The hosts in this fixture have no other active resident in their rooms, so the hall-office yes approves the stay. Sara's approve with an empty note stores `approved` unpaid and clears the note; `decided_by` is her user id; the decision row `role` stays `provost` and `actor_user_id` is hers. A second decision returns 409 `not_pending`. Gate is refused on the decision. A resident edit after arrival returns 409 `not_editable` and leaves the stay approved. Gate may still record departure of that approved stay. Reject stores the note. Marking paid without `payment_note` (or with only whitespace) returns 422 `validation_error`. Payment paid with a note then unpaid on an approved stay before arrival succeeds; unpaid clears `payment_note`, the payment staff fields, and any payment evidence. Payment on pending with a note succeeds; payment after arrival or on departed/rejected returns 409 `payment_locked`. Audit records `guest_stay.approved`, `guest_stay.rejected`, `guest_stay.payment_marked`, and `guest_stay.departed`. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/residents/guests/tests/artifacts/guest-stays-staff.json` |


### `guest-stay-provost-waits` Provost approval waits for a roommate

| Field | Content |
|---|---|
| Test | `backend/app/residents/guests/tests/test_staff_queue.py` |
| Purpose | A hall-office yes on a guest stay approves it only when no roommate is still required. While a roommate must still decide, the stay stays pending, that yes is kept with `role` `provost`, and the host is not told the stay is approved. A hall-office no still rejects it at once. |
| Actor | Sara records the hall yes while a roommate is still required. Halima approves a stay with no roommate and rejects another. |
| Preconditions | The hall from `hall-created` exists. The clock is frozen at 2026-09-30T13:00:00Z. Aisha Khan and Zaynab Ali are active residents in B-204. Maryam Siddiqui is an active resident alone in B-205. Halima Begum is provost. Sara Malik is warden. Three pending unpaid stays are stored: one hosted by Aisha, one hosted by Maryam, and a second hosted by Aisha. |
| Action | `POST /api/v1/guest-stays/{id}/decision` as Sara, then as Halima. Sara approves Aisha's first stay with a note, then tries that stay again. Halima approves Maryam's stay with an empty note and rejects Aisha's second stay with a note. |
| Expected response | Sara's yes on Aisha's first stay returns 200 with `status` `pending`, bucket `pending`, unpaid, and an empty staff decision (`decided_by` and `decision_note` null). One decision row is stored for Sara with `role` `provost`, approved, with her note and the frozen instant. No roommate row is stored. The host has no `guest_stay_decided` notice, and the audit log has no `guest_stay.approved` for that stay. Sara deciding that stay again returns 409 `already_decided` and adds no row. Halima's yes on Maryam's stay returns 200 `approved`, unpaid, bucket `upcoming`, `decided_by` Halima, note cleared, one provost decision row, one host notice `guest_stay_decided` / `approved`, and audit `guest_stay.approved`. Halima's no on Aisha's second stay returns 200 `rejected` with the note, `decided_by` Halima, one rejected provost row, one host notice `guest_stay_decided` / `rejected`, and audit `guest_stay.rejected`. Stored rows match `guest-stay-provost-waits.json`. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/residents/guests/tests/artifacts/guest-stay-provost-waits.json` |


### `guest-stay-roommate-decide` A roommate lists stays awaiting her and decides

| Field | Content |
|---|---|
| Test | `backend/app/residents/guests/tests/test_roommate_decide.py` |
| Purpose | A current roommate sees the host's pending guest stays she has not yet decided, and records her yes or no. Her yes leaves the stay pending until the provost has also approved. Her no rejects it and leaves the staff decision empty. |
| Actor | The roommate. The host applies. The provost records the hall yes. Gate staff and a resident on another room are refused. |
| Preconditions | The hall from `hall-created` exists. The clock is frozen at 2026-09-30T13:00:00Z. Aisha Khan hosts from B-204. Zaynab Ali is an active resident in B-204. Hiba Noor is suspended and still assigned to B-204. Maryam Siddiqui is an active resident alone in B-205. Halima Begum is provost. Fatima Khan is gate staff. B-206 is empty. Three pending unpaid stays are hosted by Aisha, newest first, plus Maryam's pending stay and one stay of Aisha's that is already approved. |
| Action | `GET /api/v1/me/guest-stays/awaiting-my-approval` with no token, as Fatima, as Aisha, as Maryam, and as Zaynab, including `limit` and `offset`. `POST /api/v1/me/guest-stays/{id}/roommate-decision` as Fatima, as Zaynab on Maryam's stay, on a missing id, and on the already approved stay. Zaynab approves Aisha's newest stay with a note, then decides it again. Halima approves the next stay. Zaynab approves that stay with a blank note. Zaynab rejects the third stay with a note. Aisha applies for another stay and stores the guest identity document while Zaynab's phone is registered. Zaynab then moves to B-206 and lists and decides again. |
| Expected response | No token returns 401 `unauthenticated`. Gate returns 403 `forbidden`. Aisha's list and Maryam's list are empty. Zaynab's list is the three pending stays, newest first, each a GuestStaySummary card with host name Aisha Khan and room B-204. Maryam's stay and the already approved stay are absent. A page of one matches that order. Zaynab deciding Maryam's stay returns 403 `forbidden`. A missing id returns 404 `not_found`. The approved stay returns 409 `not_pending`. Zaynab's yes on the newest stay returns 200 `pending` with an empty staff decision, one roommate row, a host notice `guest_stay_roommate_decided` / `approved`, her own notice `guest_stay_roommate_recorded` / `approved`, no `guest_stay_decided` notice, and no `guest_stay.approved` audit. The host's GET of that stay lists one decision: role `roommate`, actor Zaynab Ali, `approved`, her note, and the frozen instant; `roommate_approval_required` is true, `waiting_on_roommate` is false, and `waiting_on_provost` is true. It leaves her list. Deciding it again returns 409 `already_decided` and adds no row. Halima's yes leaves that stay pending and does not tell the host. Zaynab's later yes returns 200 `approved`, bucket `upcoming`, `decided_by` Halima, the provost's note on the stay, both decision rows, the host notices `guest_stay_decided` / `approved` and `guest_stay_roommate_decided` / `approved`, her own `guest_stay_roommate_recorded` / `approved`, and audit `guest_stay.approved`. The host's GET of that stay lists Halima Begum's provost yes, then Zaynab Ali's roommate yes, and both waiting flags are false. Hiba's suspended seat does not block that approval. Zaynab's no returns 200 `rejected` with an empty staff decision, her note on the decision row, the host notices `guest_stay_decided` / `rejected` and `guest_stay_roommate_decided` / `rejected`, her own `guest_stay_roommate_recorded` / `rejected`, and audit `guest_stay.rejected`. The host's GET of that stay lists Zaynab Ali's roommate no, and both waiting flags are false. Aisha's new application is on Zaynab's list, writes Zaynab one `guest_stay_roommate_requested` inbox row, and sends Zaynab one push whose body is "Your roommate has requested a guest stay", whose `notification_id` is that inbox row, and whose subtitle is "Noor Khan, 02 October 2026 to 04 October 2026". After Zaynab moves to B-206 that list is empty and deciding the new stay returns 403 `forbidden`. Stored rows match `guest-stay-roommate-decide.json`. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/residents/guests/tests/artifacts/guest-stay-roommate-decide.json` |


### `guest-stay-notices` Roommate and host hear a guest-stay decision

| Field | Content |
|---|---|
| Test | `backend/app/residents/notifications/tests/test_guest_stay_notices.py` |
| Purpose | Applying for a guest stay writes one inbox row for each current roommate. Her yes tells the host and leaves a lasting row for her. Both lines stay on History. When the provost's yes completes the stay, the host still receives the existing provost decision line. |
| Actor | The host applies. Each roommate decides. The provost records the hall yes. |
| Preconditions | The hall from `hall-created` exists. The clock is frozen at 2026-09-30T13:00:00Z. Aisha Khan hosts from B-204. Zaynab Ali and Nadira Qureshi are active residents in that room. Halima Begum is provost. |
| Action | Zaynab and Nadira register push tokens. Aisha applies for a stay for Noor Khan, 2026-10-02 to 2026-10-04, and stores a passport for that guest. Aisha and Zaynab register tokens, Zaynab approves, and those decision pushes are read. Halima approves while Nadira has not. Nadira then approves. Each person reads `GET /api/v1/me/notifications` and `GET /api/v1/me/history`. |
| Expected response | After the application and the guest identity document, Zaynab and Nadira each have one unread `guest_stay_roommate_requested` row for that stay, with guest name Noor Khan, those dates, host name Aisha Khan, and `needs_action` true. Each receives her own push: body "Your roommate has requested a guest stay", subtitle "Noor Khan, 02 October 2026 to 04 October 2026", and `notification_id` equal to her inbox row. Aisha's inbox is empty. After Zaynab's yes the stay stays `pending`. Aisha has one `guest_stay_roommate_decided` row, outcome `approved`, actor name Zaynab Ali, and a push whose body is "Your roommate Zaynab Ali approved the guest stay" with that row's id. Zaynab has a `guest_stay_roommate_recorded` row, outcome `approved`, host name Aisha Khan, a push whose body is "You approved Aisha Khan's guest stay" with that row's id, and her request row no longer needs action. Both decision pushes use the same date subtitle. History for Aisha and for Zaynab each includes that decision line: kind `guest_stay`, who Noor Khan, and the same names. Halima's yes while Nadira has not decided leaves the stay `pending` and writes no `guest_stay_decided` row. Nadira's yes approves the stay. Aisha then has `guest_stay_decided` / `approved` decided by Halima Begum, and two `guest_stay_roommate_decided` rows, for Zaynab Ali and Nadira Qureshi. Her history keeps the provost line and both roommate lines. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | none |


### `guest-payment-evidence` Optional guest payment evidence upload

| Field | Content |
|---|---|
| Test | `backend/app/residents/guests/tests/test_payment_evidence.py` |
| Purpose | A warden or the provost may optionally upload, replace, download, or clear a JPEG/PNG/PDF receipt on a guest stay while payment is mutable. Evidence is never required to mark paid. Marking unpaid clears evidence. |
| Actor | A warden. The provost may call the same routes. Gate and resident accounts are refused. |
| Preconditions | The hall from `hall-created` exists. The clock is frozen. An approved unpaid stay before arrival is seeded. |
| Action | `POST /api/v1/guest-stays/{id}/payment/evidence` with multipart field `evidence`; `GET` and `DELETE` the same path; mark paid without evidence; mark unpaid after upload; refuse after arrival and for disallowed types/size. Send a `Content-Length` well above 2 MiB and do not offer a body. Send a multipart body with no `Content-Length` whose file is over 2 MiB, in 256 KiB chunks. |
| Expected response | No token returns 401. Gate and resident return 403. Warden and provost may upload. A JPEG, PNG, or PDF round-trips as the same bytes. A PNG sent as `image/jpeg` is stored as `image/png`. Download sends `Cache-Control: private, no-store`, `X-Content-Type-Options: nosniff`, and `Content-Disposition: attachment` with the name `payment-evidence-<stay id>.<ext>`. A path in the filename is stripped. A second upload replaces the first blob. DELETE then GET is 404 and leaves `payment_status` unchanged. Marking unpaid removes the blob. After arrival returns 409 `payment_locked`. Wrong magic bytes return 415 `unsupported_media_type`. More than 2 MiB returns 413 `payload_too_large` with field `evidence`. A `Content-Length` above the file limit returns that 413 before the body is read. A chunked body over 2 MiB returns the same 413 and stops before the last chunk. Exactly 2 MiB is stored and returned unchanged. An empty or truncated file returns 422 `validation_error`. Metadata without a blob row returns 404. Staff and resident lists do not include the bytes and their queries do not name the blob table. Migration `0019` clears the five legacy evidence columns where a file had been recorded, leaves `payment_evidence_path` on the table, and leaves the audit row. Audit records `guest_stay.payment_evidence_uploaded` and `guest_stay.payment_evidence_cleared`. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/residents/guests/tests/artifacts/guest-payment-evidence.json` |

### `outing-types` Which outing she can use now, at the gate and on the phone

| Field | Content |
|---|---|
| Test | `backend/app/staff/gate/tests/test_outing_types.py` |
| Purpose | One rule decides the outing a resident can use now, for the gate scan and `GET /api/v1/me/hall-pass`: ordinary plans, late-night and home-going permissions, and an outside resident. The gate enforces the window. An overlapping permission beats an ordinary plan. Approval refuses an overlapping permission. A late return on a permission is marked late and noticed. |
| Actor | Gate staff (scan), a resident (hall pass), a warden (decision, late returns). |
| Preconditions | The hall from `hall-created` exists. The clock is moved by the test. `permission_lead_minutes` is 30. Aisha Khan is an active resident with the hall-pass code `bsj:v1:test-resident-hall-pass`, inside. Fatima Khan is gate staff and Sara Malik is a warden. Plans and permissions are stored directly. |
| Action | Ordinary plan starting 8:00Z: hall pass and scan at 7:00Z, then at 7:31Z. Approved late-night and home-going permission 15:00Z to 17:00Z: hall pass and scan at 14:00Z, then at 14:40Z, then while outside. Late-night permission used at 15:00Z, scanned back at 17:40Z. A permission and an ordinary plan open together. A plan with no start. Two overlapping permissions, one pending, decided as a warden. Back-to-back permissions. |
| Expected response | Before the lead: `qr_visible` false, `qr_payload` null, `qr_visible_from` set, `outing_type` and `permission_id` named, and the scan returns 409 `outing_not_yet_open` (ordinary) or `permission_not_yet_valid` (permission). Inside the window: the QR is shown with that `outing_type`, and the scan records the exit. Outside: the QR stays visible past the permission window. The late return is `late`, no guardian message is stored for a first late, the permission is `completed`, and the warden's late-returns list has the outing. When a permission and an ordinary plan are both open, the hall pass and the exit use the permission, and the plan stays `planned`. A plan with no start is shown until it ends. Approving an overlapping permission returns 409 `permission_overlap` and leaves it `pending`; rejecting it is allowed. A permission that starts when the other ends is approved. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | none |

### `suspension-outside` Suspension keeps outside visible and allows return

| Field | Content |
|---|---|
| Test | `backend/app/staff/gate/tests/test_suspension_outside.py` |
| Purpose | Suspending a resident who is outside leaves presence and the open outing unchanged, keeps her on register outside/late counts and lists, allows the return scan, and blocks a new exit until reinstatement. Duplicate-scan and unknown-QR safeguards stay. |
| Actor | Gate staff, warden (register), provost (suspend/reinstate). |
| Preconditions | The hall from `hall-created` exists. Clock starts at 2026-09-30T12:00:00Z. Aisha Khan is active with a planned ordinary outing. Duplicate window starts at 0 seconds. |
| Action | Exit scan. With a 45-second duplicate window, rescan and scan an unknown QR. Restore a 0-second window. Suspend. Read register summary and outside list. Move just past grace; read late counts/list. Return scan while suspended. Attempt exit while suspended with a new plan. Reinstate and exit. |
| Expected response | Duplicate scan returns 409 `duplicate_scan`. Unknown QR returns 404 `unknown_hall_pass`. After suspend she remains outside once in the outside count/list; after grace once in late. Return while suspended is `return_recorded`; account stays suspended and presence is inside. Exit while suspended returns 409 `resident_suspended` with no outside outing. After reinstate, exit succeeds. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | none |

### `gate-scans` Hall-pass scan and recent gate activity

| Field | Content |
|---|---|
| Test | `backend/app/staff/gate/tests/test_scans.py` |
| Purpose | Gate (or warden/provost) scans a hall pass to record an ordinary exit or return (discriminated envelope: exit nests `outing` with `recorded_at` and `lateness`, and no `return_timeliness`; return nests `return_record` with `return_timeliness` `on_time`|`within_grace`|`late` plus `recorded_at`/…; no envelope `recorded_at`), refuses unknown passes and scans with no usable plan, refuses a second scan inside the duplicate window, and lists recent exit/return activity newest first. Tied lines keep one order so a later page does not repeat or skip. |
| Actor | Gate staff. Warden may read activity. Resident is refused on scan. |
| Preconditions | The hall from `hall-created` exists. Clock starts at 2026-09-30T12:00:00Z (inside summer ordinary hours). Aisha Khan is an active resident with hall-pass `bsj:v1:test-resident-hall-pass`, inside. Fatima Khan is gate staff. Sara Malik is warden. |
| Action | `POST /api/v1/gate/scans` and `GET /api/v1/gate/activity` with no token, as Aisha, as Fatima (unknown QR; no plan; plan then exit with bare token; duplicate; return after 60s), then activity as Fatima and Sara. `GET /api/v1/gate/activity/export` with no token and as Fatima with `event=return`. |
| Expected response | No token returns 401. Resident returns 403. Unknown QR returns 404 `unknown_hall_pass`. No plan returns 409 `no_outing_planned` with name/room details. Exit returns 200 `exit_recorded` with envelope keys only `outcome`, `full_name`, `room_label`, `message`, plus nested `outing` (movement fields including `outing_type` and `lateness` `on_time`, and `recorded_at`; no bare `type`, no `is_late`, and no `return_timeliness`); no top-level `recorded_at`/`return_record`. Immediate rescan returns 409 `duplicate_scan`. After the window (return at 12:01Z, expected 12:30Z, grace 13:00Z), return returns 200 `return_recorded` with nested `return_record` (`recorded_at`, `return_timeliness` `on_time`, `returned_at`, `return_recorded_by_name`, `outing_type` `ordinary`, `place` `Maulana Azad Library`, `expected_return_at` 12:30Z, `minutes_late` 0; no booleans and no `status`); no `outing`. A second run returns at 13:45:30Z, past grace: `return_timeliness` `late` and `minutes_late` 75, counted from `expected_return_at`. Activity total 2 with events return then exit. Each resident activity line has `resident_name` and `room_label` set and `guest_name`, `host_name`, and `host_room_label` null. Warden can read activity. Export without a token returns 401; filtered return export is `text/csv` with the activity header and one Aisha Khan return row. Audit gains `outing.exit` and `outing.return`. A permission exit that would end when another outing ends returns 409 `return_already_planned` and inserts no outside outing. Two exits at the same instant for two residents with the same name stay in outing-id order: limit 1 returns the lower id's `room_label` first, and the next page returns the other room. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/staff/gate/tests/artifacts/gate-scans.json` |









### `gate-guests` Gate guest list, arrival, and departure

| Field | Content |
|---|---|
| Test | `backend/app/staff/gate/tests/test_guests.py` |
| Purpose | Gate (or warden/provost) lists guests expected today or currently in the hall on a timing-based bucket, optionally filters by `payment_status` (`paid` or `unpaid`; omit returns every guest in the bucket), records arrival when the stay is approved, paid, and within dates, and records departure for a guest still dining (including after the end date). Arrival and departure flashes return `recorded_by` (staff display name) and a movement time (`arrival_time` / `departure_time`) that must equal `recorded_at`. |
| Actor | Gate staff. Warden may list. Resident is refused. |
| Preconditions | The hall from `hall-created` exists. Clock frozen at 2026-09-30T12:00:00Z. Fatima Khan is gate staff. Sara Malik is warden. Aisha Khan and Maryam Siddiqui are residents with rooms. Seeded stays: expected paid today, in-hall, should-have-left dining, unpaid within stay, and upcoming paid. |
| Action | `GET /api/v1/gate/guests?bucket=expected|in_hall` with and without `payment_status=paid|unpaid`, with `limit`, `offset`, and `q`, `POST /api/v1/gate/guests/{id}/arrival`, `POST /api/v1/gate/guests/{id}/departure` with no token, as Aisha, as Fatima (list both buckets; paid/unpaid/omit filters on expected; page and search; refuse unpaid/upcoming/already-in-hall/pending arrival; arrive expected; refuse double arrival; refuse departure for not-in-hall; depart should-have-left; depart a waiting stay that already has `arrived_at`), then list as Sara. Empty POST bodies; no client-supplied times. |
| Expected response | No token returns 401. Resident returns 403. Omit on expected matches artifact ids (paid and unpaid within stay) and returns `total`, `limit` 50, and `offset` 0. `payment_status=paid` returns only paid; `payment_status=unpaid` returns only unpaid. `limit=1&offset=1` returns the second expected guest and `total` 2. `q` matches a guest name, a host name, or a room label, and a `%` search does not match every row. `limit=501` returns 422 `validation_error`. In-hall list includes dining and should-have-left ordered by start date. Unpaid arrival returns 409 `payment_required`. Upcoming, already-arrived, or still-pending arrival returns 409 `guest_not_expected` and leaves a pending stay unchanged. Successful arrival matches artifact message and the response does not include `guests_in_hall_count`. `recorded_by` is Fatima Khan; `arrival_time` equals `recorded_at`; body has no `departure_time`. Activity then includes a `guest_arrival` line with `guest_name`, `host_name`, and `host_room_label` set and `resident_name` and `room_label` null. A waiting stay that has arrived departs with 200 and status `departed`. Departure of overstay returns artifact message and the response does not include `guests_in_hall_count`. `recorded_by` is Fatima Khan; `departure_time` equals `recorded_at`; body has no `arrival_time`; status becomes `departed`. Audit gains `guest_stay.arrived` then `guest_stay.departed`. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/staff/gate/tests/artifacts/gate-guests.json` |




### `gate-occupancy` Guest dining occupancy at the gate

| Field | Content |
|---|---|
| Test | `backend/app/staff/gate/tests/test_occupancy.py` |
| Purpose | Gate (or warden/provost) reads hall-wide guest dining occupancy: guests still in the hall, and the subset who should already have left, without calling arrival/departure or the full register summary. |
| Actor | Gate staff. Warden may read. Resident is refused. |
| Preconditions | The hall from `hall-created` exists. Clock frozen at 2026-09-30T12:00:00Z. Fatima Khan is gate staff. Sara Malik is warden. Aisha Khan and Maryam Siddiqui are residents with rooms. Seeded stays: in-hall within dates, should-have-left dining, expected (not arrived), unpaid, and departed. |
| Action | `GET /api/v1/gate/occupancy` with no token, as Aisha, as Fatima, then as Sara. |
| Expected response | No token returns 401. Resident returns 403. Gate and warden return 200 with `guests_in_hall_count` 2 and `guests_should_have_left_count` 1 matching the artifact. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/staff/gate/tests/artifacts/gate-occupancy.json` |


### `admin-settings` Hall settings read and update

| Field | Content |
|---|---|
| Test | `backend/app/staff/office/tests/test_settings.py` |
| Purpose | Provost reads the single hall settings record and patches only the fields that change. Hall settings use the provost-only set, so a warden is refused on GET and PATCH. Ordinary outing windows use `summer_outing_*` / `winter_outing_*`. Permission leave window uses `permission_lead_minutes`. Grace changes do not rewrite existing outing grace ends. Outing end must stay after start; season starts must differ. Timezone is not patchable. SMS templates are not on this resource. |
| Actor | Provost. Warden and resident are refused. |
| Preconditions | The hall from `hall-created` exists (default settings). Clock frozen at 2026-09-30T12:00:00Z. Halima Begum is provost. Sara Malik is warden. Aisha Khan is a resident. |
| Action | `GET` and `PATCH /api/v1/admin/settings` with no token, as Aisha, as Sara, as Halima (read defaults with new outing/lead field names and without SMS fields or old `*_hours_*` / `permission_early_minutes` names; patch grace and guest lead; refuse bad outing end, equal seasons, timezone field; empty body; confirm grace change leaves an existing outing `grace_ends_at` untouched). |
| Expected response | No token returns 401. Resident and warden return 403 on GET and on PATCH. GET matches artifact defaults (outing_* and permission_lead_minutes present; hours_* / permission_early_minutes / late_sms_template / return_sms_template absent). Successful PATCH returns updated HallSettings and audit `settings.updated`. Invalid outing windows/seasons return 422 `validation_error`. Extra `timezone` returns 422. Empty patch returns current settings with no new audit. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/staff/office/tests/artifacts/admin-settings.json` |

### `admin-notifications` Hall notification templates read and update

| Field | Content |
|---|---|
| Test | `backend/app/staff/office/tests/test_notifications.py` |
| Purpose | Provost-only GET/PATCH of SMS templates, the academic-year start, office digest phones, and the digest hour. Same permission gate as hall settings. Templates must keep their placeholders. These fields are not on hall settings. |
| Actor | Provost. Resident, warden, and gate are refused. |
| Preconditions | The hall from `hall-created` exists (default templates). Clock frozen at 2026-09-30T12:00:00Z. Halima Begum is provost. Sara Malik is warden. Fatima Khan is gate. Aisha Khan is a resident. |
| Action | `GET` and `PATCH /api/v1/admin/notifications` with no token, as Aisha, as Sara, as Fatima, as Halima (read defaults; refuse template missing a placeholder; empty body; successful patch of late template). |
| Expected response | No token returns 401. Resident, warden, and gate return 403 on GET. Warden PATCH returns 403. Gate also returns 403 on `GET /api/v1/admin/blocks`. Provost GET matches artifact defaults. Invalid template returns 422 `validation_error` with field `late_sms_template`. Successful PATCH returns updated HallNotifications and audit `settings.updated` (templates still live on the hall settings row). Empty patch returns current templates with no new audit. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/staff/office/tests/artifacts/admin-notifications.json` |



### `admin-blocks` List, create, and update blocks

| Field | Content |
|---|---|
| Test | `backend/app/staff/office/tests/test_blocks.py` |
| Purpose | Provost lists all blocks (including inactive), creates a block with a unique code, and patches name/floors/room_count/beds_per_room/status. Each block includes `rooms_on_file` (doors present) beside published `room_count`. Duplicate codes are refused. Code is not patchable. Deactivating leaves rooms in place. JSON null on a field that cannot be cleared is refused. JSON null on floors still clears floors. |
| Actor | A warden or the provost. A resident is refused. |
| Preconditions | The hall from `hall-created` exists (five published blocks). Clock frozen at 2026-09-30T12:00:00Z. Halima Begum is provost. Sara Malik is warden. Aisha Khan is a resident with room B-204 in Block-B. |
| Action | `GET/POST /api/v1/admin/blocks` and `PATCH /api/v1/admin/blocks/{block_id}` with no token, as Aisha, as Sara, as Halima (list seed order; create Block-E; refuse duplicate code case-insensitively; patch name and deactivate B; confirm room B-204 remains; unknown id 404). As Halima, patch Block-B with null `status`, null `name`, and null `room_count`, then with null `floors`. |
| Expected response | No token returns 401. A resident returns 403. A warden's list returns 200. List matches artifact seed codes. Utility has `room_count` 16 and `rooms_on_file` 0; Block A has both 50. Create returns 201 with `status` `active` and audit `block.created`. Duplicate returns 409 `duplicate_block`. Patch returns 200 and audit `block.updated`. Deactivated block stays on the list. Null `status`, `name`, or `room_count` returns 422 `validation_error` and Block-B stays active with its name and room count. Null `floors` returns 200 and floors is null. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/staff/office/tests/artifacts/admin-blocks.json` |



### `admin-rooms` List, create, and update rooms

| Field | Content |
|---|---|
| Test | `backend/app/staff/office/tests/test_rooms.py` |
| Purpose | Provost lists rooms as a page (`limit`/`offset`, optional `block_id` and `q`), ordered by block then numeric door (A-2 before A-10). Creates a room with label `{block code}-{number}` and bed_count from the block, and patches number/bed_count/status. Duplicate door numbers in a block are refused. A room with residents cannot be deactivated. |
| Actor | A warden or the provost. A resident is refused. |
| Preconditions | The hall from `hall-created` exists. Clock frozen at 2026-09-30T12:00:00Z. Halima Begum is provost. Sara Malik is warden. Aisha Khan is a resident in B-204 (Block-B). |
| Action | `GET/POST /api/v1/admin/rooms` and `PATCH /api/v1/admin/rooms/{room_id}` with no token, as Aisha, as Sara, as Halima (page Block-A doors 1–10 then 11–20; list Block-B with limit 500; create B-205 preserving leading zeros on another number; refuse duplicate 204; rename empty room number; refuse deactivate occupied; deactivate empty; unknown id 404). |
| Expected response | No token returns 401. A resident returns 403. A warden's list returns 200. List returns `total`/`limit`/`offset`/`items` with numeric door order. Create returns 201 with label and beds from block, audit `room.created`. Duplicate returns 409 `duplicate_room`. Occupied deactivate returns 409 `room_in_use`. Successful patches audit `room.updated` and rewrite label when number changes. Null `status`, `number`, or `bed_count` returns 422 and leaves the room active with its number; an unknown block on create returns 404 `not_found`. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/staff/office/tests/artifacts/admin-rooms.json` |



### `admin-destinations` List, create, and update destinations

| Field | Content |
|---|---|
| Test | `backend/app/staff/office/tests/test_destinations.py` |
| Purpose | Provost lists all destinations (including inactive), named places alphabetical with Other last; creates a destination; patches name/source/status. Duplicate names and a second active Other are refused. A null update field is refused and does not change the row. Deactivating does not rewrite outing places. |
| Actor | A warden or the provost. A resident is refused. |
| Preconditions | The hall from `hall-created` exists (five seeded destinations). Clock frozen at 2026-09-30T12:00:00Z. Halima Begum is provost. Sara Malik is warden. Aisha Khan is a resident. |
| Action | `GET/POST /api/v1/admin/destinations` and `PATCH /api/v1/admin/destinations/{id}` with no token, as Aisha, as Sara, as Halima (list seed order; create City Clinic; refuse duplicate name; refuse second active Other; deactivate a named place; reactivate; set `source` `custom` on a row while Other is active → other_exists; unknown id 404). `PATCH` the active Other row with JSON null for `name`, `status`, and `source`. |
| Expected response | No token returns 401. A resident returns 403. A warden's list returns 200. List matches artifact seed names with Other last. Create returns 201 and audit `destination.created`. Duplicate returns 409 `duplicate_destination`. Second Other returns 409 `other_exists`. Patches audit `destination.updated`. Each null field returns 422 `validation_error` and the following list still shows that row active, named Other, with `source` `custom`. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/staff/office/tests/artifacts/admin-destinations.json` |



### `e2e-resident` Resident app flows on an iOS simulator

| Field | Content |
|---|---|
| Test | `e2e/tests/resident.e2e.ts` |
| Purpose | The real app signs a resident in and her main screens work end to end: Home, hall pass tab, Permissions, planning an ordinary outing, Settings, and changing the password. History pages a long list. An unreadable scratch database shows Retry and recovers when it can be read again. Guest stays list what is upcoming, then Show older. |
| Actor | Resident. |
| Preconditions | macOS with Xcode, an iOS simulator, the release app built against the throwaway API from `e2e/scripts/serve-api.sh` (fresh SQLite hall, dev-seed accounts, mock SMS). Passwords from `E2E_*_PASSWORD` or the seed output. Never Render or Turso. |
| Action | Sign in as `24-GLLB-118`. Open Home, Pass, Permissions (open late-night and go back), plan an outing to Maulana Azad Library tomorrow, leaving at 10:00 AM and back by 4:00 PM (inside ordinary hours in both seasons; Home is one control, so the place and the clocks are set on the iPhone 17 layout). Open History after 51 cancelled late-night permissions and tap Show older. Make the scratch database unreadable, open History, tap Retry after it can be read again. Open Guest stays with one upcoming stay and one cancelled stay, then tap Show older. Open Settings and Change password, then change the password and sign in with the new one. When the file ends, including after a failure, delete those seeded rows from the scratch database. |
| Expected response | Home shows Plan an outing and Notifications. Pass shows no pass or a planned outing. Permissions lists late-night, home going and guest stay. The planned outing appears under Upcoming outings. History speaks the newest return, 7:00 PM to 8:21 PM, on the first page, and 7:00 PM to 7:31 PM only after Show older. The unreadable hall shows History didn't load and Retry, then the list after Retry. Guest stays shows the upcoming name first, and the cancelled name under Older after Show older. Change password stays disabled until filled, then returns to Sign in and the new password signs in. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | Report under `e2e/.e2e/` (gitignored). |

### `e2e-staff` Staff app flows on an iOS simulator

| Field | Content |
|---|---|
| Test | `e2e/tests/staff.e2e.ts` |
| Purpose | The real app signs a warden and a gate account in and shows the right tabs. A simulator has no camera, so the gate records a scan by typed pass code. |
| Actor | Warden and gate. |
| Preconditions | macOS with Xcode, an iOS simulator, the release app built against the throwaway API from `e2e/scripts/serve-api.sh` (fresh SQLite hall, dev-seed accounts, mock SMS). Passwords from `E2E_*_PASSWORD` or the seed output. Never Render or Turso. |
| Action | Sign in as `warden.sara`; open Out now, open Ordinary, Permission, and Late (Still out, then Came back late), go back, open Requests. Relaunch fresh and sign in as `gate.fatima`, check there is no Requests tab, type the dev resident pass code in Scan and submit it. |
| Expected response | The warden sees Home, Out now, an empty Ordinary list, an empty Permission list, no one late, no late returns, and Requests. The gate has no Requests tab. The scan shows Aisha Khan and either no planned outing or that the pass opens 30 minutes before its start. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | Report under `e2e/.e2e/` (gitignored). |

### `e2e-scratch-guard` Seeding refuses a server that is not the scratch hall

| Field | Content |
|---|---|
| Test | `e2e/support/hall-guard.test.ts` |
| Purpose | The history and guest-stay seeders write only to the throwaway hall. A later cleanup removes those rows from that database. |
| Actor | The e2e runner. |
| Preconditions | No hall process. Fetch is replaced for the refusal checks. A temporary SQLite file holds one `Page 01` permission, the two seeded guest names, and one ordinary permission. |
| Action | Call the history and guest seeders against a health body with no `e2e_scratch`. Call the history seeder with the port set to 8000 and a health body that does carry the marker. Point the scratch state at the temporary file and run the cleanup. |
| Expected response | Both seeders throw `seeding refuses to run against a non-scratch server` before any write. Port 8000 throws that same error before any request. Cleanup leaves the ordinary permission and removes the page permission and both guest rows. |
| Failure cases | A missing marker and port 8000 are the refusals. |
| Artifact | none |

### `admin-residents` Resident accounts and hall-pass reissue

| Field | Content |
|---|---|
| Test | `backend/app/staff/office/tests/test_residents.py` |
| Purpose | Provost lists resident accounts (including suspended, no QR), reads and patches contact/room/status (name, enrolment, and course stay as set at signup; phone may clear; suspend revokes sessions and raises `token_version`), and reissues a hall pass once. The office cannot create a resident: self-signup is the only way in, and a create call returns 405 `method_not_allowed` with no account made. Identity fields on patch are refused. A resident is placed only in an active room. The resident's own `phone` is required at signup (E.164); patch may still clear it to null. |
| Actor | A warden or the provost. A resident is refused. |
| Preconditions | The hall from `hall-created` exists. Clock frozen at 2026-09-30T12:00:00Z. Halima Begum is provost. Sara Malik is warden. Aisha Khan is an active resident in B-204 with no own phone yet. Room B-205 exists empty in Block-B. The retired-room check marks B-205 inactive. |
| Action | `GET /api/v1/admin/residents`, `GET/PATCH /api/v1/admin/residents/{id}`, `POST .../hall-pass/reissue` with no token, as Aisha, as Sara (list; refuse suspend/reactivate Aisha), as Halima (list/search; Maryam is seeded in B-205 as a self-signed-up resident; get without QR; patch room/phone; Maryam signs in; suspend and confirm refresh revoked; reinstate; Maryam's old access token fails `GET /api/v1/auth/me` and a fresh login succeeds; reissue QR; unknown id 404). Separately, as Halima, post a create body and confirm the route is gone; refuse patch of name/enrolment/course, clear phone, and refuse a room move onto retired B-205. Separately, with a roommate on B-204 and an empty B-206, office-approve a pending guest stay, then `PATCH` Aisha onto B-206. |
| Expected response | No token returns 401. A resident returns 403. A warden's list returns 200. Sara suspending or reactivating returns 403. A create call returns 405 `method_not_allowed` and the list still holds only Aisha. List/get echo `phone` (null when unset on legacy rows). GET/list omit QR. Provost suspend audits `resident.suspended` and revokes sessions. After reinstate, the pre-suspend access token returns 401 and a new sign-in returns 200 on `GET /api/v1/auth/me`. Reissue returns new HallPass and audits `hall_pass.reissued`; old token stops matching. A gate scan of the previous `bsj:v1:` payload returns 404 `unknown_hall_pass`. A scan of the new token, with no outing planned, returns 409 `no_outing_planned`. Patch of `full_name`, `enrolment_number`, or `course` returns 422 `validation_error` and stored identity stays. Clearing phone returns 200 with that field null. Moving the host into an empty room after the office has already approved a pending stay (roommate still required) returns 200 and the stay becomes `approved` with a `guest_stay.approved` audit and a host `guest_stay_decided` notice. A room move onto the retired room returns 409 `room_inactive` and the resident stays in B-204. A real resident whose username starts with `deleted-` is still listed; after she deletes her own account (moved to the former room) the list is empty. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/staff/office/tests/artifacts/admin-residents.json` |



### `admin-staff` Staff account list, create, and update

| Field | Content |
|---|---|
| Test | `backend/app/staff/office/tests/test_staff.py` |
| Purpose | A warden or the provost lists gate/warden/provost accounts. Only the provost can create staff, suspend or reinstate, or edit a provost. Role is not patchable. Suspension revokes refresh tokens and raises `token_version` so an old access token stays refused after reinstate. |
| Actor | A warden or the provost. A resident is refused. |
| Preconditions | The hall from `hall-created` exists. Clock frozen at 2026-09-30T12:00:00Z. Halima Begum is provost. Sara Malik is warden. Aisha Khan is a resident. |
| Action | `GET/POST /api/v1/admin/staff` and `PATCH /api/v1/admin/staff/{user_id}` with no token, as Aisha, as Sara (list; refuse create gate; refuse create provost; refuse suspend warden/provost or reactivate; refuse PATCH Halima `full_name` or `job_title`), as Halima (list; create Imran gate; Sara refuses suspend or reactivate of that gate; create second gate; Sara signs in; suspend then reinstate Sara; Sara's old access token fails `GET /api/v1/auth/me` and a fresh login succeeds; refuse duplicate username; refuse role in patch; suspend gate and confirm refresh revoked; reinstate; unknown id 404). |
| Expected response | No token returns 401. A resident returns 403. A warden's list returns 200. Sara creating a gate or a provost returns 403. Sara suspending anyone, or editing Halima's name or post, returns 403. Provost create returns 201 StaffAccount without password and audit `staff.created`. Duplicate returns 409 `duplicate_username`. Provost suspend/update audits `staff.updated` and revokes sessions on suspension. After Sara is suspended and reinstated, her pre-suspend access token returns 401 and a new sign-in returns 200 on `GET /api/v1/auth/me`. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/staff/office/tests/artifacts/admin-staff.json` |



### `admin-password-reset` Reset a user password

| Field | Content |
|---|---|
| Test | `backend/app/staff/office/tests/test_password_reset.py` |
| Purpose | Only the provost sets a temporary password for a resident, gate, or warden account, stamps `password_changed_at`, raises `token_version`, and revokes that user's refresh tokens so old access tokens stop working even in the same frozen second. A warden cannot office-reset anyone; she changes only her own password via change-password. Every reset writes `user.password_reset` with the actor and target, never the password. |
| Actor | The provost. A warden and a resident are refused. |
| Preconditions | The hall from `hall-created` exists. Clock frozen at 2026-09-30T12:00:00Z (no advance before the reset). Halima Begum is provost. Sara Malik and Amina Rizvi are wardens. Aisha Khan is a resident. |
| Action | `POST /api/v1/admin/users/{user_id}/password` with no token, as Aisha (refused), as Sara (refuse self; refuse Aisha; refuse Amina; refuse Halima), then as Halima (short password 422; password missing a character class 422; unknown id 404; refuse reset Halima; reset Aisha in the same frozen second; reset Sara). Call `GET /api/v1/auth/me` with Aisha's old access token, then with a fresh login after the reset. The old refresh fails. |
| Expected response | No token returns 401. A resident returns 403. Sara resetting herself returns 403 and says to use change password for her own account. Sara resetting Aisha, Amina, or Halima returns 403. Halima resetting herself returns 403. Halima's reset of Aisha returns 204 and `user.password_reset`. Aisha's old access token then returns 401; her new login's access token returns 200 on `GET /api/v1/auth/me`. Halima resetting Sara returns 204. Success returns 204. A short temporary password returns 422 on `temporary_password` and says to use at least 10 characters. A temporary password missing a character class returns 422 on `temporary_password` and says to include an uppercase letter, a lowercase letter, a number, and a symbol. Unknown user returns 404. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/staff/office/tests/artifacts/admin-password-reset.json` |



### `admin-audit` Audit log

| Field | Content |
|---|---|
| Test | `backend/app/staff/office/tests/test_audit.py` |
| Purpose | Provost reads the audit log newest first, with optional entity_type and entity_id filters, and exports a filtered CSV (detail omitted). |
| Actor | A warden or the provost. A resident is refused. |
| Preconditions | The hall from `hall-created` exists. Clock frozen at 2026-09-30T12:00:00Z. Halima Begum is provost. Sara Malik is warden. Aisha Khan is a resident. Seeded audit rows for auth.login and settings.updated. |
| Action | `GET /api/v1/admin/audit` with no token, as Aisha, as Sara, as Halima (list newest first; filter by entity_type; filter by entity_id; pagination). `GET /api/v1/admin/audit/export` with no token, as Sara, and as Halima with the settings filter. |
| Expected response | No token returns 401. A resident returns 403. A warden's list and export return 200. List matches artifact order and fields; `detail` absent from JSON. Export is `text/csv` with the audit header and one settings.updated data row naming Halima Begum. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/staff/office/tests/artifacts/admin-audit.json` |



### `admin-sms` SMS log

| Field | Content |
|---|---|
| Test | `backend/app/staff/office/tests/test_sms.py` |
| Purpose | Provost reads SMS notices newest first (late, return, third late, permission approval, and guest digest). |
| Actor | A warden or the provost. A resident is refused. |
| Preconditions | The hall from `hall-created` exists. Clock frozen at 2026-09-30T12:00:00Z. Halima Begum is provost. Seeded late and return guardian messages for Aisha. |
| Action | `GET /api/v1/admin/sms` with no token, as Aisha, as Sara, as Halima (list newest first; pagination). |
| Expected response | No token returns 401. A resident returns 403. A warden's list returns 200. List matches artifact notice types and resident_name. Items omit transport `driver`. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/staff/office/tests/artifacts/admin-sms.json` |

### `sms-scenarios` Third late, approved permission, and guest digest

| Field | Content |
|---|---|
| Test | `backend/app/shared/tests/test_sms_scenarios.py` |
| Purpose | Mock SMS for a third late notice in the academic year, an approved permission, and the office guest digest. Each send is idempotent. The digest route is not on a Fly schedule. |
| Actor | Warden (late list), provost (permission decision, notification settings, digest). The digest also accepts `SMS_DIGEST_TOKEN`. |
| Preconditions | Hall from startup. Academic year opens 1 July. Clock frozen at 2026-09-30T12:30:00Z, then moved to 2026-10-01T15:00:00Z for the next digest. SMS driver is mock. |
| Action | `GET /api/v1/register/late` with residents who have late outings inside and before the academic year. `POST /api/v1/permissions/{id}/decision` approved, and rejected for another permission. The approval notice is attempted again on the same permission. `PATCH /api/v1/admin/notifications` for phones and a bad month-day. `POST /api/v1/admin/sms/guest-digest` with no phones, as a warden, as the provost, as the digest token, twice the same hall date, and again the next hall date after signing in again. Seed a failed digest for today, retry it, then with every digest marked failed again move to the next hall date. A long approval list is digested once. |
| Expected response | A resident with two in-year late outings plus one new one gets one `third_late` row for `2026-07-01`, and no `late_notice` row. A resident with one in-year late outing plus one new one gets no guardian message. A late outing from May does not count. A fourth late outing does not send a second third-late message. An approved home-going permission records one guardian SMS naming her, home going, and the leave time. Rejecting a permission records none. Sending the approval notice again for that permission leaves one row. No office phones, or no stays since the hall day started, returns 204 and writes nothing. Two phones record two digest rows for today's approval and not yesterday's. The same hall date returns 204 after a successful send. A failed digest for today may be retried and becomes `sent` with the day's guest. That row keeps its original id, and the `sms.guest_digest` audit `entity_id` is that id. After every digest is failed again, the next hall date includes both that day's guest and the new day's guest. A twelve-stay digest is at most 480 characters, keeps the earliest guest, and ends with `+N more in app`. `02-31` and a phone without a country code return 422. A warden's digest returns 403. A digest log row has no resident and no outing. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | none |

### `admin-register-export` Register CSV export

| Field | Content |
|---|---|
| Test | `backend/app/staff/office/tests/test_register_export.py` |
| Purpose | Provost downloads one UTF-8 CSV of active residents and guest stays with the contract header. A cell a spreadsheet would treat as a formula is prefixed with a single quote. |
| Actor | A warden or the provost. A resident is refused. |
| Preconditions | The hall from `hall-created` exists. Clock frozen at 2026-09-30T13:00:00Z. Halima Begum is provost. Aisha is outside past grace (late), guardian phone +919876543210. One approved paid guest stay in hall. A second export uses a place and a guest name that start with `=`. |
| Action | `GET /api/v1/admin/register/export` with no token, as Aisha, as Sara, as Halima. |
| Expected response | No token returns 401. A resident returns 403. A warden's export returns 200. CSV `text/csv` with artifact header; resident then guest rows; empty cells where a field does not apply. The guardian phone cell starts with a single quote then +91. A place or guest name that starts with `=` is prefixed the same way. Ordinary text and the header are unchanged. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | `backend/app/staff/office/tests/artifacts/admin-register-export.csv` |

### `connection-teardown` Request connection closes without its state entry

| Field | Content |
|---|---|
| Test | `backend/tests/test_connection_teardown.py` |
| Purpose | The request's database connection is closed even when `request.state.hall_connection` was already removed, instead of teardown raising `AttributeError`. |
| Actor | System. |
| Preconditions | A local hall database. |
| Action | Open the request connection through `get_connection`, delete the state entry, then end the request. |
| Expected response | Teardown does not raise. The state entry is `None` and the connection is closed. |
| Failure cases | Isolated: the end-to-end path cannot remove the state entry mid-request. A missing entry used to raise `AttributeError` from teardown. |
| Artifact | None. The test states each check. |

### `migrate-atomic` Migration files and their records commit together

| Field | Content |
|---|---|
| Test | `backend/tests/test_migrate.py` |
| Purpose | A crash cannot leave a migration file applied but unrecorded, so a restart never runs it twice. A hall from before `schema_migrations` is not guessed to be current. The bookkeeping row binds the filename as a parameter, so a quote in the name is stored literally and is not SQL. |
| Actor | System job (startup). |
| Preconditions | A local hall database created by startup. |
| Action | Run `migrate()` with an extra file that creates a table and then fails. Separately, clear `schema_migrations` with `PRAGMA user_version` set to the file count, then to 0, and run `migrate()`. Separately, apply an extra migration whose filename contains a single quote. |
| Expected response | The failing file raises, its table is absent, and it is not recorded. With `user_version` equal to the file count every file is recorded. With `user_version` 0 startup refuses with a `RuntimeError`. The quoted filename appears verbatim in `schema_migrations` and its table exists. |
| Failure cases | Isolated: the end-to-end startup path cannot inject a failing file or an old database. A partial file, a guessed baseline, and an interpolated filename are the failures. |
| Artifact | None. The test states each check. |

### `mobile-launch-route` A link-opened screen settles the launch splash

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/launch.test.ts` |
| Purpose | A signed-in user who opens a top-level screen by link, such as `/change-password`, must not stay on the launch splash. Only a screen the launch redirect is leaving (index, sign-in, onboard) keeps it up. |
| Actor | Resident, warden, or signed-out visitor opening the app. |
| Preconditions | None. `routeSettled` in `mobile/src/launch.ts` is a pure function of session readiness, user, current screen, and whether signup was opened from sign-in. |
| Action | Call `routeSettled(ready, user, here, onSignUp)` for a signed-in resident and warden on `change-password`, `(resident)` and `staff`, and on `index`, `sign-in` and `onboard`. Call it before the session is ready and signed out on `sign-in`, `onboard` and `change-password`. Run with `npm test` in `mobile/`. |
| Expected response | Settled (true) on `change-password`, `(resident)` and `staff` when signed in. Not settled while on `index`, `sign-in` or `onboard` when signed in. Not settled before the session is ready. Signed out settles only on `sign-in`, or on `onboard` opened from sign-in. |
| Failure cases | Isolated: the splash cannot be driven by a link inside the end-to-end path. The failures are a link-opened screen that never settles, and a launch redirect that settles too early. |
| Artifact | None. The test states each check. |

### `mobile-format-when` Hall dates keep the leading zero

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/format-when.test.ts` |
| Purpose | Dates shown in the app keep the two-digit day (`05 October 2026`) on the Asia/Kolkata hall clock. A date chip uses the short month (`05 Oct 2026`). A dropped zero made the same date read two ways. |
| Actor | Resident or staff reading a date in the app. |
| Preconditions | None. `formatWhen`, `formatHallDate`, and `formatChipDay` in `mobile/src/format-when.ts` are pure. |
| Action | `formatWhen("2026-10-05T13:30:00Z")`. `formatHallDate("2026-10-05")` and `formatHallDate("2026-10-15")`. `formatChipDay` for those same instants. Run with `npm test` in `mobile/`. |
| Expected response | `05 October 2026, 7:00 PM` (13:30 UTC is 7:00 PM in Asia/Kolkata). `05 October 2026` and `15 October 2026`. The chips read `05 Oct 2026` and `15 Oct 2026`. |
| Failure cases | Isolated: the display string is a view detail, not an API response. The failure is a day below 10 shown without its leading zero, or a chip using the long month. |
| Artifact | None. The test states each check. |

### `mobile-biometrics-label` Biometric sign-in names Face ID or fingerprint and keeps credentials

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/biometrics.test.ts` |
| Purpose | The sign-in affordance names what the phone offers, and Face ID / fingerprint sign-in preference plus saved credentials round-trip through the phone store (including migration from the legacy preference key). |
| Actor | Resident or staff enabling or using biometric sign-in after sign-out. |
| Preconditions | None. `biometricLabelFor` is pure. Lifecycle checks mock `phone-store` and LocalAuthentication availability. |
| Action | Pass facial recognition, fingerprint, and empty type lists. Save credentials with the preference on, clear them, and enable via the legacy preference key. Run with `npm test` in `mobile/`. |
| Expected response | A Face label for facial recognition, Touch ID or Fingerprint for fingerprint, and `Biometrics` when no type is listed. Credentials read back after save; clear removes preference and credentials; legacy `bsj.biometric.unlock` migrates to `bsj.biometric.sign-in`. |
| Failure cases | Isolated: the LocalAuthentication native prompt is not driven here. A wrong product name, a failed credential round-trip, or a stuck legacy key is the failure. |
| Artifact | None. The test states each check. |

### `mobile-sign-out-notice` Sign-in shows You're signed out after confirm

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/sign-out.test.ts` |
| Purpose | After she confirms Sign out, the sign-in screen can show a short You're signed out line from the route param. |
| Actor | Resident or staff who signed out from Settings. |
| Preconditions | None. `signedOutNotice` is pure. |
| Action | Pass the signed-out param, an array form of it, missing, empty, and other values. Run with `npm test` in `mobile/`. |
| Expected response | The signed-out param (and its array form) returns You're signed out. Other values return null. |
| Failure cases | Isolated: the Alert and navigation are not driven here. Naming another param as signed out, or ignoring the real one, is the failure. |
| Artifact | None. The test states each check. |

### `mobile-welcome-name` Home greeting uses the first given name

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/person-name.test.ts` |
| Purpose | Home `Welcome, …` stays on one line. A multi-word full name would orphan the surname, so the greeting uses only the first given name. |
| Actor | Resident or staff opening Home. |
| Preconditions | None. `welcomeName` in `mobile/src/person-name.ts` is pure. |
| Action | `welcomeName("Fatima")`, `welcomeName("Fatima Khan")`, `welcomeName("  Aisha Begum Noor  ")`, and `welcomeName("   ")`. Run with `npm test` in `mobile/`. |
| Expected response | `Fatima`, `Fatima`, `Aisha`, and empty. |
| Failure cases | Isolated: the Home screen is not driven here. Returning the full name for `Fatima Khan`, or dropping a single given name, is the failure. |
| Artifact | None. The test states each check. |

### `mobile-notification-settings` The notifications row appears only after a denial

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/mobile-notification-settings.test.ts` |
| Purpose | Settings offers "Turn on in Settings" only when a resident, warden, or provost has denied notifications. Gate is not asked. Android and iOS share that rule once Firebase push is on. |
| Actor | Resident, gate, warden, or provost on Settings. |
| Preconditions | None. `notificationRowVisible` in `mobile/src/notification-settings.ts` is pure. `ANDROID_PUSH_ENABLED` is true. |
| Action | Ask for iOS and Android with a denied permission for resident, warden, and provost. Ask again for granted, undetermined, web, and a gate account. Run with `npm test` in `mobile/`. |
| Expected response | Denied on iOS and Android is shown for resident, warden, and provost. Granted, undetermined, web, and gate are hidden. |
| Failure cases | Isolated: the Settings screen is not driven here. Showing the row to gate, or hiding it for a denied resident on Android after Firebase is wired, is the failure. |
| Artifact | None. The test states each check. |

### `session-expiry` A rejected refresh ends the session only on 401

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/session-expiry.test.ts` |
| Purpose | A refresh that returns 401 ends that session. A network error, 5xx, 429, 400, or 422 leaves her signed in. A newer session is not wiped. Parallel 401s share one refresh. |
| Actor | Resident or staff whose access token has expired. |
| Preconditions | None. `refreshEffect` and `singleFlight` in `mobile/src/session-refresh.ts` are pure. The phone calls them from `renew` in `mobile/src/session.tsx`. |
| Action | Call `refreshEffect` for 401, `network`, 500, 503, 429, 400, 422, and 200, with the same refresh token and with a newer one. Start two `singleFlight` calls on one slot. Run with `npm test` in `mobile/`. |
| Expected response | 401 with the same token is `end`. The other statuses are `keep`. 200 with the same token is `apply`. A different live token is `keep`. The two calls share one run. |
| Failure cases | Isolated: the refresh call cannot be forced from the end-to-end hall path without a second client. Ending the session on a network error, or wiping a newer sign-in, is the failure. |
| Artifact | None. The test states each check. |

### `session-end` Sign-out, password change, deletion, and a rejected refresh clear the phone the same way

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/session-end.test.ts` |
| Purpose | One cleanup cancels outing reminders, zeroes the badge, dismisses banners, clears the last tap, the stored push token, and the session. A failed step does not skip the rest. Running it again is safe. |
| Actor | Resident or staff signing out, changing her password, deleting her account, or being signed out by a 401 refresh. |
| Preconditions | None. `runEach` in `mobile/src/session-refresh.ts` runs the notification steps of `clearNotificationSurface` in `mobile/src/push.ts`, which `endSession` calls first. |
| Action | Run the cleanup steps in that order, once with a throwing middle step, and once again on an already cleared phone. Run with `npm test` in `mobile/`. |
| Expected response | Reminders, badge, banners, last tap, push token, and session are clear. The steps after a throw still run. The second run stays clear. |
| Failure cases | Isolated: notification permissions and SecureStore are not available in the unit run. A throw that skips the session clear is the failure. |
| Artifact | None. The test states each check. |

### `mobile-push-token` Push registration saves a 204, retries once, and refuses a 422

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/mobile-push-token.test.ts` |
| Purpose | The phone stores a push token only after the hall returns 204. A failed call is tried once more. A 422 is not tried again. A thrown call, such as Android without Firebase, does not escape. |
| Actor | Resident, warden, or provost after sign-in. Gate staff are not registered. |
| Preconditions | None. `registerPushToken` in `mobile/src/session-refresh.ts` is what the sign-in effect calls. |
| Action | Post a token that returns 204, 500 then 204, 503 twice, 422, and a throw. Run with `npm test` in `mobile/`. |
| Expected response | 204 is `saved` in one call. 500 then 204 is `saved` in two calls. Two 503s are `failed`. 422 is `refused` in one call. A throw is `failed` after one retry and does not reject the caller. |
| Failure cases | Isolated: the unit run has no Firebase and no hall. Retrying a 422, or letting the Firebase error escape, is the failure. |
| Artifact | None. The test states each check. |

### `mobile-hall-office` Provost office shows hall hours, keeps inactive places, and confirms the destructive actions

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/office.test.ts` |
| Purpose | The office shows outing hours on a 12-hour clock and season starts as a day and month, sends only the settings that changed, keeps inactive destinations on the office list and off the resident catalog, offers a free-text (Other) place only when none is active, and confirms before a hall-pass reissue or a password reset. Account reads do not keep a password or a hall-pass token. A warden or the provost runs the office and decides requests. Hall settings stay with the provost. The office offers no way to create a resident; staff creation stays. |
| Actor | A warden or the provost, in the phone office. |
| Preconditions | None. The checks call pure functions in `mobile/src/office.ts`. |
| Action | Format `06:30`, `18:30`, `17:30`, `04-01`, and `10-01`. Parse `6:30 PM` and `01 April`. Build a settings patch that changes grace only. Split an admin destination list that includes an inactive place. Check `canAddFreeTextPlace` with an active Other, a retired Other, and an empty list. Build a resident patch, a staff create, and a staff patch. Check that the office module exports no resident create call. Read an account that includes a hall-pass token, a staff row that includes a temporary password, and an audit row that includes a token. Check the register CSV header. Run with `npm test` in `mobile/`. |
| Expected response | `6:30 AM`, `6:30 PM`, `5:30 PM`, `01 April`, and `01 October`. `6:30 PM` stores as `18:30` and `01 April` stores as `04-01`. The settings patch is `grace_minutes` only. The inactive place stays in the office list and is absent from the resident catalog. An active Other blocks adding another free-text place; a retired Other or an empty list allows it. The office module has no `residentCreate` and no `readCreatedResident`, while `staffCreate` is still a function. Staff create bodies use `temporary_password` and no `password` field. A staff patch does not change role or username. A token on an account, a staff row, or an audit row is refused. The CSV is accepted only when the header matches the contract. A guest-digest SMS row with no resident still parses, and its label is "Guest digest". A third-late row is labeled "Third late". Reissue copy is "The old QR stops working". Reset copy is "Sessions end". `runsOffice` and `decidesRequests` are true for a warden and the provost, and false for gate. `editsHallSettings`, `canSuspendAccounts`, and `canCreateStaff` are true only for the provost. `canEditStaff` is false for a warden on a provost. `canResetPassword` is true only for the provost on a resident, gate, or warden. `canShowOfficePasswordReset` is false when the actor id matches the target id. The Office Settings link and `/staff/office/settings` use that check. |
| Failure cases | Isolated: the office screens cannot be driven from the hall end-to-end path in this check. Showing an inactive place to residents, offering a second active free-text place, sending an unchanged setting, or skipping the reissue and reset warning is the failure. |
| Artifact | None. The test states each check. |

### `mobile-outing-hours` Phone ordinary hours follow hall settings

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/outing-when.test.ts` |
| Purpose | The Leave/Return hours preview on the phone uses the seeded hall settings window, not a hardcoded winter cutoff. November 18:00 is inside ordinary hours. The start and the end are both included. Before the start does not mention Permissions; after the end does. Leave and Return suggestions are the start and end clocks, rolled forward when those clocks are already past, and Leave stays strictly before Return (including in the last half-hour of the window). A chosen Leave in that last half-hour still gets unset Back on the same day at the ordinary end. A Leave at the ordinary end has no return time, and the Back field says so. Late-night proposals are a future Leave and a later Back the same night. |
| Actor | Resident, on her phone. |
| Preconditions | None. The check reads `hall_settings[0]` from `backend/tests/artifacts/hall-inventory.json` and calls pure helpers in `mobile/src/outing-when.tsx`. |
| Action | Freeze the clock at 2026-09-30T00:30:00Z. Pass artifact hours into `leaveNote` / `returnNote` for 5 Nov 18:00, 1 Oct 18:30 / 18:31 / 05:59 / 06:00, and 30 Sep 18:00. Override winter end to 17:30 and check 5 Nov 18:00 again. Pass `null` hours for 5 Nov 19:00. Ask for Leave and Return proposals on 5 Nov. With the clock at 5 Nov 15:10, ask again (past ordinary start). With the clock at 5 Nov 19:00, ask again (past ordinary end). With the clock at 5 Nov 18:05 (last half-hour), ask again, and with Leave chosen at 18:10 check `notBefore` for unset Back. Ask for late-night Leave and Back at 5 Nov 20:05. With summer 1 Nov–28 Feb and winter end 17:30, check 5 Nov 18:00 and Return default, and 1 Apr 18:00. Move Leave to 6 Nov with Back by still unset and check `notBefore`. Run with `npm test` in `mobile/`. |
| Expected response | Artifact hours: 5 Nov 18:00 and 1 Oct 18:30 have no hours note; 1 Oct 18:31 has the after-end note; 1 Oct 05:59 has the before-start note (no Permissions); 1 Oct 06:00 and 30 Sep 18:00 have no hours note. With winter end 17:30, 5 Nov 18:00 has the after-end note. With `null` hours, 19:00 has no hours note. A Leave at 1 Oct 18:30 has no return time, whether Back is 18:30, 18:00, or 19:00. Leave proposes 06:00 and Return proposes 18:30 on 5 Nov when those clocks are still ahead. After 15:10, Leave is still on 5 Nov and in the future, Return stays 18:30. After 19:00, both move to 6 Nov at 06:00 and 18:30. After 18:05, empty chips move to 6 Nov at 06:00 and 18:30; a chosen Leave at 18:10 keeps unset Back at 18:30 the same day. Late-night Leave is after now and Back is later the same night (or midnight). Wrapped summer: 5 Nov 18:00 has no note and Return is 18:30; 1 Apr 18:00 has the after-end note. Unset Back by follows Leave onto 6 Nov at the ordinary end. |
| Failure cases | Isolated: the plan form cannot be driven from the hall end-to-end path in this check. Hardcoding a winter end of 17:30, or noting 18:00 in November under the seeded window, is the failure. |
| Artifact | None. The test reads `hall-inventory.json` and states each check. |

### `mobile-outing-reminder` Return reminders follow the plan, the permission, or the outing she is on

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/mobile-outing-reminder.test.ts` |
| Purpose | An ordinary plan and an approved late-night permission each get a return reminder. An overlapping ordinary plan is dropped. Home-going, and a cancelled or expired permission, get none. While she is out, only that outing is reminded. The reminder is 15 minutes before the return. |
| Actor | Resident, on her phone. |
| Preconditions | None. `reminderPlan` and `endingReminderAt` in `mobile/src/reminder.ts` are pure. Home calls them after it reads approved permissions. |
| Action | Plan two ordinary outings, one approved late-night permission, an overlap with a late-night permission and with a home-going permission, a plan that only touches a permission, a plan with no start, and cancelled, expired, pending, and in-use permissions. Then she is outside on an ordinary outing, a late-night outing, and a home-going outing. Ask for the reminder time 15 minutes ahead, at that instant, and for a missing time. Run with `npm test` in `mobile/`. |
| Expected response | Each ordinary plan and each approved late-night permission is one reminder. The overlapping plan is absent and the later plan remains. Home-going adds no reminder. A touching boundary and a missing start stay. Cancelled, expired, pending, and in-use permissions add none. While she is out, the only reminder is that outing, and a home-going outing adds none. The reminder time is 15 minutes before the return, and null once that moment has passed. |
| Failure cases | Isolated: notification permissions are not available in the unit run. Scheduling a home-going reminder, or keeping an ordinary plan that overlaps an approved permission, is the failure. |
| Artifact | None. The test states each check. |

### `mobile-push-router` A repeated notification tap is a new tap

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/mobile-push-router.test.ts` |
| Purpose | The phone tells two taps of the same notification apart by its identifier and its date, so a later tap is not dropped. |
| Actor | Resident or staff tapping a notification. |
| Preconditions | None. `responseKey` in `mobile/src/reminder.ts` is pure. The push router uses it before opening a screen. |
| Action | Key one identifier at two dates, and two identifiers at one date. Run with `npm test` in `mobile/`. |
| Expected response | The same identifier at a later date is a different key. Two identifiers at the same date are different keys. |
| Failure cases | Isolated: a notification response cannot be delivered inside the unit run. Dropping the second tap of the same identifier is the failure. |
| Artifact | None. The test states each check. |

### `mobile-push-target` A tapped push opens the screen that owns it

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/mobile-push-target.test.ts` |
| Purpose | A resident tap opens her permission, guest stay, or hall pass. A warden or provost tap opens the request sheet or the late tab. Gate opens nothing. An unknown kind, or a record with no id, opens nothing. |
| Actor | Resident, gate, warden, or provost tapping a push. |
| Preconditions | None. `pushTarget` in `mobile/src/push-target.ts` is pure. |
| Action | Ask for each resident kind, each staff kind, a gate role, a missing id, and an unknown kind. Run with `npm test` in `mobile/`. |
| Expected response | Resident permission and guest stay open those screens with the id encoded. A roommate request, her decision, and the host's notice of it open the same guest stay. Late and outing-ending open `/pass`. Staff permission and guest stay open `/staff/requests` with the tab and id. Late opens `/staff/out?tab=late`. Gate, a missing id, and an unknown kind open nothing. |
| Failure cases | Isolated: the router cannot be tapped in the unit run. Opening a gate screen, or a decided request with no id, is the failure. |
| Artifact | None. The test states each check. |

### `mobile-notices` Inbox cards keep a waiting request open and close a decided one

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/mobile-notices.test.ts` |
| Purpose | A staff card for a waiting request opens that request. A decided request stays on the card and does not open the sheet. A late return still opens. A resident decision and guest stay read their own sentences. A kind the phone does not know is skipped. The unread count accepts zero and refuses a missing or negative count. All / Unread / Needs action keep separate cache keys, and marking read updates every snapshot so switching back does not flash an empty All list. |
| Actor | Resident, warden, or provost reading the inbox. |
| Preconditions | None. Helpers in `mobile/src/notices.ts` are pure. |
| Action | Read a warden page with one waiting permission and one approved permission, a provost late return that is already back, and a resident page with an approved permission, an unknown kind, a declined guest stay, an approved guest stay, and a late return. Read a roommate request, the host's declined notice, and the roommate's own approval. Read unread counts of 0, 3, -1, and a missing count. Form cache keys for filters and search. Mark one card read and mark all up to a time across All and Unread snapshots. Run with `npm test` in `mobile/`. |
| Expected response | The waiting card targets the permissions sheet. The approved card has no target and says it was approved by Sara Malik. The late card still targets the late tab. The resident page keeps the permission and skips the unknown row. The declined guest stay says "Your guest stay has been rejected by Sara Malik" and names the guest. The approved guest stay says "Your guest stay has been approved by Halima Begum". The request says "Your roommate has requested a guest stay" and the quieter line names Noor Khan and the dates. The host line names Zaynab Ali and says declined. The roommate's own line says she approved Aisha Khan's guest stay. A zero count is 0. A missing or negative count is null. Filter keys differ; search is trimmed and capped at 80 characters. Marking one card read clears its unread flag on All and drops it from Unread. Marking all up to a time clears Unread when nothing unread remains. |
| Failure cases | Isolated: the inbox screen is not driven here. Opening a decided request from its card, dropping a known row, or leaving Unread stale after a read, is the failure. |
| Artifact | None. The test states each check. |

### `http-errors` One JSON shape for missing routes, bad methods, validation, and failures

| Field | Content |
|---|---|
| Test | `backend/app/shared/tests/test_http_errors.py` |
| Purpose | 404, 405, 422, 500, and a commit that fails all return `detail` plus `error.code`, `error.message`, and `error.request_id`. The id is echoed. Security headers are on the response. The body and the log do not carry the exception text. |
| Actor | Anyone (no token). |
| Preconditions | The hall exists. `ENVIRONMENT` is development, then production for the transport header. |
| Action | `GET` a path that is not in the contract with `X-Request-ID: req-404`. `POST /health`. `POST /api/v1/auth/login` with an empty body. `GET /api/v1/auth/onboard/options` while the options limiter raises. `GET /health` with a safe id and with an id that contains a space. `GET /health` in production. `GET /health` while the commit raises. |
| Expected response | 404 `not_found` "Not found." echoes `req-404`. 405 `method_not_allowed`. 422 `validation_error` with `detail` equal to the message. 500 `internal_error` "The hall could not finish that." and the body does not contain the raised secret or `RuntimeError`. A safe id is echoed. An unsafe id is replaced. Development has no `Strict-Transport-Security`. Production sends `max-age=31536000; includeSubDomains`. Every response has `nosniff`, `no-referrer`, and `DENY`. A failed commit is the same 500 JSON, not plain text, and does not say the database is locked. The access log contains the request ids and not the secret. |
| Failure cases | E2E; failure cases are covered by the expected response. |
| Artifact | None. The test states each check. |

### `mobile-gate-guests` Gate guest list errors

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/gate-guests.test.ts` |
| Purpose | The gate screen reads a paged guest list and the dining counts, and turns arrival and departure refusals into sentences the gate can act on. Expected and In the hall keep separate cache keys so a return visit can skip the skeleton. |
| Actor | Gate, warden, or provost. |
| Preconditions | None. The checks do not call the hall. |
| Action | Map `payment_required`, `guest_not_expected` for an expected guest and for a guest already in the hall, and `guest_not_in_hall`. Read a page that includes `total`, and the occupancy counts. Form cache keys for both buckets and a trimmed search. |
| Expected response | Unpaid arrival says to send the guest to the warden to pay, and that the gate cannot mark payment. A guest who is not expected means check the stay is approved and today is inside the stay dates, and if it is not approved or the dates do not cover today, send them to the Hall Office. A guest already in the hall says they have already arrived. Departure of someone who is not inside says they are not in the hall. A page without `total` is refused. In the hall and should have left stay distinct lines. Expected and In the hall keys differ; search is trimmed and capped at 80 characters. |
| Failure cases | Isolated: the guests screen is not driven here. Showing a payment refusal as a generic failure would be the failure. |
| Artifact | None. The test states each check. |

### `mobile-guest-payment` Guest payment status and receipt rules

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/payment-file.test.ts` |
| Purpose | The phone decides which receipt it may send before a warden or the provost uploads it, the resident stay shows paid or not paid, and Guest payments lists stays with a path the hall accepts. |
| Actor | Warden or provost for the receipt and the payments list. Resident reads the status. |
| Preconditions | None. The checks do not call the hall. |
| Action | Classify a HEIC, HEIF, WebP, PNG, JPEG, PDF, and Word file. Decide a PDF at 2 MiB and one byte over. Read a stay with no note and no receipt. Form the Guest payments list path for the first page, a search, and a long search. Form the upload-control props when a draft receipt is present and when it is not. |
| Expected response | HEIC, HEIF, WebP, and PNG are classified as photos. A JPEG receipt upload is named `receipt.jpg`. An identity JPEG keeps a readable stem with a `.jpg` suffix (empty original becomes `ID document.jpg`). A PDF over 2 MiB is refused with "That file is too large. Take a photo of the receipt instead or choose a smaller PDF." Exactly 2 MiB is accepted. Word is refused. Paid and Not paid are the status words. Arrival locks payment. A closed stay locks payment with the closed sentence. The list path is `/guest-stays` with `limit` and `offset` only (and trimmed `q` when searching), never `bucket=approved` (`approved` is a status, not a GuestBucket). The resize and quality steps are in `mobile-prepare-upload`. The upload control gets `fileName` and `previewUri` null so the sheet alone shows the receipt; its label is Add receipt or Replace receipt. |
| Failure cases | Isolated: the payment screen is not driven here. Sending HEIC, a Word file, a PDF over 2 MiB, listing with `bucket=approved`, or passing the draft preview into the upload control would be the failure. |
| Artifact | None. The test states each check. |

### `mobile-offer-document-source` Android upload source alert stays dismissable

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/offer-document-source.test.ts` |
| Purpose | Android Alert shows at most three buttons, so Cancel must be system dismiss (`cancelable: true`) rather than a fourth button that Android drops. |
| Actor | Resident or staff choosing camera, library, or file. |
| Preconditions | None. The check spies on `Alert.alert` with `Platform.OS` set to android. |
| Action | Call `offerDocumentSource` with three handlers. |
| Expected response | Exactly three buttons (Take a photo, Choose a photo, Choose a file) and `{ cancelable: true }`. |
| Failure cases | Isolated: a fourth Cancel button or a non-cancelable alert would be the failure. |
| Artifact | None. The test states each check. |

### `mobile-prepare-upload` A receipt photo is prepared before upload

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/prepare-upload.test.ts` |
| Purpose | The phone decides how to shrink a receipt photo before upload, so a large HEIC, HEIF, or PNG does not fail on the 2 MiB server limit. |
| Actor | Warden or provost. |
| Preconditions | None. The checks do not call the hall or the image encoder. |
| Action | Read the target size and the quality steps. Plan a 4032×3024 HEIC, PNG, and JPEG, a small PNG, a PDF, an unsupported file, and a photo with no size. Read size for a file-picker JPEG whose width and height were omitted, and for a URI that cannot be measured. |
| Expected response | The target is 1.5 MiB, under 2 MiB. Quality starts at 0.8 and steps down to a floor of 0.4, and no step goes below that floor. HEIC, PNG, and JPEG become a JPEG whose long side is at most 2000. A smaller photo is not enlarged. A PDF stays a PDF. An unsupported file is refused with "Choose a photo or a PDF". A photo planned at 0×0 is refused with "That photo could not be read". A file-picker JPEG with unknown size is measured before planning; measurement failure alone refuses. |
| Failure cases | Isolated: the payment screen and the encoder are not driven here. Keeping a PNG, starting above or below 0.8, enlarging a small photo, or refusing a measurable file-picker JPEG would be the failure. |
| Artifact | None. The test states each check. |

### `mobile-onboard-room` A full room returns her to the room step

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/mobile-onboard-room.test.ts` |
| Purpose | When signup says the room is full, the phone goes back to the room step and reloads the room list. A taken enrolment still goes to the first step. Other refusals stay where she is. Continue walks all four pages (person, student ID, guardian, room) and submits on the last. |
| Actor | Resident signing up. |
| Preconditions | None. `signupRecovery` and the signup step helpers in `mobile/src/onboard-room.ts` are pure. The onboard screen calls them and reloads `GET /api/v1/auth/onboard/options` only for a full room. Typed fields stay in the screen state. |
| Action | Ask with the room-full sentence, the taken-enrolment sentence, and an unreachable sentence. Walk `walkSignupPages` from step 0 through the last step. Check that step 3 is allowed after step 2 and that the last step submits. Run with `npm test` in `mobile/`. |
| Expected response | The room-full sentence returns step 3 and refetch. The taken enrolment returns step 0 and does not refetch. Any other sentence returns nothing, so the screen keeps the current step. The walk is `[0, 1, 2, 3]`; advancing to step 3 is allowed; step 3's Continue action is submit. An identity step without a prepared file cannot continue. |
| Failure cases | Isolated: the onboard screen is not driven here. Leaving her on the submit step after the room filled, or refusing step 3 after the guardian page, is the failure. |
| Artifact | None. The test states each check. |

### `mobile-identity-document` A resident with no identity document is sent to upload it, and the form sends the document, kind, and trimmed note

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/identity-document.test.ts` |
| Purpose | A resident who signs in without a stored identity document is told to upload her student ID and is taken to the upload screen, instead of a retry that cannot work. The document part of a multipart request carries the file, its kind, and the note, trimmed, and leaves a blank note out. |
| Actor | Resident who signed in without a stored identity document, or a resident storing her own document. |
| Preconditions | None. The checks do not call the hall. They call the pure `isIdentityDocumentRequired` and `identityDocumentForm` helpers in `mobile/src/identity-document.ts`. |
| Action | Match the hall's code `identity_document_required`, no code, another code, and an empty code. Build the upload form with a note that has surrounding spaces and with a blank note, and inspect the appended `document` part for a `bytes()` method instead of a legacy `uri` field. Run with `npm test` in `mobile/`. |
| Expected response | Only `identity_document_required` matches. The form carries `kind` `student_id` and the trimmed note, and appends a `document` part with `name`, `type`, `bytes()` returning the file bytes, and no `uri` field. A blank note is left out of the form, and the `document` part is still there. |
| Failure cases | Isolated: the Profile and Home screens and the upload screen are not driven here. Treating any other failure as a missing identity document, sending an untrimmed note, sending a blank note field, or emitting a `{ uri }` object without `bytes()` for Expo fetch, would be the failure. |
| Artifact | None. The test states each check. |

### `mobile-multipart-file` Multipart file parts expose bytes() for Expo fetch

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/multipart-file.test.ts` |
| Purpose | Every mobile multipart upload passes `{ name, type, bytes() }` so Expo SDK 57's `fetch` reads the file bytes instead of throwing on a legacy `{ uri }` object, and re-reading succeeds when an upload retries after token refresh. |
| Actor | Phone user uploading a student ID, guest ID, or payment evidence. |
| Preconditions | None. The check calls `multipartFilePart` in `mobile/src/multipart-file.ts` with a stubbed byte reader. |
| Action | Build a part from a JPEG file metadata record, call `bytes()` twice, and inspect the part keys. Run with `npm test` in `mobile/`. |
| Expected response | The part carries `name` and `type`, omits `uri`, and calls the reader with the file URI on both `bytes()` invocations, resolving to the expected `Uint8Array`. |
| Failure cases | Isolated: the native `expo-file-system` reader and HTTP transport are not driven here. Emitting a `{ uri }` object without `bytes()`, or failing on a second read, is the failure. |
| Artifact | None. The test states each check. |

### `mobile-fonts` The app ships only the four font weights it uses

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/fonts.test.ts` |
| Purpose | The app loads exactly four font weights (SourceSans3 400 and 600, SourceSerif4 600, IBMPlexMono 500), each imported from its own weight directory so Metro does not bundle every weight of the three font packages, and icons come from the per-family Feather and Ionicons entry points so no other vendor icon font is bundled. |
| Actor | Phone user opening the app. |
| Preconditions | None. The check imports the `hallFonts` map in `mobile/src/fonts.ts`. |
| Action | Read the keys of `hallFonts` and check each value is defined. Run with `npm test` in `mobile/`. |
| Expected response | The keys are exactly `IBMPlexMono_500Medium`, `SourceSans3_400Regular`, `SourceSans3_600SemiBold`, and `SourceSerif4_600SemiBold`, each with a font asset. A production export then carries 6 TTFs (the four plus Feather and Ionicons) instead of 65. |
| Failure cases | Isolated: the Metro export is not driven here. Shipping a fifth weight, dropping one the app uses, or importing a font from a package root that requires every weight, is the failure. |
| Artifact | None. The test states each check. The export size is recorded in `~/workspace/bsj-landing/perf/mobile_export_before.txt` and `mobile_export_after.txt`. |

### `query-budgets` A request that reads a list runs a bounded number of queries

| Field | Content |
|---|---|
| Test | `backend/app/shared/tests/test_query_budgets.py` |
| Purpose | A request that reads a list runs a bounded number of database queries, so one query per row, loading a whole table to filter it in Python, or reading the same rows twice cannot land again. Home reads the resident's open outings once, the register summary counts every block in one GROUP BY, the history list carries a LIMIT in SQL, and the third-late count is one GROUP BY for every late resident instead of one COUNT each. Four proof checks show the query log sees a query in a loop, records the SQL, and ignores PRAGMA. |
| Actor | Phone user or staff member opening a list screen. |
| Preconditions | None. The check seeds a warden, a resident with an open outing, and late residents, then signs in. |
| Action | Reset the query log, call the endpoint, and read what the request ran. Run with `pytest` in `backend/`. |
| Expected response | Home runs at most 10 queries with one open-outing read, the register summary at most 16 with one GROUP BY, history at most 8 with a LIMIT on the outing list, and the third-late count is exactly one GROUP BY query. |
| Failure cases | Isolated: the live Turso round trips are not driven here. Running one query per row, loading a whole table to filter it in Python, or reading the same rows twice, is the failure. |
| Artifact | None. The test states each check. |

### `mobile-onboard-form` Signup sends the account and the document in one request

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/onboard-form.test.ts` |
| Purpose | The signup request is one multipart form: the account fields and the identity document together, so no account exists without its document. |
| Actor | Resident signing up. |
| Preconditions | None. The checks do not call the hall. They call the pure `onboardFormData` helper in `mobile/src/onboard-form.ts`. |
| Action | Build the form from a full signup body, a student ID file, and a note. Build it again with a blank course and a blank note. Run with `npm test` in `mobile/`. |
| Expected response | The form carries the full name, enrolment, password, phone, block, room, guardian name and phone, and course, with `kind` `student_id`, the note, and the `document` part. A blank course and a blank note are left out of the form, and the `document` part is still there. |
| Failure cases | Isolated: the signup screen is not driven here. Sending the account without the document, or sending a blank course or note field, is the failure. |
| Artifact | None. The test states each check. |

### `integrity-errors` Plain SQLite and Turso uniqueness errors are both caught

| Field | Content |
|---|---|
| Test | `backend/tests/test_integrity_errors.py` |
| Purpose | Turso's `IntegrityError` is not a `sqlite3.IntegrityError`, so `except sqlite3.IntegrityError` misses it in production and a duplicate create returns 500. `INTEGRITY_ERRORS` in `backend/app/shared/db.py` covers both, and ruff bans the old pattern. `DB_ERRORS` covers both drivers' `OperationalError` and `DatabaseError` the same way. |
| Actor | System. |
| Preconditions | None. No database. |
| Action | Raise each driver's `IntegrityError` with a UNIQUE message inside `try ... except INTEGRITY_ERRORS`. Raise each driver's `OperationalError` and `DatabaseError` inside `try ... except DB_ERRORS`. Check the Turso class is not a subclass of the SQLite class. |
| Expected response | Both integrity errors are caught and the message is intact. Both drivers' operational and database errors are caught. The Turso class is not a `sqlite3.IntegrityError` subclass. |
| Failure cases | Isolated: tests run on plain SQLite, so the end-to-end path cannot raise Turso's error. Catching only `sqlite3.IntegrityError` lets Turso's error escape as a 500. |
| Artifact | None. The test states each check. |

### `mobile-list-cache` Tab and filter restore skips the skeleton

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/list-cache.test.ts` (used by `useFilteredPagedList` on staff lists) |
| Purpose | A list that already loaded for a tab or filter restores its first page and refreshes quietly. A brand-new key clears and loads. Only the first page is remembered. |
| Actor | Anyone using a staff or resident list that switches tabs or filters. |
| Preconditions | None. The checks do not call the hall. |
| Action | Remember a first page and a later page under one key. Remember a first-page error. Open a hit and a miss. Drop named keys. |
| Expected response | The later page does not replace the first-page snapshot. An error snapshot has no rows. A hit revises then loads. A miss clears then loads. Forgotten keys are gone. |
| Failure cases | Isolated: the screens are not driven here. Clearing on every return visit would be the failure. |
| Artifact | None. The test states each check. |

### `mobile-office-settings-cache` Office settings keep last-good hours on revisit

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/office-settings-cache.test.ts` |
| Purpose | Opening office settings again shows the last-good hall hours and notice texts while a refresh runs. Sign-out drops that memory so the next account does not see it. |
| Actor | Provost, in office settings. |
| Preconditions | None. The checks do not call the hall. |
| Action | Remember hours, then notices, update hours only, then forget. |
| Expected response | A revisit reads the remembered hours and texts. Updating hours leaves the texts. Forget clears both. |
| Failure cases | Isolated: the settings screen is not driven here. Blanking the form on every remount, or keeping another account's hours after sign-out, is the failure. |
| Artifact | None. The test states each check. |

### `mobile-list-page` List loading, failure, and the next page

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/list-page.test.ts` |
| Purpose | Every phone list uses one rule for a first page, a later page, a failed refresh, and a retry, so a retry does not drop or repeat rows. |
| Actor | Resident, gate, warden, or provost, through the phone. |
| Preconditions | None. `mobile/src/list-page.ts` is pure. The screens call it. Jest does not open a screen. |
| Action | Ask for placeholder motion with reduce motion on and off. Merge a first page, append a second page that repeats an id, and append that page again. Accept a later-page failure, then retry it. Accept a first-page failure, then a refresh failure after one row is loaded. Ask whether Show older is offered for a list that loads only on request: never loaded, loaded with more, one page failed, all loaded, and loaded empty. Ask whether a short list should load another page without a scroll: content shorter than the screen with more rows, content taller than the screen, list ended, busy, page failed, a page that added nothing, and no measurement yet. |
| Expected response | Reduce motion is `still`. Motion allowed is `shimmer`. The merged ids are `a`, `b`, `c` once. A later-page failure keeps `a`, sets `pageError`, and does not ask for another page until retry. The retry is `a`, `b` with no page error. A first-page failure has no rows and an inline error. A failed refresh keeps `a` and sets that error. Show older is offered before the first load and while more rows remain. It is not offered after a failed first load, while a later page has failed, once every row is loaded, or when the list loaded empty. A short list keeps loading while more rows remain and the content is no taller than the screen. It stops when the content can scroll, the list has ended, a load is already running, a page has failed, a page added nothing, or the list has not been measured. |
| Failure cases | Isolated: the screens are not driven here. Dropping loaded rows, repeating an id, or fetching the next page again while that page has already failed would be the failure. |
| Artifact | None. The test states each check. |

### `mobile-page-size` Screens share one page query

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/page-size.test.ts` |
| Purpose | A screen that writes its own `limit` on a list request is refused. The only `limit` queries are `pageQuery` and `recentGateQuery` in `mobile/src/list-page.ts`. |
| Actor | System job. |
| Preconditions | The phone source is on disk. No screen is opened. |
| Action | Read every file under `mobile/src/app` and `mobile/src/components`, and `mobile/src/session.tsx`. A line matching `limit` followed by `=` or `:` is a private page size. |
| Expected response | No such line. |
| Failure cases | Isolated: the check reads source. A screen that calls `staffRequest` or `authorized` with its own `limit` would page differently from the shared hook. |
| Artifact | None. The test states each check. |

### `mobile-delayed-loading` List skeletons wait, then stay

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/delayed-loading.test.tsx` |
| Purpose | A fast list keeps what is already on screen. A slow list shows a skeleton only after a short wait, and that skeleton does not flash away. An error shows its retry at once. |
| Actor | Resident, gate, warden, or provost, through the phone. |
| Preconditions | None. Jest fake timers. No screen and no database. |
| Action | Load that finishes before 200ms. Load that is still going at 200ms. Hide that skeleton before 400ms have passed, then after. Load that fails while the skeleton is up. |
| Expected response | The fast load never shows a skeleton. The slow load shows one at 200ms and keeps it until 400ms after it appeared. The failure shows retry without waiting out that 400ms. |
| Failure cases | Isolated: the screens are not driven here. A skeleton at 100ms, a skeleton that vanishes as soon as the rows arrive, or a retry that waits for the skeleton, would be the failure. |
| Artifact | None. The test states each check. |

### `mobile-row-layout` Large text keeps the reason and the history date whole

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/row-layout.test.ts` |
| Purpose | A staff Requests place stays on the kind's line at the default text size, and moves to its own line above that size. A History date wraps to two lines only when it crosses midnight, and above the default size every date may use as many lines as it needs. |
| Actor | Resident or warden, through the phone. |
| Preconditions | None. No screen is opened. |
| Action | `crossesMidnight` on a same-day span, a cross-midnight span, and a home-going day range. `historyPartsLayout` at font scale 1 and above 1. `requestsPlaceOnOwnLine` for one part and for several, at scale 1 and above 1. |
| Expected response | Only the cross-midnight span is detected. At scale 1 that span sets `keepParts` 0 and leaves the two-line default, and the other dates do not wrap. Above scale 1 every date sets `wrapLines` 0. The place leaves the line only when there is more than one part and the scale is above 1. |
| Failure cases | Isolated: the rows are not drawn here. A same-day date wrapping at the default size, a home-going range still capped at two lines when the text is larger, or the place leaving the line at the default size, would be the failure. |
| Artifact | None. The test states each check. |

### `mobile-guest-decision-facts` Staff guest review shows roommate and provost decisions

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/guest-decision-facts.test.ts` |
| Purpose | The staff guest review sheet reads each recorded decision and whether the stay is still waiting on a roommate or the provost, and shows that as fact rows. |
| Actor | Warden or provost, through the phone. |
| Preconditions | None. The checks do not call the hall. |
| Action | Read a stay whose roommate has approved and whose provost has not. Read a stay where one roommate has approved and another is still waiting. Read a stay still waiting on both. Read a stay with no roommate, including one whose waiting flag is set while roommate approval is not required. Read a stay a roommate has declined. Read a stay the provost has approved while a roommate is still waiting. Read a decision array that is not decisions. |
| Expected response | An approval is the person's name, approved, and the hall time (`30 September 2026, 7:00 PM`). A decline uses declined. Waiting is the word waiting. A stay with no roommate has no roommate line. Recorded decisions come before a party who is still waiting. A decision array that is not decisions leaves the relation and drops the decision rows. A body that is not an object is refused. |
| Failure cases | Isolated: the review sheet is not opened here. Hiding a recorded decision, showing waiting when that party is not required, or inventing a roommate line for a resident who lives alone, would be the failure. |
| Artifact | None. The test states each check. |

### `mobile-guest-decision-queue` Staff queue keeps a guest stay that is still pending

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/guest-decision-queue.test.ts` |
| Purpose | After a hall decision on a guest stay, the staff queue drops the row only when the stay is approved or rejected. A stay that is still pending stays in the queue. |
| Actor | Provost, through the phone. |
| Preconditions | None. The checks do not call the hall. |
| Action | Ask whether a pending stay, an approved stay, a rejected stay, a cancelled stay, and an empty status leave the queue. |
| Expected response | Approved and rejected leave. Pending, cancelled, and an empty status stay. |
| Failure cases | Isolated: the requests screen is not opened here. Dropping a stay that is still pending, or keeping one that is approved or rejected, would be the failure. |
| Artifact | None. The test states each check. |

### `office-resident-offboard` Provost offboard frees the bed and keeps history

| Field | Content |
|---|---|
| Test | `backend/app/staff/office/tests/test_offboard.py` |
| Purpose | The provost ends residency for one resident or a list. The room is freed, sign-in fails, enrolment can be reused, and finished history stays. A resident who is outside or still has a guest in the hall is refused. Bulk continues after a refusal. |
| Actor | Provost. Warden is refused. |
| Preconditions | Active residents with a finished outing, permission, departed guest stay, and guardian message. Optional: one resident outside; one with a guest in hall. |
| Action | `POST /api/v1/admin/residents/{id}/offboard`; `POST /api/v1/admin/residents/offboard` with `resident_ids` (1–100). Repeat after leave. Attempt while outside or guest in hall. Warden call. |
| Expected response | Single leave returns 200 `outcome` ok. Sign-in with the old enrolment fails. The bed is free for a new resident. History rows remain. Repeat is 200 ok with no second audit. Outside or guest in hall is 409 `account_in_use`. Unknown id is 404. Warden is 403. Bulk returns one result per id; a refused outside resident does not stop the others. Empty or oversized list is 422. |
| Failure cases | No token is 401. Hard-deleting history would fail the keep-history check. |
| Artifact | none |

### `guest-stays-upcoming-older` Resident guest list: upcoming first, older on request

| Field | Content |
|---|---|
| Test | `backend/app/residents/guests/tests/test_upcoming_older.py` |
| Purpose | The resident's Guest stays tab shows only stays still ahead of her. Older stays load when she asks, a page at a time. |
| Actor | Resident. |
| Preconditions | Frozen hall date 2026-09-30. Her stays: approved not yet arrived (starts 10-10), approved arrived (ends 10-02), approved paid and unpaid ending 10-02, rejected, and approved ended 09-28. Another resident has a pending stay. A second case has one stay that has left and one that is cancelled. |
| Action | `GET /api/v1/me/guest-stays?when=upcoming`, `?when=past`, `?when=past&limit=1&offset=0` and `offset=1`, no `when` with `limit=500`, and `?when=soon`. |
| Expected response | Upcoming is the four open stays, soonest start first, total 4. Past is the rejected stay then the ended stay, latest end first, total 2. Paging by one returns each past stay once. The two lists together equal the unfiltered list, and the other resident's stay is in neither. `when=soon` is 422. A stay that has left, and a cancelled stay, are past, and upcoming is then empty. |
| Failure cases | Invalid `when` is 422. A stay in both lists, or in neither, fails the union check. |
| Artifact | None. The test states each check. |

### `permission-transitions` Permission status moves

| Field | Content |
|---|---|
| Test | `backend/app/residents/permissions/tests/test_transitions.py` |
| Purpose | Each permission status moves only along the allowed pairs. A waiting permission whose departure is past the submit clock skew expires with no decider. |
| Actor | None (domain). |
| Preconditions | The hall from `hall-created` exists. One resident and one warden. One permission row in the source status. |
| Action | Move that row from each known status to each known status. Expire passed permissions at 2026-09-30T13:00:00Z: one waiting row whose departure has passed, one waiting row whose departure is still ahead, and one approved row whose return is still ahead. |
| Expected response | An allowed pair changes the status and leaves the row. Any other pair refuses and leaves the status. The passed waiting row becomes `expired` with an empty decider. The other two stay as they were. |
| Failure cases | A move that is not in the allowed table raises a refusal and writes nothing. |
| Artifact | none |

### `outing-transitions` Outing status moves

| Field | Content |
|---|---|
| Test | `backend/app/residents/outings/tests/test_transitions.py` |
| Purpose | Each outing status moves only along the allowed pairs. |
| Actor | None (domain). |
| Preconditions | The hall from `hall-created` exists. One resident and one gate account. One outing row in the source status. |
| Action | Move that row from each known status to each known status. |
| Expected response | Planned may become cancelled or outside. Outside may become returned. Any other pair refuses and leaves the status. |
| Failure cases | A move that is not in the allowed table raises a refusal and writes nothing. |
| Artifact | none |

### `guest-stay-transitions` Guest stay status moves

| Field | Content |
|---|---|
| Test | `backend/app/residents/guests/tests/test_transitions.py` |
| Purpose | Each guest-stay status moves only along the allowed pairs. Arrival is a time on an approved stay, not a new status. |
| Actor | None (domain). |
| Preconditions | The hall from `hall-created` exists. One host and one warden. One stay in the source status. |
| Action | Move that row from each known status to each known status. |
| Expected response | Waiting may become approved, rejected, cancelled, or departed (an arrived guest whose stay is still waiting can leave). Approved may become cancelled or departed. Any other pair refuses and leaves the status. |
| Failure cases | A move that is not in the allowed table raises a refusal and writes nothing. |
| Artifact | none |

### `status-moves` Shared compare-and-set status writer

| Field | Content |
|---|---|
| Test | `backend/app/shared/tests/test_status_moves.py` |
| Purpose | Outings, permissions, and guest stays move their status through one writer. It refuses a pair that is not in the caller's allowed table before any write, and only moves rows still in a source status. |
| Actor | None (domain). |
| Preconditions | An in-memory table with three waiting rows: two for one owner (one flagged) and one for another owner. An allowed table of waiting to approved and approved to done. |
| Action | Move waiting to approved with an owner match and a note; with an owner match and a fixed flagged condition; the same row twice; waiting to done; with an unknown column; with no source status. |
| Expected response | The owner match moves both of that owner's rows, sets `updated_at` and the note, and returns them. The condition narrows the move to the flagged row. A second move of a moved row returns nothing and leaves it approved. |
| Failure cases | Waiting to done raises a refusal naming both statuses and writes nothing. An unknown column and an empty source list raise a value error and write nothing. |
| Artifact | none |

### `mobile-network-state` A failed call says offline or the hall could not be reached

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/network-state.test.ts` |
| Purpose | A failed call tells the user she is offline when the phone has no connection, and that the hall could not be reached when the phone is connected. A failed call that already carries one of those messages keeps it. |
| Actor | Resident or staff whose call to the hall fails. |
| Preconditions | None. `messageForNetworkState`, `networkFailureMessage`, and `transportMessage` in `mobile/src/network-state.ts` are pure except for the phone's network state, which the test mocks. |
| Action | Call `messageForNetworkState` with no connection, connected, and unknown states, including connected without internet. Call `networkFailureMessage` with the mocked network state offline, connected, and failing. Call `transportMessage` with each message, a plain network error, a string, and null. Run with `npm test` in `mobile/`. |
| Expected response | Offline reads "You're offline. Check your connection and try again." Connected, unknown, connected-without-internet, and a failing network check read "The hall could not be reached. Try again." `transportMessage` keeps either message and falls back to the unreachable message for anything else. |
| Failure cases | Isolated: the phone's radio state cannot be driven in the test. The failures are an offline phone told the hall could not be reached, a connected phone told it is offline, and a catch block dropping the message the failed call already carried. |
### `mobile-gate-scan-guidance` A refused scan tells gate staff what to do

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/gate-scan-guidance.test.ts` |
| Purpose | A refused hall-pass scan shows the hall's reason and, under it, what gate staff should do next for that refusal. A late return says to let her in, the late is recorded automatically, and not to turn her away. |
| Actor | Gate staff scanning a hall pass. |
| Preconditions | None. The checks do not call the hall. They call the pure `scanGuidance`, `scanRefusal`, and `readScan` helpers in `mobile/src/staff-gate.ts`. |
| Action | Map each refusal code the hall returns (`unknown_hall_pass`, `resident_suspended`, `duplicate_scan`, `open_outing_exists`, `no_outing_planned`, `permission_not_yet_valid`, `outside_ordinary_hours`, `return_already_planned`, `outing_not_yet_open`, an unknown code, and no code). Build a refusal result from an unknown-pass refusal and from one with no code. Read a late return and an on-time return. Run with `npm test` in `mobile/`. |
| Expected response | An unknown pass says to show it on her phone again and check it is current, because a reissued pass stops the old one working; if it still fails, she goes to the Hall Office and is not let out or in. A suspended resident means no exit, but if she is outside, scan her back in. A duplicate scan means do nothing and do not scan again. An open outing outside means no new exit and the Hall Office. No planned outing means plan it in the app first (or get a permission), then come back to the gate. Too early, for an outing or a permission, means come back at that time, and her phone shows the exact time. Outside ordinary hours means a late-night or home-going permission is needed for the trip. A return already planned means choose a different return time. An unknown code and no code have no second line. A refusal result carries the reason without its full stop and the guidance for its code. A late return says to let her in, the late is recorded automatically, and not to turn her away; it does not say the guardian has been texted, because the guardian is texted only on a third late in the year. An on-time return has no second line. |
| Failure cases | Isolated: the scan screen is not driven here. Showing every refusal as the same bare reason would be the failure. || Artifact | None. The test states each check. |

### `mobile-observability` Mobile Sentry stays quiet without a DSN and scrubs PII and secrets

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/observability.test.ts` |
| Purpose | With no `EXPO_PUBLIC_SENTRY_DSN`, mobile observability stays disabled, never loads the native Sentry module, and returns the root component unchanged. Outgoing events and breadcrumbs drop `user` and `request`, clear breadcrumb `data`, and redact secret pairs, `Authorization` scheme+token values, and hall-pass tokens. |
| Actor | Phone user, on app startup or when an error is reported. |
| Preconditions | None. `EXPO_PUBLIC_SENTRY_DSN` is set to empty in the test; `expo-updates` is mocked. |
| Action | Call `scrubMessage`, `scrubEvent`, `scrubBreadcrumb`, `observabilityEnvironment`, and `observabilityTracesSampleRate`. Call `initObservability()`, `isObservabilityEnabled()`, `reportException(...)`, and `wrapRoot(Dummy)` with an empty DSN. Run with `npm test` in `mobile/`. |
| Expected response | Secret key=value pairs, `Authorization` scheme+token values, and `bsj:v*` hall-pass tokens become `[redacted]`. Events strip `request`, empty `user`, and scrub `message`, `logentry.message`, and `exception.values`. Breadcrumbs scrub `message` and empty `data`. Environment resolves to `development` when `__DEV__` is true and otherwise the Updates channel or `production`; traces sample rate defaults to `0.1`. With an empty DSN, `isObservabilityEnabled()` is `false`, `reportException` does not throw, and `wrapRoot` returns the component unchanged. |
| Failure cases | Isolated: the live Sentry transport and native crash bridge are not opened. |
| Artifact | None. The test states each check. |

### `mobile-profile-identity-prompt` Profile sends a resident with no identity document to upload it

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/profile-identity-prompt.test.tsx` |
| Purpose | A resident who signs in without a stored identity document sees the upload prompt on Profile, not the generic dead-end retry, and the Upload button takes her to the upload screen. Any other failure still shows the generic message and a retry. Once the home call succeeds, her profile loads. |
| Actor | Resident who signed in without a stored identity document. |
| Preconditions | None. The checks do not call the hall. They render Profile with a stubbed session whose home load returns the case under test. |
| Action | Load Profile with the home load failing with code `identity_document_required`. Press the Upload button. Load Profile with the home load failing with no code. Load Profile with the home load succeeding. Run with `npm test` in `mobile/`. |
| Expected response | The identity failure shows "Upload your student ID to use the hall." and an "Upload student ID" button, and not "Your profile could not be loaded" or "Try again". Pressing the button routes to "/identity-document". Any other failure shows "Your profile could not be loaded" and "Try again", and not the upload prompt. A successful load shows her name and enrolment, and not the generic message. |
| Failure cases | Isolated: the Home screen and the upload screen are not driven here. Showing the generic retry for a missing identity document, or routing the Upload button anywhere but the upload screen, would be the failure. |
| Artifact | None. The test states each check. |

### `mobile-hall-failure` A failed call keeps the hall's error code

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/hall-http.test.ts` |
| Purpose | A failed call keeps the hall's error code with its message, so a screen can tell a resident with no identity document stored apart from any other failure. |
| Actor | Resident or staff whose call to the hall fails. |
| Preconditions | None. The checks do not call the hall. They call the pure `hallFailure` helper in `mobile/src/hall-http.ts` with a built response. |
| Action | Read a 403 response whose error body carries code `identity_document_required` and a message. Read a 500 response whose body is not JSON. Run with `npm test` in `mobile/`. |
| Expected response | The 403 read keeps the code `identity_document_required` and the message without its full stop. The non-JSON read has no code and reads "The hall could not be reached. Try again." |
| Failure cases | Isolated: the screens that use the code are not driven here. Dropping the code, so every failure looks the same, would be the failure. |

### `contract-and-architecture-guards` OpenAPI tags, schema field names, single-writer SQL, and CNG guards

| Field | Content |
|---|---|
| Test | `backend/tests/test_contract_and_architecture_guards.py` |
| Purpose | Enforces OpenAPI tag-to-prefix alignment, bans generic `title`/`subtitle` schema fields, confines `presence` and `status` SQL writes to `presence.py` and `status_moves.py`, and verifies no checked-in `mobile/ios` or `mobile/android`. |
| Actor | System / CI. |
| Preconditions | Repository tree. |
| Action | Run pytest on `backend/tests/test_contract_and_architecture_guards.py`. |
| Expected response | All 5 guard tests pass. |
| Failure cases | Isolated static/contract checks. |
| Artifact | None. |

### `mobile-app-routes-guard` Expo Router src/app contains only route files

| Field | Content |
|---|---|
| Test | `mobile/src/__tests__/app-routes-guard.test.ts` |
| Purpose | Enforces that every file under `mobile/src/app/` is a `.tsx` route module with a default export. |
| Actor | System / CI. |
| Preconditions | Repository tree. |
| Action | Run Jest on `mobile/src/__tests__/app-routes-guard.test.ts`. |
| Expected response | Passes for all files in `mobile/src/app/`. |
| Failure cases | Isolated static check. |
| Artifact | None. |

