# Begum Sultan Jahan Hall API

API version: **1**

This is the reading copy of [`backend/openapi.yaml`](../../backend/openapi.yaml). Swagger at `/docs` serves that file. Stored data is in [`database.md`](../database/database.md). When an endpoint changes, edit the YAML and regenerate this page from the repository root:

```bash
backend/.venv/bin/python backend/scripts/render_api_md.py
```

Do not edit this page by hand.

## Contents

- [How to call the API](#how-to-call-the-api)
- [Operations](#tag-operations)
  - [GET `/health` — Process health](#get-health)
  - [GET `/ready` — Process readiness](#get-ready)
  - [POST `/api/v1/internal/late-notices` — Run late notices and guest evidence retention](#post-api-v1-internal-late-notices)
- [Auth](#tag-auth)
  - [POST `/api/v1/auth/login` — Sign in](#post-api-v1-auth-login)
  - [POST `/api/v1/auth/refresh` — Exchange a refresh token](#post-api-v1-auth-refresh)
  - [POST `/api/v1/auth/logout` — Sign out](#post-api-v1-auth-logout)
  - [GET `/api/v1/auth/me` — Current account](#get-api-v1-auth-me)
  - [POST `/api/v1/auth/change-password` — Change own password](#post-api-v1-auth-change-password)
  - [POST `/api/v1/auth/onboard` — Resident self-onboard](#post-api-v1-auth-onboard)
  - [POST `/api/v1/auth/onboard/enrolment` — Check an enrolment number](#post-api-v1-auth-onboard-enrolment)
  - [GET `/api/v1/auth/onboard/options` — Onboard room picker](#get-api-v1-auth-onboard-options)
- [Resident](#tag-resident)
  - [GET `/api/v1/me/home` — Resident home](#get-api-v1-me-home)
  - [GET `/api/v1/me/notifications` — Her inbox, newest first, one page](#get-api-v1-me-notifications)
  - [POST `/api/v1/me/notifications/read` — Mark her inbox read, up to an instant](#post-api-v1-me-notifications-read)
  - [POST `/api/v1/me/notifications/{notification_id}/read` — Mark one row of her inbox read](#post-api-v1-me-notifications-notification_id-read)
  - [GET `/api/v1/me/hall-pass` — Hall pass for the outing she can use now](#get-api-v1-me-hall-pass)
  - [POST `/api/v1/me/account/delete` — Delete own account](#post-api-v1-me-account-delete)
  - [POST `/api/v1/me/identity-document` — Upload own identity document](#post-api-v1-me-identity-document)
  - [GET `/api/v1/me/identity-document` — Own identity document metadata](#get-api-v1-me-identity-document)
  - [GET `/api/v1/me/identity-document/file` — Download own identity document](#get-api-v1-me-identity-document-file)
  - [GET `/api/v1/me/history` — Own history](#get-api-v1-me-history)
  - [GET `/api/v1/destinations` — Ordinary outing destinations](#get-api-v1-destinations)
  - [GET `/api/v1/me/outings` — Ordinary outing plans](#get-api-v1-me-outings)
  - [POST `/api/v1/me/outings` — Plan an ordinary outing](#post-api-v1-me-outings)
  - [GET `/api/v1/me/outings/current` — Open outing](#get-api-v1-me-outings-current)
  - [PATCH `/api/v1/me/outings/{outing_id}` — Change a planned outing](#patch-api-v1-me-outings-outing_id)
  - [POST `/api/v1/me/outings/{outing_id}/cancel` — Cancel a planned outing](#post-api-v1-me-outings-outing_id-cancel)
  - [POST `/api/v1/me/expire-passed` — Expire own passed plans and permissions](#post-api-v1-me-expire-passed)
- [Permissions](#tag-permissions)
  - [GET `/api/v1/me/permissions` — Own special permissions](#get-api-v1-me-permissions)
  - [POST `/api/v1/me/permissions` — Request late-night or home going](#post-api-v1-me-permissions)
  - [GET `/api/v1/me/permissions/{permission_id}` — Own permission](#get-api-v1-me-permissions-permission_id)
  - [PATCH `/api/v1/me/permissions/{permission_id}` — Change a pending permission](#patch-api-v1-me-permissions-permission_id)
  - [POST `/api/v1/me/permissions/{permission_id}/cancel` — Cancel own permission](#post-api-v1-me-permissions-permission_id-cancel)
  - [GET `/api/v1/permissions` — Permission queue](#get-api-v1-permissions)
  - [POST `/api/v1/permissions/expire-passed` — Expire passed unused permissions](#post-api-v1-permissions-expire-passed)
  - [GET `/api/v1/permissions/{permission_id}` — Permission for review](#get-api-v1-permissions-permission_id)
  - [POST `/api/v1/permissions/{permission_id}/decision` — Approve or reject a permission](#post-api-v1-permissions-permission_id-decision)
- [Guest Stays](#tag-guest-stays)
  - [GET `/api/v1/me/guest-stays` — Own guest applications](#get-api-v1-me-guest-stays)
  - [POST `/api/v1/me/guest-stays` — Apply for a guest stay](#post-api-v1-me-guest-stays)
  - [GET `/api/v1/me/guest-stays/awaiting-my-approval` — Guest stays awaiting my approval](#get-api-v1-me-guest-stays-awaiting-my-approval)
  - [POST `/api/v1/me/guest-stays/{guest_stay_id}/roommate-decision` — Approve or reject as a roommate](#post-api-v1-me-guest-stays-guest_stay_id-roommate-decision)
  - [GET `/api/v1/me/guest-stays/{guest_stay_id}` — Own guest stay](#get-api-v1-me-guest-stays-guest_stay_id)
  - [PATCH `/api/v1/me/guest-stays/{guest_stay_id}` — Edit own guest stay](#patch-api-v1-me-guest-stays-guest_stay_id)
  - [POST `/api/v1/me/guest-stays/{guest_stay_id}/cancel` — Cancel own guest application](#post-api-v1-me-guest-stays-guest_stay_id-cancel)
  - [POST `/api/v1/me/guest-stays/{guest_stay_id}/identity-document` — Upload a guest identity document](#post-api-v1-me-guest-stays-guest_stay_id-identity-document)
  - [GET `/api/v1/me/guest-stays/{guest_stay_id}/identity-document` — Own guest identity document](#get-api-v1-me-guest-stays-guest_stay_id-identity-document)
  - [GET `/api/v1/me/guest-stays/{guest_stay_id}/identity-document/file` — Download own guest identity document](#get-api-v1-me-guest-stays-guest_stay_id-identity-document-file)
  - [GET `/api/v1/guest-stays` — Guest stays](#get-api-v1-guest-stays)
  - [GET `/api/v1/guest-stays/{guest_stay_id}` — Guest stay for review](#get-api-v1-guest-stays-guest_stay_id)
  - [GET `/api/v1/guest-stays/{guest_stay_id}/identity-document` — Guest identity document for review](#get-api-v1-guest-stays-guest_stay_id-identity-document)
  - [GET `/api/v1/guest-stays/{guest_stay_id}/identity-document/file` — Download a guest identity document](#get-api-v1-guest-stays-guest_stay_id-identity-document-file)
  - [POST `/api/v1/guest-stays/{guest_stay_id}/decision` — Approve or reject a guest stay](#post-api-v1-guest-stays-guest_stay_id-decision)
  - [POST `/api/v1/guest-stays/{guest_stay_id}/payment` — Mark guest payment](#post-api-v1-guest-stays-guest_stay_id-payment)
  - [POST `/api/v1/guest-stays/{guest_stay_id}/payment/evidence` — Upload guest payment evidence](#post-api-v1-guest-stays-guest_stay_id-payment-evidence)
  - [GET `/api/v1/guest-stays/{guest_stay_id}/payment/evidence` — Download guest payment evidence](#get-api-v1-guest-stays-guest_stay_id-payment-evidence)
  - [DELETE `/api/v1/guest-stays/{guest_stay_id}/payment/evidence` — Clear guest payment evidence](#delete-api-v1-guest-stays-guest_stay_id-payment-evidence)
- [Gate](#tag-gate)
  - [POST `/api/v1/gate/scans` — Scan a hall pass](#post-api-v1-gate-scans)
  - [GET `/api/v1/gate/activity/export` — Export gate activity](#get-api-v1-gate-activity-export)
  - [GET `/api/v1/gate/activity` — Recent gate activity](#get-api-v1-gate-activity)
  - [GET `/api/v1/gate/occupancy` — Guest dining occupancy at the gate](#get-api-v1-gate-occupancy)
  - [GET `/api/v1/gate/guests` — Guests for the gate](#get-api-v1-gate-guests)
  - [POST `/api/v1/gate/guests/{guest_stay_id}/arrival` — Record guest arrival](#post-api-v1-gate-guests-guest_stay_id-arrival)
  - [POST `/api/v1/gate/guests/{guest_stay_id}/departure` — Record guest departure](#post-api-v1-gate-guests-guest_stay_id-departure)
- [Register](#tag-register)
  - [GET `/api/v1/register/summary` — Hall register counts](#get-api-v1-register-summary)
  - [GET `/api/v1/register/residents` — Resident register](#get-api-v1-register-residents)
  - [GET `/api/v1/register/residents/{resident_id}` — Resident record](#get-api-v1-register-residents-resident_id)
  - [GET `/api/v1/register/late` — Late list](#get-api-v1-register-late)
  - [GET `/api/v1/register/late-returns` — Late returns, current and past](#get-api-v1-register-late-returns)
  - [GET `/api/v1/register/notifications` — Staff inbox, newest first, one page](#get-api-v1-register-notifications)
  - [POST `/api/v1/register/notifications/read` — Mark the caller's inbox read, up to an instant](#post-api-v1-register-notifications-read)
  - [POST `/api/v1/register/notifications/{notification_id}/read` — Mark one event read for the caller](#post-api-v1-register-notifications-notification_id-read)
- [Devices](#tag-devices)
  - [POST `/api/v1/devices/push-token` — Register this phone for push](#post-api-v1-devices-push-token)
  - [DELETE `/api/v1/devices/push-token` — Stop push to this phone](#delete-api-v1-devices-push-token)
- [Hall office](#tag-hall-office)
  - [GET `/api/v1/admin/residents` — List resident accounts](#get-api-v1-admin-residents)
  - [POST `/api/v1/admin/residents` — Create a resident](#post-api-v1-admin-residents)
  - [POST `/api/v1/admin/residents/offboard` — Offboard residents](#post-api-v1-admin-residents-offboard)
  - [GET `/api/v1/admin/residents/{resident_id}` — Resident account](#get-api-v1-admin-residents-resident_id)
  - [PATCH `/api/v1/admin/residents/{resident_id}` — Update a resident](#patch-api-v1-admin-residents-resident_id)
  - [POST `/api/v1/admin/residents/{resident_id}/hall-pass/reissue` — Reissue a hall pass](#post-api-v1-admin-residents-resident_id-hall-pass-reissue)
  - [POST `/api/v1/admin/residents/{resident_id}/offboard` — Offboard a resident](#post-api-v1-admin-residents-resident_id-offboard)
  - [POST `/api/v1/admin/residents/{resident_id}/identity-document` — Upload a resident identity document](#post-api-v1-admin-residents-resident_id-identity-document)
  - [GET `/api/v1/admin/residents/{resident_id}/identity-document` — Resident identity document metadata](#get-api-v1-admin-residents-resident_id-identity-document)
  - [GET `/api/v1/admin/residents/{resident_id}/identity-document/file` — Download a resident identity document](#get-api-v1-admin-residents-resident_id-identity-document-file)
  - [GET `/api/v1/admin/staff` — List staff accounts](#get-api-v1-admin-staff)
  - [POST `/api/v1/admin/staff` — Create a staff account](#post-api-v1-admin-staff)
  - [PATCH `/api/v1/admin/staff/{user_id}` — Update a staff account](#patch-api-v1-admin-staff-user_id)
  - [POST `/api/v1/admin/users/{user_id}/password` — Reset a password](#post-api-v1-admin-users-user_id-password)
  - [GET `/api/v1/admin/blocks` — List blocks](#get-api-v1-admin-blocks)
  - [POST `/api/v1/admin/blocks` — Create a block](#post-api-v1-admin-blocks)
  - [PATCH `/api/v1/admin/blocks/{block_id}` — Update a block](#patch-api-v1-admin-blocks-block_id)
  - [GET `/api/v1/admin/rooms` — List rooms](#get-api-v1-admin-rooms)
  - [POST `/api/v1/admin/rooms` — Create a room](#post-api-v1-admin-rooms)
  - [PATCH `/api/v1/admin/rooms/{room_id}` — Update a room](#patch-api-v1-admin-rooms-room_id)
  - [GET `/api/v1/admin/destinations` — List destinations](#get-api-v1-admin-destinations)
  - [POST `/api/v1/admin/destinations` — Create a destination](#post-api-v1-admin-destinations)
  - [PATCH `/api/v1/admin/destinations/{destination_id}` — Update a destination](#patch-api-v1-admin-destinations-destination_id)
  - [GET `/api/v1/admin/settings` — Hall settings](#get-api-v1-admin-settings)
  - [PATCH `/api/v1/admin/settings` — Update hall settings](#patch-api-v1-admin-settings)
  - [GET `/api/v1/admin/notifications` — Hall notification settings](#get-api-v1-admin-notifications)
  - [PATCH `/api/v1/admin/notifications` — Update hall notification settings](#patch-api-v1-admin-notifications)
  - [GET `/api/v1/admin/register/export` — Export the register](#get-api-v1-admin-register-export)
  - [GET `/api/v1/admin/sms` — SMS log](#get-api-v1-admin-sms)
  - [POST `/api/v1/admin/sms/guest-digest` — Send the guest-approval digest](#post-api-v1-admin-sms-guest-digest)
  - [GET `/api/v1/admin/audit/export` — Export the audit log](#get-api-v1-admin-audit-export)
  - [GET `/api/v1/admin/audit` — Audit log](#get-api-v1-admin-audit)
- [Payloads](#tag-payloads)

## How to call the API

HTTP contract for the hostel movement system. Stored data is in
`docs/database/database.md`.

This version is the contract. Auth, resident phone (home, history, hall pass,
destinations, ordinary outings, permissions, guest stays, permission-decision
inbox), register, staff
permission queue, staff guest stays, gate scans, guests, and occupancy, and hall office
(settings, notifications, blocks, rooms, destinations, residents, staff, password reset,
audit, SMS log, register export) respond. Swagger on this server is the
review surface for purpose, payload, and response.

JSON names are snake_case. Instants are UTC `YYYY-MM-DDTHH:MM:SSZ`. Calendar
dates are hall-local `YYYY-MM-DD` in Asia/Kolkata. A time of day is `HH:MM`.
A season start is `MM-DD`. A phone number includes the country code, `+`
then digits. Clients show India time on a 12-hour clock and a date as the
day, the month name, and the year. `2026-09-18T13:30:00Z` is shown as
18 September 2026, 7:00 PM. This API returns the stored form.

The caller sends an access token as `Authorization: Bearer`, except on
`GET /health`, `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, and
`POST /api/v1/auth/onboard`.     `POST /api/v1/admin/sms/guest-digest` also
accepts `SMS_DIGEST_TOKEN` as that bearer when the secret is set.
`POST /api/v1/internal/late-notices` accepts `INTERNAL_CRON_TOKEN` as that
bearer (or `X-Internal-Cron-Token`) when the secret is set.

Access tokens last 15 minutes. Refresh tokens last 30 days. An access token
whose `ver` claim does not match the account's `token_version` is refused
(raised on password change, password reset, and suspension).
A password chosen on self-onboard, on change-password, or on a provost
password reset is at least 10 characters and includes an uppercase letter, a
lowercase letter, a number, and a symbol. Passwords are stored as Argon2id.
Residents may self-onboard at `POST /api/v1/auth/onboard` (public on dev). On
that form the resident phone and the guardian phone are Indian mobiles: `+91`
followed by exactly 10 digits. The form selects the block and room and
creates an active resident who can sign in immediately. A warden or the
provost may still create residents. A warden or the provost creates staff;
only the provost may create a provost.
A resident username is the enrolment number.

A resident with no identity-document blob receives 403 `identity_document_required`
on every `/api/v1/me/` route except `POST /api/v1/me/identity-document`,
`GET /api/v1/me/identity-document`, and `POST /api/v1/me/account/delete`.
`GET /api/v1/me/identity-document/file` stays closed until the blob exists.
Sign-in, refresh, logout, `GET /api/v1/auth/me`, change-password, onboard, and
`/api/v1/devices` are outside that gate. A warden or the provost may store and
download the file. Gate staff may not.

Stored state and lifecycles live in `docs/database/database.md`. This file does not
repeat the column list. The reading copy of this contract is `docs/api/api.md`.

| Server | Use |
|---|---|
| `http://localhost:8000` | Local development |
| `https://bsj-hostel-api-dev.fly.dev` | Hosted dev hall API (Fly Singapore; not production) |

JSON names are snake_case. Send `Authorization: Bearer` plus the access token, except where an operation says no token.

## Operations

## <a id="tag-operations"></a>Operations

Process health. No hall data.

| Method | Path | Purpose | Who |
|---|---|---|---|
| GET | `/health` | [Process health](#get-health) | Anyone |
| GET | `/ready` | [Process readiness](#get-ready) | Anyone |
| POST | `/api/v1/internal/late-notices` | [Run late notices and guest evidence retention](#post-api-v1-internal-late-notices) | `Authorization: Bearer` set to `INTERNAL_CRON_TOKEN`, or the same |

### <a id="get-health"></a>GET `/health` — Process health

`health`

**Who.** Anyone. No token.

Reports that the API process is up. It does not check the database.
`e2e_scratch` is present and true only when this process was started
with `E2E_SCRATCH=1` by the throwaway end-to-end server. Production
refuses to start when that variable is set.

**Responses**

#### 200

The process is up.

Body: [Health](#schema-health).

| Field | Required | Type | Notes |
|---|---|---|---|
| `status` | yes | `ok` |  |
| `e2e_scratch` | no | `True` | Present only on the throwaway end-to-end server (`E2E_SCRATCH=1`). Production refuses to start with that variable set. |

**Example**

```json
{
  "status": "ok"
}
```


### <a id="get-ready"></a>GET `/ready` — Process readiness

`ready`

**Who.** Anyone. No token.

Opens the hall database and reports the schema version.
`GET /health` stays shallow.

**Responses**

#### 200

The database opened and the schema version was read.

Body: [Ready](#schema-ready).

| Field | Required | Type | Notes |
|---|---|---|---|
| `status` | yes | `ready` |  |
| `user_version` | yes | integer | Schema version after migrations. minimum 0. |

**Example**

```json
{
  "status": "ready",
  "user_version": 1
}
```

#### 503

The database could not be opened.

Body: [ErrorResponse](#schema-errorresponse).

**Example**

```json
{
  "error": {
    "code": "not_ready",
    "message": "The hall database could not be opened."
  }
}
```


### <a id="post-api-v1-internal-late-notices"></a>POST `/api/v1/internal/late-notices` — Run late notices and guest evidence retention

`post_internal_late_notices`

**Who.** `Authorization: Bearer` set to `INTERNAL_CRON_TOKEN`, or the same. Bearer access token.

Caller: `Authorization: Bearer` set to `INTERNAL_CRON_TOKEN`, or the same
value in `X-Internal-Cron-Token`. The secret is compared in constant time.
When the secret is empty every caller is refused. Idempotent and safe to
run concurrently: records due late guardian SMS/push the same way as a
register read, then deletes guest identity and payment evidence blobs for
stays that ended (`departed`, `rejected`, or `cancelled`) at least
`GUEST_EVIDENCE_RETENTION_DAYS` ago (default 90). Stay metadata and audit
rows stay. GitHub Actions calls this every 10 minutes so a Fly machine
with `min_machines_running = 0` still wakes. Register-triggered late
notices stay. Guest-digest cron stays separate and off.

**Responses**

#### 200

Late notices considered and retention purge counted.

Body: object.

| Field | Required | Type | Notes |
|---|---|---|---|
| `late_notices` | yes | `ok` |  |
| `purged` | yes | object |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).


## <a id="tag-auth"></a>Auth

Sign-in, resident self-onboard, and the onboard room picker under /api/v1/auth. Staff accounts stay office-created. No guardian login. Do not confuse with Register (presence board).

| Method | Path | Purpose | Who |
|---|---|---|---|
| POST | `/api/v1/auth/login` | [Sign in](#post-api-v1-auth-login) | anyone with a hall-issued account |
| POST | `/api/v1/auth/refresh` | [Exchange a refresh token](#post-api-v1-auth-refresh) | Anyone |
| POST | `/api/v1/auth/logout` | [Sign out](#post-api-v1-auth-logout) | Signed-in account |
| GET | `/api/v1/auth/me` | [Current account](#get-api-v1-auth-me) | Signed-in account |
| POST | `/api/v1/auth/change-password` | [Change own password](#post-api-v1-auth-change-password) | Signed-in account |
| POST | `/api/v1/auth/onboard` | [Resident self-onboard](#post-api-v1-auth-onboard) | anyone (no token) |
| POST | `/api/v1/auth/onboard/enrolment` | [Check an enrolment number](#post-api-v1-auth-onboard-enrolment) | anyone (no token) |
| GET | `/api/v1/auth/onboard/options` | [Onboard room picker](#get-api-v1-auth-onboard-options) | anyone (no token) |

### <a id="post-api-v1-auth-login"></a>POST `/api/v1/auth/login` — Sign in

`login`

**Who.** anyone with a hall-issued account. No token.

Caller: anyone with a hall-issued account. A resident uses the enrolment
number as the username. The sample body leaves the password field out of
this repository. The field is required.

An unknown username and a known username with the wrong password both
return the same message, so a caller cannot tell whether the username
exists. A correct password on a suspended account says the account is
suspended and asks the caller to contact the Hall Office. Repeated
attempts from the same client are limited; further attempts return 429.

**Request.** Required.

Body: [LoginRequest](#schema-loginrequest).

| Field | Required | Type | Notes |
|---|---|---|---|
| `username` | yes | string | 1–80 characters. |
| `password` | yes | string | 1–200 characters. |

**Example**

```json
{
  "username": "24-GLLB-118"
}
```

**Responses**

#### 200

New access token and refresh token.

Body: [TokenResponse](#schema-tokenresponse).

| Field | Required | Type | Notes |
|---|---|---|---|
| `access_token` | yes | string |  |
| `token_type` | yes | `bearer` |  |
| `expires_in` | yes | integer | Access token lifetime in seconds. |
| `refresh_token` | yes | string |  |
| `user` | yes | [UserSummary](#schema-usersummary) |  |

#### 401

Sign-in was refused. Unknown username and wrong password share one
message. A suspended account asks the caller to contact the Hall Office.

Body: [ErrorResponse](#schema-errorresponse).

**Username or password is wrong**

```json
{
  "error": {
    "code": "unauthenticated",
    "message": "Username or password is wrong."
  }
}
```

**Account is suspended**

```json
{
  "error": {
    "code": "unauthenticated",
    "message": "This account is suspended. Please contact the Hall Office."
  }
}
```

#### 429

Too many sign-in attempts from this client in a short window.

Body: [ErrorResponse](#schema-errorresponse).

**Example**

```json
{
  "error": {
    "code": "rate_limited",
    "message": "Too many attempts. Try again shortly."
  }
}
```

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-auth-refresh"></a>POST `/api/v1/auth/refresh` — Exchange a refresh token

`refresh`

**Who.** Anyone. No token.

Issues a new access token and a new refresh token. The presented refresh
token is spent once: this call must revoke that session row, or it returns
401 and does not start another session. Overlapping reuse of the same
secret therefore yields one 200 and otherwise 401. A revoked, expired, or
unknown token is refused. Repeated attempts from the same client are
limited; further attempts return 429.

**Request.** Required.

Body: [RefreshRequest](#schema-refreshrequest).

| Field | Required | Type | Notes |
|---|---|---|---|
| `refresh_token` | yes | string |  |

**Responses**

#### 200

Rotated tokens.

Body: [TokenResponse](#schema-tokenresponse).

| Field | Required | Type | Notes |
|---|---|---|---|
| `access_token` | yes | string |  |
| `token_type` | yes | `bearer` |  |
| `expires_in` | yes | integer | Access token lifetime in seconds. |
| `refresh_token` | yes | string |  |
| `user` | yes | [UserSummary](#schema-usersummary) |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 429

Too many refresh attempts from this client in a short window.

Body: [ErrorResponse](#schema-errorresponse).

**Example**

```json
{
  "error": {
    "code": "rate_limited",
    "message": "Too many attempts. Try again shortly."
  }
}
```


### <a id="post-api-v1-auth-logout"></a>POST `/api/v1/auth/logout` — Sign out

`logout`

**Who.** Signed-in account. Bearer access token.

Revokes the caller's refresh tokens.

**Responses**

#### 204

Refresh tokens revoked.

No body.

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-auth-me"></a>GET `/api/v1/auth/me` — Current account

`current_user`

**Who.** Signed-in account. Bearer access token.

The signed-in user, including the resident or staff profile summary.

**Responses**

#### 200

Current account.

Body: [CurrentUser](#schema-currentuser).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `role` | yes | `resident` or `gate` or `warden` or `provost` |  |
| `full_name` | yes | string |  |
| `username` | yes | string |  |
| `status` | yes | `active` or `suspended` |  |
| `resident` | no | [ResidentSummary](#schema-residentsummary) or null |  |
| `staff` | no | [StaffSummary](#schema-staffsummary) or null |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-auth-change-password"></a>POST `/api/v1/auth/change-password` — Change own password

`change_password`

**Who.** Signed-in account. Bearer access token.

Checks the current password, stores a new hash, and revokes refresh tokens.
The new password is at least 10 characters and includes an uppercase letter,
a lowercase letter, a number, and a symbol.

**Request.** Required.

Body: [ChangePasswordRequest](#schema-changepasswordrequest).

| Field | Required | Type | Notes |
|---|---|---|---|
| `current_password` | yes | string | 1–200 characters. |
| `new_password` | yes | string | At least 10 characters, with one uppercase letter, one lowercase letter, one number, and one symbol (a character that is not a letter or number). Shorter than 10 says "Use at least 10 characters." Missing a class says "Include an uppercase letter, a lowercase letter, a number, and a symbol.". 10–200 characters. pattern `^(?=.*[A-Z])(?=.*[a-z])(?=.*[0-9])(?=.*[^A-Za-z0-9]).+$`. |

**Responses**

#### 204

Password changed.

No body.

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-auth-onboard"></a>POST `/api/v1/auth/onboard` — Resident self-onboard

`onboard_resident`

**Who.** anyone (no token). No token.

Caller: anyone (no token). Public resident self-sign-up on dev. Creates
an **active** resident from the phone. Required fields: `full_name`,
`enrolment_number`, `password`, `phone`, `block_id`, `room_id`,
`guardian_name`, and `guardian_phone`. Optional: `course`.

She chooses the block and room on this form from the seeded resident
inventory returned by `GET /api/v1/auth/onboard/options`. The account can
sign in immediately at `POST /api/v1/auth/login`; this call does not
return access or refresh tokens.

Enrolment is unique hall-wide (ignoring capitals) and becomes the
username. Staff cannot use this path. Rate-limited like sign-in. A taken
enrolment is refused on `enrolment_number` before the rest of the form
is needed, and again if signup is sent with that number.

Set `ONBOARD_ENABLED` to false at launch. Signup and the enrolment
check then return the same 403 and do not say whether the number is
already an account. The hall office creates residents instead.

**Request.** Required.

Body: [ResidentOnboardRequest](#schema-residentonboardrequest).

| Field | Required | Type | Notes |
|---|---|---|---|
| `full_name` | yes | string | 1–120 characters. |
| `enrolment_number` | yes | string | Roll / enrolment number. Becomes the username. Unique hall-wide, ignoring capitals. 1–40 characters. |
| `password` | yes | string | First password she chooses. Stored as Argon2id. Not returned. Sample bodies in this repository omit the value; the field is required. At least 10 characters, with one uppercase letter, one lowercase letter, one number, and one symbol (a character that is not a letter or number). Shorter than 10 says "Use at least 10 characters." Missing a class says "Include an uppercase letter, a lowercase letter, a number, and a symbol.". 10–200 characters. pattern `^(?=.*[A-Z])(?=.*[a-z])(?=.*[0-9])(?=.*[^A-Za-z0-9]).+$`. |
| `course` | no | string | Optional. For example B.A. LL.B. (Hons.). at most 120 characters. |
| `phone` | yes | string | The resident's own Indian mobile. +91 followed by exactly 10 digits. Required on self-onboard. Not the guardian phone. Another country or another length says "Use an Indian mobile: +91 and exactly 10 digits.". pattern `^\+91[0-9]{10}$`. |
| `block_id` | yes | uuid | The block selected for self-onboard. The room must belong to it. |
| `room_id` | yes | uuid | The active room selected for self-onboard. |
| `guardian_name` | yes | string | Parent or guardian the hall contacts. 1–120 characters. |
| `guardian_phone` | yes | string | Guardian Indian mobile. +91 followed by exactly 10 digits. Late and return SMS go here. Another country or another length says "Use an Indian mobile: +91 and exactly 10 digits.". pattern `^\+91[0-9]{10}$`. |

**Example**

```json
{
  "full_name": "Aisha Khan",
  "enrolment_number": "24-GLLB-118",
  "phone": "+919811112222",
  "block_id": "00000000-0000-4000-8000-0000000000b1",
  "room_id": "00000000-0000-4000-8000-000000000204",
  "guardian_name": "Rashid Khan",
  "guardian_phone": "+919876543210"
}
```

**Responses**

#### 201

Active resident kept. No access token or refresh token is returned;
sign in with the submitted enrolment number and password.

Body: [ResidentOnboardResponse](#schema-residentonboardresponse).

| Field | Required | Type | Notes |
|---|---|---|---|
| `enrolment_number` | yes | string | Stored spelling of the enrolment number. |
| `status` | yes | `active` |  |
| `message` | yes | string | Ready copy for the phone. Exact sentence for clients. |

**Example**

```json
{
  "enrolment_number": "24-GLLB-118",
  "status": "active",
  "message": "Your account is ready. Sign in with your enrolment number and password."
}
```

#### 422

A field is missing or invalid. A taken enrolment, ignoring
capitals, names `enrolment_number` and says that number is already
an account.

Body: [ErrorResponse](#schema-errorresponse).

**Example**

```json
{
  "error": {
    "code": "validation_error",
    "message": "That enrolment number is already an account.",
    "details": {
      "field": "enrolment_number"
    }
  }
}
```

#### 403

Public signup is off. The message asks her to go to the hall office
and does not say whether an account exists. Code `onboard_closed`.

Body: [ErrorResponse](#schema-errorresponse).

**Example**

```json
{
  "error": {
    "code": "onboard_closed",
    "message": "Ask the hall office to create your account."
  }
}
```

#### 429

Too many onboard attempts from this client in a short window.

Body: [ErrorResponse](#schema-errorresponse).

**Example**

```json
{
  "error": {
    "code": "rate_limited",
    "message": "Too many attempts. Try again shortly."
  }
}
```


### <a id="post-api-v1-auth-onboard-enrolment"></a>POST `/api/v1/auth/onboard/enrolment` — Check an enrolment number

`check_onboard_enrolment`

**Who.** anyone (no token). No token.

Caller: anyone (no token). Used on the enrolment field before the rest
of signup. A free number returns no body. A number that is already an
account, ignoring capitals, names `enrolment_number`. Rate-limited like
sign-in. When `ONBOARD_ENABLED` is false, this check returns the same
403 as signup and does not say whether the number is taken.

**Request.** Required.

Body: object.

| Field | Required | Type | Notes |
|---|---|---|---|
| `enrolment_number` | yes | string | 1–40 characters. |

**Example**

```json
{
  "enrolment_number": "24-GLLB-220"
}
```

**Responses**

#### 204

That enrolment number is free.

No body.

#### 403

Public signup is off. Code `onboard_closed`. The message does not
say whether the enrolment number is already an account.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The enrolment number is already an account, or it is missing.

Body: [ErrorResponse](#schema-errorresponse).

**Example**

```json
{
  "error": {
    "code": "validation_error",
    "message": "That enrolment number is already an account.",
    "details": {
      "field": "enrolment_number"
    }
  }
}
```

#### 429

Too many enrolment checks from this client in a short window.

Body: [ErrorResponse](#schema-errorresponse).

**Example**

```json
{
  "error": {
    "code": "rate_limited",
    "message": "Too many attempts. Try again shortly."
  }
}
```


### <a id="get-api-v1-auth-onboard-options"></a>GET `/api/v1/auth/onboard/options` — Onboard room picker

`onboard_options`

**Who.** anyone (no token). No token.

Caller: anyone (no token). Public list for the resident self-onboard
form only. Returns the four resident blocks A, B, C, and D (by code),
in that order. Utility and any other non-resident block are never
included. A block stays in the list even when every room is taken; its
`rooms` array may be empty.

Each room entry comes from a stored room row. Only active rooms with a
free bed are listed: the resident count is below `rooms.bed_count`, the
same check signup uses. A 2-bed room with one resident stays listed. A
room with no free bed is omitted. Inactive rooms are omitted. The
response does not invent room rows. There is no paging.

Each block is `id` and `name` only. Each room is `id` and `label` only.
Rooms inside a block are ordered by door number. This is not the
provost block or room record.

When `ONBOARD_ENABLED` is false, this call returns 403 `onboard_closed`
and does not list rooms. The message asks her to go to the hall office.
Rate-limited like sign-in.

**Responses**

#### 200

Blocks and rooms the onboard form may offer. Public signup is on.

Body: list of [OnboardBlockOption](#schema-onboardblockoption).

No fields.

**Example**

```json
[
  {
    "id": "01b885ad-e40d-56a4-81ab-2371f654f558",
    "name": "Block-A",
    "rooms": [
      {
        "id": "70ca72d7-95e1-52c9-865e-3663cddb45e5",
        "label": "A-1"
      }
    ]
  },
  {
    "id": "d032aad6-a203-5ea0-ba9a-3a9257edbfc8",
    "name": "Block-B",
    "rooms": [
      {
        "id": "b9d8a3e2-9c67-50e2-a1a4-8f241f823ab1",
        "label": "B-1"
      }
    ]
  },
  {
    "id": "dad52ee9-0b9a-53e2-a792-1dbee295ada9",
    "name": "Block-C",
    "rooms": []
  },
  {
    "id": "f75a0c4d-cf9e-5b03-9ba5-13f77337453d",
    "name": "Block-D",
    "rooms": [
      {
        "id": "df9f29b7-4c46-5373-9de0-36cfcf8b9338",
        "label": "D-40"
      }
    ]
  }
]
```

#### 403

Public signup is off. The message asks her to go to the hall office
and does not list rooms. Code `onboard_closed`.

Body: [ErrorResponse](#schema-errorresponse).

**Example**

```json
{
  "error": {
    "code": "onboard_closed",
    "message": "Ask the hall office to create your account."
  }
}
```

#### 429

Too many onboard-options attempts from this client in a short window.

Body: [ErrorResponse](#schema-errorresponse).

**Example**

```json
{
  "error": {
    "code": "rate_limited",
    "message": "Too many attempts. Try again shortly."
  }
}
```


## <a id="tag-resident"></a>Resident

The resident phone. Ordinary outings, home, destinations, the hall pass, and her identity document under /api/v1/me. Without a stored identity document, those routes return 403 identity_document_required except POST and GET /api/v1/me/identity-document.

| Method | Path | Purpose | Who |
|---|---|---|---|
| GET | `/api/v1/me/home` | [Resident home](#get-api-v1-me-home) | resident |
| GET | `/api/v1/me/notifications` | [Her inbox, newest first, one page](#get-api-v1-me-notifications) | resident |
| POST | `/api/v1/me/notifications/read` | [Mark her inbox read, up to an instant](#post-api-v1-me-notifications-read) | resident |
| POST | `/api/v1/me/notifications/{notification_id}/read` | [Mark one row of her inbox read](#post-api-v1-me-notifications-notification_id-read) | resident |
| GET | `/api/v1/me/hall-pass` | [Hall pass for the outing she can use now](#get-api-v1-me-hall-pass) | resident |
| POST | `/api/v1/me/account/delete` | [Delete own account](#post-api-v1-me-account-delete) | resident |
| POST | `/api/v1/me/identity-document` | [Upload own identity document](#post-api-v1-me-identity-document) | resident |
| GET | `/api/v1/me/identity-document` | [Own identity document metadata](#get-api-v1-me-identity-document) | resident |
| GET | `/api/v1/me/identity-document/file` | [Download own identity document](#get-api-v1-me-identity-document-file) | resident |
| GET | `/api/v1/me/history` | [Own history](#get-api-v1-me-history) | resident |
| GET | `/api/v1/destinations` | [Ordinary outing destinations](#get-api-v1-destinations) | Signed-in account |
| GET | `/api/v1/me/outings` | [Ordinary outing plans](#get-api-v1-me-outings) | resident |
| POST | `/api/v1/me/outings` | [Plan an ordinary outing](#post-api-v1-me-outings) | resident |
| GET | `/api/v1/me/outings/current` | [Open outing](#get-api-v1-me-outings-current) | resident |
| PATCH | `/api/v1/me/outings/{outing_id}` | [Change a planned outing](#patch-api-v1-me-outings-outing_id) | resident |
| POST | `/api/v1/me/outings/{outing_id}/cancel` | [Cancel a planned outing](#post-api-v1-me-outings-outing_id-cancel) | resident |
| POST | `/api/v1/me/expire-passed` | [Expire own passed plans and permissions](#post-api-v1-me-expire-passed) | resident |

### <a id="get-api-v1-me-home"></a>GET `/api/v1/me/home` — Resident home

`resident_home`

**Who.** resident. Bearer access token.

Caller: resident. Her name, hall, block, and room, how many ordinary
outings, late-night outings, and home-going outings she has returned
from, how many permissions she has sent and how many were rejected,
and how many guest stays she has requested, whether an ordinary
outing is inside its show window now (`ordinary_outing_active`),
the posted ordinary-hours clocks (`ordinary_hours`) for the phone
picker, presence, the open outing if there is one, her planned future
ordinary outings (`upcoming_outings`), the permission the resident is
waiting on or cleared to use, the last ten exit and return lines, and
`notifications_unread` and `notifications_unread_count` for her inbox.
`current_outing` carries `expected_return_at` and `grace_ends_at`.
The phone schedules its own return reminder 15 minutes before an
ordinary plan or an approved late-night permission is due back.
While she is outside, only that outing is reminded. Home-going has
no return reminder. The server has no scheduler and sends no
"window ending" push. A reminder can still fire if she returns
early or does not use the outing; the phone drops it on the next
Home load.
`upcoming_outings` is soonest start first. It leaves off returned,
cancelled, outside, and plans whose expected return has already
passed. A plan inside its show window stays on the list with
`can_modify` false. Does not cancel passed plans or expire
permissions; call POST /api/v1/me/expire-passed first when the phone
needs a fresh home screen.

**Responses**

#### 200

Home screen.

Body: [ResidentHome](#schema-residenthome).

| Field | Required | Type | Notes |
|---|---|---|---|
| `resident` | yes | [HomeResident](#schema-homeresident) |  |
| `ordinary_outing_active` | yes | boolean | True when one of her ordinary outings is inside its show window now. That window opens 30 minutes before `starts_at` (a plan made inside that lead is open as soon as it exists) and lasts until the outing ends. Planning a second outing whose window would also be open now is refused while this is true. A later future plan is allowed. About ordinary outings only; `hall_pass_outing_type` covers all types. |
| `ordinary_hours` | yes | [OrdinaryHours](#schema-ordinaryhours) |  |
| `hall_pass_outing_type` | yes | `ordinary` or `late_night` or `home_going` or null | The type of outing whose hall-pass QR is showing now, by the same rule as `GET /api/v1/me/hall-pass`. Null when the QR is hidden. |
| `current_outing` | yes | [Outing](#schema-outing) or null |  |
| `upcoming_outings` | yes | list of [UpcomingOuting](#schema-upcomingouting) | Planned ordinary outings whose expected return is still in the future. Soonest start first. Not returned, cancelled, outside, or already past. |
| `active_permission` | yes | [Permission](#schema-permission) or null | The newest permission in `pending`, `approved`, or `in_use`, if any. |
| `recent_history` | yes | list of [HistoryEvent](#schema-historyevent) |  |
| `notifications_unread` | yes | boolean | True when `notifications_unread_count` is above zero. |
| `notifications_unread_count` | yes | integer | Unread rows in her inbox, any age. Use it for the bell and the app badge. minimum 0. |

**Example**

```json
{
  "resident": {
    "full_name": "Aisha Khan",
    "enrolment_number": "24-GLLB-118",
    "course": "B.A. LL.B. (Hons.)",
    "room_label": "B-204",
    "block_name": "Block-B",
    "presence": "inside",
    "hall_name": "Begum Sultan Jahan Hall",
    "permissions_requested": 0,
    "permissions_rejected": 0,
    "ordinary_returns": 0,
    "late_night_returns": 0,
    "home_going_returns": 0,
    "guest_stays": 0
  },
  "ordinary_outing_active": false,
  "ordinary_hours": {
    "summer_outing_start": "06:00",
    "summer_outing_end": "18:30",
    "winter_outing_start": "06:00",
    "winter_outing_end": "18:30",
    "summer_season_start": "04-01",
    "winter_season_start": "10-01"
  },
  "current_outing": null,
  "upcoming_outings": [
    {
      "id": "00000000-0000-4000-8000-000000000002",
      "place": "Women's College",
      "starts_at": "2026-10-01T04:00:00Z",
      "expected_return_at": "2026-10-01T08:00:00Z",
      "can_modify": true
    }
  ],
  "active_permission": null,
  "notifications_unread": false,
  "notifications_unread_count": 0,
  "recent_history": [
    {
      "event": "returned",
      "place": "Maulana Azad Library",
      "outing_id": "00000000-0000-4000-8000-000000000001",
      "exited_at": null,
      "returned_at": "2026-09-12T15:16:00Z",
      "recorded_by": "Fatima Khan"
    }
  ]
}
```

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-me-notifications"></a>GET `/api/v1/me/notifications` — Her inbox, newest first, one page

`list_resident_notifications`

**Who.** resident. Bearer access token.

Caller: resident. Rows written for her when a warden or the provost
approved or declined her permission or guest stay, when a roommate
is asked to decide a guest stay, when that roommate decides, and
when an outing of hers passed grace while she was out
(`resident_late`, once per outing). Only the last 90 days are
listed; the records themselves are permanent and the decision rows
also stay in GET /api/v1/me/history.
Ordered by (`occurred_at`, `id`) descending. Reading does not mark
anything read.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `cursor` | query | no | string | Opaque `next_cursor` from the previous page. Omit for the first page. A cursor that does not decode is 422 `validation_error`. at most 200 characters. |
| `limit` | query | no | integer | 1–500. default `50`. |
| `filter` | query | no | `all` or `unread` or `needs_action` | `all` (default), `unread`, or `needs_action`. `needs_action` keeps a request still pending or a resident still out late. default `all`. |

**Responses**

#### 200

One page of her inbox.

Body: [ResidentNotificationPage](#schema-residentnotificationpage).

| Field | Required | Type | Notes |
|---|---|---|---|
| `items` | yes | list of [ResidentNotification](#schema-residentnotification) |  |
| `next_cursor` | yes | string or null |  |

**Example**

```json
{
  "items": [
    {
      "id": "00000000-0000-4000-8000-0000000000a1",
      "kind": "permission_decided",
      "record_id": "00000000-0000-4000-8000-0000000000b1",
      "occurred_at": "2026-09-30T13:00:00Z",
      "read_at": null,
      "unread": true,
      "needs_action": false,
      "outcome": "approved",
      "decided_at": "2026-09-30T13:00:00Z",
      "decided_by_name": "Sara Malik",
      "place": "Women's College",
      "guest_name": null,
      "guest_start_date": null,
      "guest_end_date": null,
      "host_name": null,
      "actor_name": null,
      "permission_id": "00000000-0000-4000-8000-0000000000b1",
      "permission_type": "late_night",
      "decision": "approved",
      "departure_at": "2026-09-30T14:00:00Z",
      "expected_return_at": "2026-09-30T18:00:00Z",
      "decided_by": "Sara Malik",
      "created_at": "2026-09-30T13:00:00Z"
    }
  ],
  "next_cursor": null
}
```

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-me-notifications-read"></a>POST `/api/v1/me/notifications/read` — Mark her inbox read, up to an instant

`mark_resident_notifications_read`

**Who.** resident. Bearer access token.

Caller: resident. Marks every unread row of hers read, including
rows older than the listed 90 days. With `up_to` (a UTC instant or
a `next_cursor`), only rows with `occurred_at` at or before that
instant change, so a row that arrived after the phone loaded the
list stays unread. Returns how many changed and what is still unread.

**Request.** Optional.

Body: [NotificationsReadRequest](#schema-notificationsreadrequest).

| Field | Required | Type | Notes |
|---|---|---|---|
| `up_to` | no | string or null | A UTC instant (`YYYY-MM-DDTHH:MM:SSZ`) or a `next_cursor`. Omit for now. at most 200 characters. |

**Example**

```json
{
  "up_to": "2026-09-30T13:00:00Z"
}
```

**Responses**

#### 200

How many rows changed, and the unread count after.

Body: [NotificationsMarked](#schema-notificationsmarked).

| Field | Required | Type | Notes |
|---|---|---|---|
| `marked` | yes | integer | minimum 0. |
| `unread_count` | yes | integer | minimum 0. |

**Example**

```json
{
  "marked": 1,
  "unread_count": 0
}
```

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-me-notifications-notification_id-read"></a>POST `/api/v1/me/notifications/{notification_id}/read` — Mark one row of her inbox read

`mark_resident_notification_read`

**Who.** resident. Bearer access token.

Caller: resident. Idempotent. A row that is not hers is 404.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `notification_id` | path | yes | uuid |  |

**Responses**

#### 200

Her unread count after the change.

Body: [UnreadCount](#schema-unreadcount).

| Field | Required | Type | Notes |
|---|---|---|---|
| `unread_count` | yes | integer | minimum 0. |

**Example**

```json
{
  "unread_count": 2
}
```

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-me-hall-pass"></a>GET `/api/v1/me/hall-pass` — Hall pass for the outing she can use now

`resident_hall_pass`

**Who.** resident. Bearer access token.

Caller: resident. The hall-pass code is still the resident's permanent
token (the gate scans that same code). The phone shows it for one
outing only: the one she can use now, picked by the same rule the gate
scan uses. `qr_payload` is set only while that outing's window is open.
`outing_type` says which kind it is: `ordinary`, `late_night`, or
`home_going`. `place`, `starts_at`, and `expected_return_at` are that
outing's lines. `starts_at` is the planned start of an ordinary
outing, or the permission's departure.

Windows. An ordinary outing opens 30 minutes before `starts_at` and
ends at `expected_return_at`. A late-night or home-going permission
(approved) opens `permission_lead_minutes` before its departure and
ends at its expected return. A plan saved before `starts_at` existed
is open for its hall day. Once she is outside, her outing's QR stays
up until the return scan, for every type, even after the permission
window has ended.

Which outing. If she is outside, that outing. Otherwise, of the
outings open now, a permission beats an ordinary plan, then the
earlier window wins. If none is open, the next one to open comes back
with `qr_visible` false and `qr_visible_from` set, and `qr_payload`
null. With nothing coming, every outing field is null. For an approved
permission she has not used yet, `outing_id` is null and
`permission_id` is set; once she has left, both are set.
The gate scan still decides whether the movement is recorded.

**Responses**

#### 200

Hall pass payload.

Body: [ResidentHallPass](#schema-residenthallpass).

| Field | Required | Type | Notes |
|---|---|---|---|
| `qr_payload` | yes | string or null | Permanent hall-pass text (`bsj:v1:` plus the token) when `qr_visible` is true. Null when the phone must not show a QR yet. The gate still scans this same text. |
| `full_name` | yes | string |  |
| `room_label` | yes | string |  |
| `outing_id` | yes | uuid or null | The outing row this pass is for: a planned ordinary outing, or any outing she is outside on. Null for an approved permission she has not used yet, and when she has nothing coming. |
| `permission_id` | yes | uuid or null | The permission this pass is for. Null for an ordinary outing. |
| `outing_type` | yes | `ordinary` or `late_night` or `home_going` or null | Which kind of outing the pass is for. Null when she has nothing coming. |
| `place` | yes | string or null | Stored place on that outing: the list name, the words typed for Other, or the permission's short place. Same meaning as `place` on an outing. Null when `outing_id` is null. |
| `starts_at` | yes | date-time or null | When she leaves. Null when `outing_id` is null, on a permission outing, and on an ordinary plan saved before this field existed. |
| `expected_return_at` | yes | date-time or null | When she comes back. Null when `outing_id` is null. |
| `qr_visible` | yes | boolean |  |
| `qr_visible_from` | yes | date-time or null | When the QR may be shown. Null when she has nothing coming, and on a plan saved before `starts_at` existed. |
| `qr_visible_until` | yes | date-time or null | Planned outings and permissions close at `expected_return_at`. Null while she is outside, because the outing ends at the return scan. |

**Example**

```json
{
  "qr_payload": "bsj:v1:example-token",
  "full_name": "Aisha Khan",
  "room_label": "B-204",
  "outing_id": "00000000-0000-4000-8000-000000000001",
  "permission_id": null,
  "outing_type": "ordinary",
  "place": "Maulana Azad Library",
  "starts_at": "2026-09-30T08:00:00Z",
  "expected_return_at": "2026-09-30T13:00:00Z",
  "qr_visible": true,
  "qr_visible_from": "2026-09-30T07:30:00Z",
  "qr_visible_until": "2026-09-30T13:00:00Z"
}
```

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-me-account-delete"></a>POST `/api/v1/me/account/delete` — Delete own account

`delete_own_account`

**Who.** resident. Bearer access token.

Caller: resident. She confirms with her current password. The hall
revokes her sessions, cancels planned outings and permissions and
guest stays that have not arrived, frees her room, and removes the
name, phone, guardian, enrolment, hall pass, and identity document from the account.
Sign-in with the old enrolment then fails. History the hall must keep
stays, without her name. Refused while she is outside or a guest of
hers is still in the hall.

**Request.** Required.

Body: [DeleteAccountRequest](#schema-deleteaccountrequest).

| Field | Required | Type | Notes |
|---|---|---|---|
| `password` | yes | string | Her current password, sent once to confirm the deletion. 1–200 characters. |

**Responses**

#### 204

The account can no longer sign in. No body.

No body.

#### 401

Wrong password, or no token. Wrong password says the current
password is wrong. No token says to sign in again.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

`account_in_use` says to return to the hall first, or that a guest
is still in the hall.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-me-identity-document"></a>POST `/api/v1/me/identity-document` — Upload own identity document

`upload_my_identity_document`

**Who.** resident. Bearer access token.

Caller: resident. Multipart field `document`, form field `kind`
(`aadhaar`, `student_id`, or `passport`), and optional `note` of at most
200 characters. This route stays open when she has no document yet, so
signup can finish. The hall reads the file header and ignores the
client's content type. JPEG starts `FF D8 FF`, PNG starts
`89 50 4E 47 0D 0A 1A 0A`, and PDF starts `%PDF-`. Anything else is 415.
Maximum size is 2 MiB; a larger file is 413. An empty or truncated file
is 422. Replacing an existing file returns 200. The first file returns
201. The response is metadata only. The bytes are stored in
`resident_identity_documents`. Lists do not join that table.

A resident with no blob receives 403 `identity_document_required` on
every other `/api/v1/me/` route. The allowlist is this upload and
`GET /api/v1/me/identity-document`. Sign-in, refresh, logout,
`GET /api/v1/auth/me`, change-password, onboard, and `/api/v1/devices`
are not resident-scoped and stay available.

**Request.** Required.

Body: object.

| Field | Required | Type | Notes |
|---|---|---|---|
| `document` | yes | binary | JPEG, PNG, or PDF, at most 2 MiB. The type is taken from the file header. |
| `kind` | yes | `aadhaar` or `student_id` or `passport` |  |
| `note` | no | string | at most 200 characters. |

**Responses**

#### 201

The first identity document is stored. Metadata only.

Body: [IdentityDocument](#schema-identitydocument).

| Field | Required | Type | Notes |
|---|---|---|---|
| `kind` | yes | `aadhaar` or `student_id` or `passport` |  |
| `note` | yes | string or null | at most 200 characters. |
| `original_name` | yes | string | Display name. Path characters are removed. At most 255 characters. |
| `content_type` | yes | `image/jpeg` or `image/png` or `application/pdf` |  |
| `uploaded_at` | yes | string | UTC instant `YYYY-MM-DDTHH:MM:SSZ`. |
| `uploaded_by` | yes | string | User id of the resident or the staff member who stored the file. |

#### 200

A later upload replaced the stored document. Metadata only.

Body: [IdentityDocument](#schema-identitydocument).

| Field | Required | Type | Notes |
|---|---|---|---|
| `kind` | yes | `aadhaar` or `student_id` or `passport` |  |
| `note` | yes | string or null | at most 200 characters. |
| `original_name` | yes | string | Display name. Path characters are removed. At most 255 characters. |
| `content_type` | yes | `image/jpeg` or `image/png` or `application/pdf` |  |
| `uploaded_at` | yes | string | UTC instant `YYYY-MM-DDTHH:MM:SSZ`. |
| `uploaded_by` | yes | string | User id of the resident or the staff member who stored the file. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 413

The file is larger than 2 MiB. Code `payload_too_large`.

Body: [ErrorResponse](#schema-errorresponse).

#### 415

The file header is not JPEG, PNG, or PDF. Code `unsupported_media_type`.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The file is missing, empty, or truncated, `kind` is not one of the
three labels, or `note` is longer than 200 characters. Code
`validation_error`.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-me-identity-document"></a>GET `/api/v1/me/identity-document` — Own identity document metadata

`read_my_identity_document`

**Who.** resident. Bearer access token.

Caller: resident. Metadata only, no bytes. Stays open when no document
is stored, and then returns 404 `not_found`. This is the other route on
the `identity_document_required` allowlist.

**Responses**

#### 200

Stored metadata.

Body: [IdentityDocument](#schema-identitydocument).

| Field | Required | Type | Notes |
|---|---|---|---|
| `kind` | yes | `aadhaar` or `student_id` or `passport` |  |
| `note` | yes | string or null | at most 200 characters. |
| `original_name` | yes | string | Display name. Path characters are removed. At most 255 characters. |
| `content_type` | yes | `image/jpeg` or `image/png` or `application/pdf` |  |
| `uploaded_at` | yes | string | UTC instant `YYYY-MM-DDTHH:MM:SSZ`. |
| `uploaded_by` | yes | string | User id of the resident or the staff member who stored the file. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No identity document is stored. Code `not_found`.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-me-identity-document-file"></a>GET `/api/v1/me/identity-document/file` — Download own identity document

`download_my_identity_document`

**Who.** resident. Bearer access token.

Caller: resident. Not on the allowlist: without a blob this is 403
`identity_document_required`. With a blob, the response type is the
sniffed type. `Cache-Control` is `private, no-store`.
`X-Content-Type-Options` is `nosniff`. The download name is
`identity-document-<user id>.<ext>`.

**Responses**

#### 200

The identity document bytes.

Body: binary.

No fields.

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

No blob yet. Code `identity_document_required`. A non-resident
receives `forbidden`.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

Metadata is missing for a stored blob. Code `not_found`.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-me-history"></a>GET `/api/v1/me/history` — Own history

`resident_history`

**Who.** resident. Bearer access token.

Caller: resident. One row per record that has left live use, newest
`ended_at` first, ordered by (`ended_at`, `id`) descending, one page
at a time (`limit`, `cursor`, `next_cursor`). Nothing is ever dropped
from her history; the phone loads a recent page and asks for older
pages or a date range (`from`, `to`, `on`) on demand.

An ordinary outing is a row in three cases. Unused (`unused` true): no
gate exit, and the planned return has passed, or she cancelled the
plan. `started_at` and `ended_at` are the planned leave and the
planned return. Finished (`unused` false): the gate recorded both the
exit and the return. Those gate times are `started_at` and
`ended_at`. An exit with no return is not a row, even when the
planned return has passed. A future plan she has not cancelled is
not a row.

A late-night or home-going permission is a row when she cancelled it,
when it was rejected, when it was approved and the window ended
without use (`unused` true; status `approved` or `expired`), or when
it was approved and then completed (`unused` false; status
`completed`). `started_at` and `ended_at` are `departure_at` and
`expected_return_at`. A cancelled or rejected permission is `unused`
true on that same window. Pending, and still-open approved or in-use
permissions are not rows.

A guest stay is a row when it was rejected or cancelled (`unused`
true), when it was approved and the stay dates ended without an
arrival (`unused` true), or when it was approved and then departed
(`unused` false; status `departed`). `started_at` and `ended_at` are
the start of `guest_start_date` and the end of `guest_end_date` in
Asia/Kolkata. Pending stays, stays still inside the window, and an
arrived stay that has not departed are not rows.

A guest-stay decision is its own row as soon as it is recorded, even
while the stay is still pending. `notice_kind` names it:
`guest_stay_roommate_decided` (the host, one row per roommate),
`guest_stay_roommate_recorded` (the roommate who decided), or
`guest_stay_decided` (the hall-office approval or rejection, unchanged).
`who` is still the guest name. `guest_stay_id` is the stay that line
opens. `host_name` is the host. `actor_name` is the roommate, or the
warden or the provost who decided on `guest_stay_decided`. `decision` is `approved` or
`rejected`. `started_at` and `ended_at` are that stay's dates. Other
rows leave those fields null.

`who` is the guest name for a guest stay and null otherwise. `place`
is null when the record has nowhere (a guest stay). `exit_recorded_by`
and `return_recorded_by` are staff display names from the gate exit
and return on a finished ordinary outing, or on the outing of a
completed permission. Otherwise both are null. There is no status
field.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `kind` | query | no | `all` or `late_night` or `home_going` or `guest_stay` or `outing` | Omit or `all` for every kind. Otherwise exactly one of `late_night`, `home_going`, `guest_stay`, or `outing`. |
| `on` | query | no | date | One calendar date in Asia/Kolkata, `YYYY-MM-DD`. Omit when she has not chosen a day. A row matches when that hall date is the calendar day of `started_at`, of `ended_at`, or a day between them (inclusive). |
| `from` | query | no | date | First calendar date in Asia/Kolkata, `YYYY-MM-DD`. A row matches when its hall days overlap the range from this date through `to`. Omit for no lower bound. |
| `to` | query | no | date | Last calendar date in Asia/Kolkata, `YYYY-MM-DD`. A row matches when its hall days overlap the range through this date. Omit for no upper bound. |
| `cursor` | query | no | string | Opaque `next_cursor` from the previous page. Omit for the first page. at most 200 characters. |
| `limit` | query | no | integer | 1–500. default `50`. |

**Responses**

#### 200

One page of history rows, newest ended_at first.

Body: [HistoryList](#schema-historylist).

| Field | Required | Type | Notes |
|---|---|---|---|
| `items` | yes | list of [HistoryItem](#schema-historyitem) |  |
| `next_cursor` | yes | string or null | Pass as `cursor` for the next page. Null on the last page. |

**Example**

```json
{
  "items": [
    {
      "id": "00000000-0000-4000-8000-000000000031",
      "kind": "outing",
      "place": "Maulana Azad Library",
      "who": null,
      "started_at": "2026-09-29T20:00:00Z",
      "ended_at": "2026-09-29T21:00:00Z",
      "exit_recorded_by": "Fatima Khan",
      "return_recorded_by": "Sara Malik",
      "unused": false
    },
    {
      "id": "00000000-0000-4000-8000-000000000032",
      "kind": "outing",
      "place": "Women's College",
      "who": null,
      "started_at": "2026-09-29T04:00:00Z",
      "ended_at": "2026-09-29T08:00:00Z",
      "exit_recorded_by": null,
      "return_recorded_by": null,
      "unused": true
    }
  ],
  "next_cursor": null
}
```

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-destinations"></a>GET `/api/v1/destinations` — Ordinary outing destinations

`list_destinations`

**Who.** Signed-in account. Bearer access token.

Active catalog. Named places are alphabetical, ignoring capitals. The
free-text choice, Other, is always last. Any signed-in user may read
it. A warden or the provost edits it. A retired destination stays on file and is
left off this list.

**Responses**

#### 200

Active destinations.

Body: [DestinationList](#schema-destinationlist).

| Field | Required | Type | Notes |
|---|---|---|---|
| `items` | yes | list of [Destination](#schema-destination) |  |

**Example**

```json
{
  "items": [
    {
      "id": "1285f918-cd9c-5ef8-9c04-58a69285211c",
      "name": "J.N. Medical College",
      "source": "preset",
      "status": "active"
    },
    {
      "id": "fc2da7c5-8d65-5680-8034-d8acb69745eb",
      "name": "Maulana Azad Library",
      "source": "preset",
      "status": "active"
    },
    {
      "id": "924e5c75-e9b6-57a9-bb04-720028253526",
      "name": "Shamshad Market",
      "source": "preset",
      "status": "active"
    },
    {
      "id": "df29c4b7-63c5-525d-a9ec-798a980c64c8",
      "name": "Women's College",
      "source": "preset",
      "status": "active"
    },
    {
      "id": "f2008ef3-a1df-5ff0-b936-3466d0914781",
      "name": "Other",
      "source": "custom",
      "status": "active"
    }
  ]
}
```

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-me-outings"></a>GET `/api/v1/me/outings` — Ordinary outing plans

`list_outings`

**Who.** resident. Bearer access token.

Caller: resident. Her planned and outside outings, soonest return
first. Several may fall on the same hall day. A later return today, and
a later day, stay on this list. The open outing is the one she is
outside on, or the soonest plan for today. Does not cancel passed
plans; call POST /api/v1/me/expire-passed (or plan/cancel/scan) first
when the phone needs a fresh list. Paginated with `limit` and `offset`
(default limit 50).

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `limit` | query | no | integer | 1–500. default `50`. |
| `offset` | query | no | integer | minimum 0. default `0`. |

**Responses**

#### 200

Planned and outside outings.

Body: [OutingList](#schema-outinglist).

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [Outing](#schema-outing) |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-me-outings"></a>POST `/api/v1/me/outings` — Plan an ordinary outing

`plan_outing`

**Who.** resident. Bearer access token.

Caller: resident. This is required before an ordinary exit scan. The
scan does not ask for a destination or an expected return. She may hold
several future ordinary outings, including two on the same hall day.
She may plan another future outing while one ordinary outing is inside
its show window, including while she is outside on it. She cannot plan
a second outing whose show window would also be open now. Two planned
or outside outings cannot end at the same instant.

Sets destination, start, and expected return. Does not record the exit.
The gate scan does that. No warden approval. Grace is the hall's
`grace_minutes` added to the expected return, and is returned on the
outing so the phone can show when the guardian would be told.

`starts_at` and `expected_return_at` must both be in the future, the
return after the start, on the same hall day, and inside ordinary hours
on that hall date. The start and the end of ordinary hours are both
included. For now both seasons use 6:00 AM to 6:30 PM (posted hall
rules). Season columns remain so the hall can split them later. A time
before the start is outside ordinary hours. A time after the end needs
late-night permission or home going. When the chosen destination is the
Other row, `destination_text` is required. A planned outing whose
expected return has already passed is cancelled by the system, with no
staff member, before this plan is saved.

**Request.** Required.

Body: [PlanOutingRequest](#schema-planoutingrequest).

| Field | Required | Type | Notes |
|---|---|---|---|
| `destination_id` | yes | uuid |  |
| `destination_text` | no | string | Required when the destination is the Other row. Ignored otherwise. 1–120 characters. |
| `starts_at` | yes | date-time | When she plans to leave. UTC instant. Same hall day as the expected return, inside ordinary hours. |
| `expected_return_at` | yes | date-time |  |

**Example**

```json
{
  "destination_id": "fc2da7c5-8d65-5680-8034-d8acb69745eb",
  "starts_at": "2026-09-30T08:00:00Z",
  "expected_return_at": "2026-09-30T13:00:00Z"
}
```

**Responses**

#### 201

Outing planned. Her presence is unchanged.

Body: [Outing](#schema-outing).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `permission_id` | no | uuid or null | Empty for an ordinary outing. Set when the exit used a permission. |
| `outing_type` | yes | `ordinary` or `late_night` or `home_going` |  |
| `status` | yes | `planned` or `outside` or `returned` or `cancelled` |  |
| `place` | yes | string | List name, the words typed for Other, or the permission's short place. |
| `starts_at` | yes | date-time or null | When she planned to leave. Empty on a permission outing and on an ordinary outing saved before this field existed. |
| `qr_visible` | yes | boolean | True when the phone may show this outing's hall-pass QR now. A planned ordinary outing opens 30 minutes before `starts_at` (a plan made inside that lead is open as soon as it exists) and closes at `expected_return_at`. An outing she is outside on, of any type, stays true until the return scan. |
| `qr_visible_from` | yes | date-time or null |  |
| `qr_visible_until` | yes | date-time or null | `expected_return_at` while the ordinary outing is still planned. Null while she is outside, until the return scan. |
| `expected_return_at` | yes | date-time | UTC instant. Clients show India time on a 12-hour clock. |
| `grace_ends_at` | yes | date-time |  |
| `exited_at` | no | date-time or null | Empty only while an ordinary outing is still planned. Required once the resident has left. |
| `exit_recorded_by_name` | no | string or null | Staff member who scanned the exit. Empty only while exited_at is empty. |
| `returned_at` | no | date-time or null | Empty until the return scan. Required once the resident has returned. |
| `return_recorded_by_name` | no | string or null | Staff member who scanned the return. Empty only while returned_at is empty. |
| `lateness` | yes | `on_time` or `late` | For a planned or outside outing, `late` when now is after `grace_ends_at`; otherwise `on_time`. Returned and cancelled outings keep the value at read time. |
| `created_at` | yes | date-time |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

`outing_window_open` says the new plan's show window would also be
open while another ordinary outing is already inside its window.
`return_already_planned` says she already has an outing ending at
that time. `outside_ordinary_hours` says that start or return is
outside ordinary hours. `permission_required` says that start or
return is outside ordinary hours. Please submit a permission
request.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-me-outings-current"></a>GET `/api/v1/me/outings/current` — Open outing

`current_outing`

**Who.** resident. Bearer access token.

Caller: resident. The outing she is outside on, or the soonest plan
whose return falls on today's hall date, or null. A later plan today
stays on the plan list. A plan for a later day stays there too. Does
not cancel passed plans; call POST /api/v1/me/expire-passed (or
plan/cancel/scan) first when the phone needs a fresh open outing. An
outside outing stays outside. It is late only after grace.

**Responses**

#### 200

Open outing, if any.

Body: [CurrentOuting](#schema-currentouting).

| Field | Required | Type | Notes |
|---|---|---|---|
| `outing` | yes | [Outing](#schema-outing) or null |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="patch-api-v1-me-outings-outing_id"></a>PATCH `/api/v1/me/outings/{outing_id}` — Change a planned outing

`update_outing`

**Who.** resident. Bearer access token.

Caller: resident. She chooses which ordinary plan. The body is the
same as planning: destination, start, and expected return. Allowed
only while that outing is still `planned` and its hall-pass window
is not open. Once the window is open, or she is already outside on
it, this call is refused. Her other plans stay as they are. The same
hour and return rules as planning apply. Grace is recalculated from
the new expected return and the hall's current grace. A passed plan
is cancelled by the system first, with no staff member.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `outing_id` | path | yes | uuid |  |

**Request.** Required.

Body: [PlanOutingRequest](#schema-planoutingrequest).

| Field | Required | Type | Notes |
|---|---|---|---|
| `destination_id` | yes | uuid |  |
| `destination_text` | no | string | Required when the destination is the Other row. Ignored otherwise. 1–120 characters. |
| `starts_at` | yes | date-time | When she plans to leave. UTC instant. Same hall day as the expected return, inside ordinary hours. |
| `expected_return_at` | yes | date-time |  |

**Example**

```json
{
  "destination_id": "df29c4b7-63c5-525d-a9ec-798a980c64c8",
  "starts_at": "2026-09-30T09:30:00Z",
  "expected_return_at": "2026-09-30T12:00:00Z"
}
```

**Responses**

#### 200

Outing changed. Her presence is unchanged.

Body: [Outing](#schema-outing).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `permission_id` | no | uuid or null | Empty for an ordinary outing. Set when the exit used a permission. |
| `outing_type` | yes | `ordinary` or `late_night` or `home_going` |  |
| `status` | yes | `planned` or `outside` or `returned` or `cancelled` |  |
| `place` | yes | string | List name, the words typed for Other, or the permission's short place. |
| `starts_at` | yes | date-time or null | When she planned to leave. Empty on a permission outing and on an ordinary outing saved before this field existed. |
| `qr_visible` | yes | boolean | True when the phone may show this outing's hall-pass QR now. A planned ordinary outing opens 30 minutes before `starts_at` (a plan made inside that lead is open as soon as it exists) and closes at `expected_return_at`. An outing she is outside on, of any type, stays true until the return scan. |
| `qr_visible_from` | yes | date-time or null |  |
| `qr_visible_until` | yes | date-time or null | `expected_return_at` while the ordinary outing is still planned. Null while she is outside, until the return scan. |
| `expected_return_at` | yes | date-time | UTC instant. Clients show India time on a 12-hour clock. |
| `grace_ends_at` | yes | date-time |  |
| `exited_at` | no | date-time or null | Empty only while an ordinary outing is still planned. Required once the resident has left. |
| `exit_recorded_by_name` | no | string or null | Staff member who scanned the exit. Empty only while exited_at is empty. |
| `returned_at` | no | date-time or null | Empty until the return scan. Required once the resident has returned. |
| `return_recorded_by_name` | no | string or null | Staff member who scanned the return. Empty only while returned_at is empty. |
| `lateness` | yes | `on_time` or `late` | For a planned or outside outing, `late` when now is after `grace_ends_at`; otherwise `on_time`. Returned and cancelled outings keep the value at read time. |
| `created_at` | yes | date-time |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

`outing_window_open` says she cannot change this outing while its
window is open, or that she cannot start another outing while one
is inside its window when the new start would open a second show
window. `already_outside` says she is already outside.
`no_outing_planned` says there is no planned outing.
`return_already_planned` says she already has an outing ending at
that time. `outside_ordinary_hours` and `permission_required` are
the same refusals as planning.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-me-outings-outing_id-cancel"></a>POST `/api/v1/me/outings/{outing_id}/cancel` — Cancel a planned outing

`cancel_outing`

**Who.** resident. Bearer access token.

Caller: resident. She chooses which plan. Allowed only while that
outing is `planned` and its hall-pass window is not open. Once the
window is open, or she is already outside on it, this call is refused.
Other plans stay planned, including another return today. An exit that
has already been scanned is closed by a return scan, not by cancel. A
plan whose expected return has already passed is cancelled by the
system first, with no staff member.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `outing_id` | path | yes | uuid |  |

**Responses**

#### 200

Outing cancelled.

Body: [Outing](#schema-outing).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `permission_id` | no | uuid or null | Empty for an ordinary outing. Set when the exit used a permission. |
| `outing_type` | yes | `ordinary` or `late_night` or `home_going` |  |
| `status` | yes | `planned` or `outside` or `returned` or `cancelled` |  |
| `place` | yes | string | List name, the words typed for Other, or the permission's short place. |
| `starts_at` | yes | date-time or null | When she planned to leave. Empty on a permission outing and on an ordinary outing saved before this field existed. |
| `qr_visible` | yes | boolean | True when the phone may show this outing's hall-pass QR now. A planned ordinary outing opens 30 minutes before `starts_at` (a plan made inside that lead is open as soon as it exists) and closes at `expected_return_at`. An outing she is outside on, of any type, stays true until the return scan. |
| `qr_visible_from` | yes | date-time or null |  |
| `qr_visible_until` | yes | date-time or null | `expected_return_at` while the ordinary outing is still planned. Null while she is outside, until the return scan. |
| `expected_return_at` | yes | date-time | UTC instant. Clients show India time on a 12-hour clock. |
| `grace_ends_at` | yes | date-time |  |
| `exited_at` | no | date-time or null | Empty only while an ordinary outing is still planned. Required once the resident has left. |
| `exit_recorded_by_name` | no | string or null | Staff member who scanned the exit. Empty only while exited_at is empty. |
| `returned_at` | no | date-time or null | Empty until the return scan. Required once the resident has returned. |
| `return_recorded_by_name` | no | string or null | Staff member who scanned the return. Empty only while returned_at is empty. |
| `lateness` | yes | `on_time` or `late` | For a planned or outside outing, `late` when now is after `grace_ends_at`; otherwise `on_time`. Returned and cancelled outings keep the value at read time. |
| `created_at` | yes | date-time |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

`outing_window_open` says she cannot change this outing while its
window is open. `no_outing_planned` says there is no planned outing.
`already_outside` says she is already outside.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-me-expire-passed"></a>POST `/api/v1/me/expire-passed` — Expire own passed plans and permissions

`expire_own_passed`

**Who.** resident. Bearer access token.

Caller: resident. Marks this resident's planned ordinary outings whose
expected return has passed as cancelled, marks unused approved
permissions whose expected return has passed as expired, and marks
waiting permissions whose departure is past the submit clock skew as
expired. GET routes do not perform this work. Safe to call before
painting home or lists.

**Responses**

#### 200

Counts of rows updated.

Body: [ExpirePassedResult](#schema-expirepassedresult).

| Field | Required | Type | Notes |
|---|---|---|---|
| `plans_expired` | yes | integer | Planned ordinary outings cancelled because expected return passed. minimum 0. |
| `permissions_expired` | yes | integer | Unused approved permissions marked expired. minimum 0. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


## <a id="tag-permissions"></a>Permissions

Late-night and home-going permissions. Resident requests under /api/v1/me/permissions; warden or provost queue under /api/v1/permissions; a warden or the provost decides.

| Method | Path | Purpose | Who |
|---|---|---|---|
| GET | `/api/v1/me/permissions` | [Own special permissions](#get-api-v1-me-permissions) | resident |
| POST | `/api/v1/me/permissions` | [Request late-night or home going](#post-api-v1-me-permissions) | resident |
| GET | `/api/v1/me/permissions/{permission_id}` | [Own permission](#get-api-v1-me-permissions-permission_id) | resident |
| PATCH | `/api/v1/me/permissions/{permission_id}` | [Change a pending permission](#patch-api-v1-me-permissions-permission_id) | resident |
| POST | `/api/v1/me/permissions/{permission_id}/cancel` | [Cancel own permission](#post-api-v1-me-permissions-permission_id-cancel) | resident |
| GET | `/api/v1/permissions` | [Permission queue](#get-api-v1-permissions) | warden or provost |
| POST | `/api/v1/permissions/expire-passed` | [Expire passed unused permissions](#post-api-v1-permissions-expire-passed) | warden or provost |
| GET | `/api/v1/permissions/{permission_id}` | [Permission for review](#get-api-v1-permissions-permission_id) | warden or provost |
| POST | `/api/v1/permissions/{permission_id}/decision` | [Approve or reject a permission](#post-api-v1-permissions-permission_id-decision) | warden or provost |

### <a id="get-api-v1-me-permissions"></a>GET `/api/v1/me/permissions` — Own special permissions

`list_own_permissions`

**Who.** resident. Bearer access token.

Caller: resident. Newest first. Includes late-night and home going. Each
item is a Permission (no resident_id, resident_name, or room_label — the
caller already is that resident). Does not expire passed permissions;
call POST /api/v1/me/expire-passed first when the phone needs a fresh
status.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `limit` | query | no | integer | 1–500. default `50`. |
| `offset` | query | no | integer | minimum 0. default `0`. |
| `status` | query | no | `pending` or `approved` or `rejected` or `cancelled` or `in_use` or `completed` or `expired` |  |

**Responses**

#### 200

Permission page.

Body: [PermissionPage](#schema-permissionpage).

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [Permission](#schema-permission) | Resident own-list cards. No resident_id/name/room on each row. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-me-permissions"></a>POST `/api/v1/me/permissions` — Request late-night or home going

`submit_permission`

**Who.** resident. Bearer access token.

Caller: resident. A warden or the provost decides later. Also expires this resident's unused approved permissions whose
expected return has passed, and waiting permissions whose departure is past the submit clock skew. Submitting does
not let the resident leave. The hall pass can be used for this permission
only after it is approved and the gate scans it inside the use window.

`departure_at` must not be in the past. A few minutes of clock skew are
allowed. There is no maximum how far ahead the departure may be.
`expected_return_at` must be after `departure_at`. Home going requires
`short_place`, `address`, and `reason`. On the resident phone, home going
is a leave date and a return date: the departure is the start of that
hall day (or the current time when the leave day is today) and the
expected return is the end of the return hall day. A late-night return
is the same hall day as the departure. The only later instant is
12:00 AM on the next hall day. Late-night requires `short_place`
and `reason`, and may include `destination_detail`. `short_place` is
typed on this form. It is not chosen from the ordinary destination list.

**Request.** Required.

One of: [LateNightCreate](#schema-latenightcreate), [HomeGoingCreate](#schema-homegoingcreate).

**LateNightCreate**

| Field | Required | Type | Notes |
|---|---|---|---|
| `permission_type` | yes | `late_night` |  |
| `short_place` | yes | string | Typed by the resident. Not chosen from the ordinary destination list. 1–120 characters. |
| `destination_detail` | no | string | 1–120 characters. |
| `reason` | yes | string | 1–500 characters. |
| `departure_at` | yes | date-time |  |
| `expected_return_at` | yes | date-time |  |

**HomeGoingCreate**

| Field | Required | Type | Notes |
|---|---|---|---|
| `permission_type` | yes | `home_going` |  |
| `short_place` | yes | string | Short place on the warden card, such as Lucknow. 1–120 characters. |
| `address` | yes | string | 1–300 characters. |
| `reason` | yes | string | 1–500 characters. |
| `departure_at` | yes | date-time |  |
| `expected_return_at` | yes | date-time |  |

**late_night**

```json
{
  "permission_type": "late_night",
  "short_place": "Women's College",
  "destination_detail": "Seminar Hall",
  "reason": "Faculty seminar ends at 9:00 PM. Requesting late return to hall.",
  "departure_at": "2026-09-13T13:00:00Z",
  "expected_return_at": "2026-09-13T16:00:00Z"
}
```

**home_going**

```json
{
  "permission_type": "home_going",
  "short_place": "Lucknow",
  "address": "14, Civil Lines, Lucknow, U.P. 226001",
  "reason": "Family visit. Eid with parents.",
  "departure_at": "2026-09-19T02:30:00Z",
  "expected_return_at": "2026-09-21T13:30:00Z"
}
```

**Responses**

#### 201

Permission is pending.

Body: [Permission](#schema-permission).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `permission_type` | yes | `late_night` or `home_going` |  |
| `status` | yes | `pending` or `approved` or `rejected` or `cancelled` or `in_use` or `completed` or `expired` |  |
| `short_place` | yes | string |  |
| `destination_detail` | no | string or null |  |
| `address` | no | string or null |  |
| `reason` | yes | string |  |
| `departure_at` | yes | date-time |  |
| `expected_return_at` | yes | date-time |  |
| `decision_note` | no | string or null |  |
| `decided_at` | no | date-time or null |  |
| `decided_by` | no | string or null | Display name of the warden or the provost who decided. Not a user id. Empty while waiting. |
| `created_at` | yes | date-time |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-me-permissions-permission_id"></a>GET `/api/v1/me/permissions/{permission_id}` — Own permission

`get_own_permission`

**Who.** resident. Bearer access token.

Caller: resident. Refuses another resident's permission. Does not expire
a passed approved permission; call POST /api/v1/me/expire-passed (or a
write such as cancel) when the phone needs a fresh status.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `permission_id` | path | yes | uuid |  |

**Responses**

#### 200

Permission.

Body: [Permission](#schema-permission).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `permission_type` | yes | `late_night` or `home_going` |  |
| `status` | yes | `pending` or `approved` or `rejected` or `cancelled` or `in_use` or `completed` or `expired` |  |
| `short_place` | yes | string |  |
| `destination_detail` | no | string or null |  |
| `address` | no | string or null |  |
| `reason` | yes | string |  |
| `departure_at` | yes | date-time |  |
| `expected_return_at` | yes | date-time |  |
| `decision_note` | no | string or null |  |
| `decided_at` | no | date-time or null |  |
| `decided_by` | no | string or null | Display name of the warden or the provost who decided. Not a user id. Empty while waiting. |
| `created_at` | yes | date-time |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="patch-api-v1-me-permissions-permission_id"></a>PATCH `/api/v1/me/permissions/{permission_id}` — Change a pending permission

`update_own_permission`

**Who.** resident. Bearer access token.

Caller: resident. Allowed only while the permission is `pending`.
The kind cannot change. The same checks as a new request apply:
departure must not be in the past, the expected return must be
after the departure, and a late-night return stays on that hall day
(12:00 AM the next hall day is allowed). Home going still requires an
address. The permission stays pending.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `permission_id` | path | yes | uuid |  |

**Request.** Required.

One of: [LateNightCreate](#schema-latenightcreate), [HomeGoingCreate](#schema-homegoingcreate).

**LateNightCreate**

| Field | Required | Type | Notes |
|---|---|---|---|
| `permission_type` | yes | `late_night` |  |
| `short_place` | yes | string | Typed by the resident. Not chosen from the ordinary destination list. 1–120 characters. |
| `destination_detail` | no | string | 1–120 characters. |
| `reason` | yes | string | 1–500 characters. |
| `departure_at` | yes | date-time |  |
| `expected_return_at` | yes | date-time |  |

**HomeGoingCreate**

| Field | Required | Type | Notes |
|---|---|---|---|
| `permission_type` | yes | `home_going` |  |
| `short_place` | yes | string | Short place on the warden card, such as Lucknow. 1–120 characters. |
| `address` | yes | string | 1–300 characters. |
| `reason` | yes | string | 1–500 characters. |
| `departure_at` | yes | date-time |  |
| `expected_return_at` | yes | date-time |  |

**Responses**

#### 200

Permission still pending, with the new details.

Body: [Permission](#schema-permission).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `permission_type` | yes | `late_night` or `home_going` |  |
| `status` | yes | `pending` or `approved` or `rejected` or `cancelled` or `in_use` or `completed` or `expired` |  |
| `short_place` | yes | string |  |
| `destination_detail` | no | string or null |  |
| `address` | no | string or null |  |
| `reason` | yes | string |  |
| `departure_at` | yes | date-time |  |
| `expected_return_at` | yes | date-time |  |
| `decision_note` | no | string or null |  |
| `decided_at` | no | date-time or null |  |
| `decided_by` | no | string or null | Display name of the warden or the provost who decided. Not a user id. Empty while waiting. |
| `created_at` | yes | date-time |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

`not_editable` when the permission is no longer pending.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-me-permissions-permission_id-cancel"></a>POST `/api/v1/me/permissions/{permission_id}/cancel` — Cancel own permission

`cancel_permission`

**Who.** resident. Bearer access token.

Caller: resident. Allowed while `pending` or `approved` and unused at
the gate (no exit scan; status is not `in_use`). Not allowed once the
gate has recorded an exit against it.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `permission_id` | path | yes | uuid |  |

**Responses**

#### 200

Permission cancelled.

Body: [Permission](#schema-permission).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `permission_type` | yes | `late_night` or `home_going` |  |
| `status` | yes | `pending` or `approved` or `rejected` or `cancelled` or `in_use` or `completed` or `expired` |  |
| `short_place` | yes | string |  |
| `destination_detail` | no | string or null |  |
| `address` | no | string or null |  |
| `reason` | yes | string |  |
| `departure_at` | yes | date-time |  |
| `expected_return_at` | yes | date-time |  |
| `decision_note` | no | string or null |  |
| `decided_at` | no | date-time or null |  |
| `decided_by` | no | string or null | Display name of the warden or the provost who decided. Not a user id. Empty while waiting. |
| `created_at` | yes | date-time |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

`permission_in_use` when the gate has already recorded an exit against
this permission. Otherwise only pending or approved may be cancelled;
the message names the current status (`not_cancellable`).

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-permissions"></a>GET `/api/v1/permissions` — Permission queue

`list_permissions`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Defaults to `pending`. Ordered by
`created_at`, newest first (`order=newest`). Pass `order=oldest` for
oldest first. Optional filters narrow the page: `block_id` is the block
of the resident's current room; `permission_type` is late-night or home going;
`created_from` and `created_to` are inclusive UTC bounds on
`created_at`; `q` matches the resident's name or room label.
`order=departure` sorts by departure, soonest first. Each item is a PermissionReview (includes resident
identity). Runs the same expiry path as POST /api/v1/permissions/expire-passed
before listing, so stale pending rows leave the queue.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `status` | query | no | `pending` or `approved` or `rejected` or `cancelled` or `in_use` or `completed` or `expired` | Defaults to pending when omitted. |
| `permission_type` | query | no | `late_night` or `home_going` | Limit to late-night or home-going permissions. |
| `block_id` | query | no | uuid | Limit to residents whose current room is in this block. |
| `created_from` | query | no | date-time | Inclusive lower bound on created_at (UTC instant). |
| `created_to` | query | no | date-time | Inclusive upper bound on created_at (UTC instant). |
| `q` | query | no | string | Resident name or room. at most 80 characters. |
| `order` | query | no | `newest` or `oldest` or `departure` | Sort by created_at (newest, oldest) or departure_at (departure). Default newest. default `newest`. |
| `limit` | query | no | integer | 1–500. default `50`. |
| `offset` | query | no | integer | minimum 0. default `0`. |

**Responses**

#### 200

Permission page.

Body: [PermissionReviewPage](#schema-permissionreviewpage).

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [PermissionReview](#schema-permissionreview) | Staff queue rows, including host resident identity. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-permissions-expire-passed"></a>POST `/api/v1/permissions/expire-passed` — Expire passed unused permissions

`expire_passed_permissions`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Marks every unused approved permission whose
expected return has passed as expired. Waiting late-night permissions, and
waiting home-going permissions that span more than one hall day, expire when
departure is past the submit clock skew. A waiting same-day home-going
expires at the end of that hall day. The staff queue list also runs this
path. GET-by-id does not. Safe to call before opening the queue.

**Responses**

#### 200

Count of permissions updated.

Body: [ExpirePassedPermissionsResult](#schema-expirepassedpermissionsresult).

| Field | Required | Type | Notes |
|---|---|---|---|
| `permissions_expired` | yes | integer | Unused approved permissions marked expired. minimum 0. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-permissions-permission_id"></a>GET `/api/v1/permissions/{permission_id}` — Permission for review

`get_permission`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Does not expire a passed approved permission;
call POST /api/v1/permissions/expire-passed first when review needs a
fresh status.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `permission_id` | path | yes | uuid |  |

**Responses**

#### 200

Permission, including the resident's name and room.

Body: [PermissionReview](#schema-permissionreview).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `permission_type` | yes | `late_night` or `home_going` |  |
| `status` | yes | `pending` or `approved` or `rejected` or `cancelled` or `in_use` or `completed` or `expired` |  |
| `short_place` | yes | string |  |
| `destination_detail` | no | string or null |  |
| `address` | no | string or null |  |
| `reason` | yes | string |  |
| `departure_at` | yes | date-time |  |
| `expected_return_at` | yes | date-time |  |
| `decision_note` | no | string or null |  |
| `decided_at` | no | date-time or null |  |
| `decided_by` | no | string or null | Display name of the warden or the provost who decided. Not a user id. Empty while waiting. |
| `created_at` | yes | date-time |  |
| `resident_id` | yes | uuid |  |
| `resident_name` | yes | string |  |
| `room_label` | yes | string |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-permissions-permission_id-decision"></a>POST `/api/v1/permissions/{permission_id}/decision` — Approve or reject a permission

`decide_permission`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Only a `pending` permission can be decided.
Gate staff cannot decide. Before deciding,
expires this permission if it is an unused approved request whose
expected return has already passed, or a waiting request whose departure
is past the submit clock skew. Approval does not create an outing
and does not by itself let a scan succeed before the use window.
Rejection leaves ordinary outings available.

Approval is refused with 409 `permission_overlap` when the resident
already holds an approved or in-use permission whose hours overlap
this one. A permission that starts when another ends is allowed. A
planned ordinary outing in the same hours is not a conflict: it stays
planned, and the permission wins at the gate and on the hall pass.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `permission_id` | path | yes | uuid |  |

**Request.** Required.

Body: [DecisionRequest](#schema-decisionrequest).

| Field | Required | Type | Notes |
|---|---|---|---|
| `decision` | yes | `approved` or `rejected` |  |
| `note` | no | string | at most 500 characters. |

**Example**

```json
{
  "decision": "approved",
  "note": ""
}
```

**Responses**

#### 200

Decision stored.

Body: [PermissionReview](#schema-permissionreview).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `permission_type` | yes | `late_night` or `home_going` |  |
| `status` | yes | `pending` or `approved` or `rejected` or `cancelled` or `in_use` or `completed` or `expired` |  |
| `short_place` | yes | string |  |
| `destination_detail` | no | string or null |  |
| `address` | no | string or null |  |
| `reason` | yes | string |  |
| `departure_at` | yes | date-time |  |
| `expected_return_at` | yes | date-time |  |
| `decision_note` | no | string or null |  |
| `decided_at` | no | date-time or null |  |
| `decided_by` | no | string or null | Display name of the warden or the provost who decided. Not a user id. Empty while waiting. |
| `created_at` | yes | date-time |  |
| `resident_id` | yes | uuid |  |
| `resident_name` | yes | string |  |
| `room_label` | yes | string |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

Only a pending permission can be approved or rejected. The message
names the current status. Code `not_pending`. An approval that
overlaps another approved or in-use permission of the same
resident returns code `permission_overlap`.

Body: [ErrorResponse](#schema-errorresponse).


## <a id="tag-guest-stays"></a>Guest Stays

Guest applications. Resident applies and edits under /api/v1/me/guest-stays. A current roommate lists stays awaiting her and records her yes or no. Warden or provost queue under /api/v1/guest-stays; a warden or the provost records the hall decision. A resident may edit only while the stay is pending and before arrival; the stay stays pending. Gate arrival and departure stay under Gate.

| Method | Path | Purpose | Who |
|---|---|---|---|
| GET | `/api/v1/me/guest-stays` | [Own guest applications](#get-api-v1-me-guest-stays) | resident |
| POST | `/api/v1/me/guest-stays` | [Apply for a guest stay](#post-api-v1-me-guest-stays) | resident |
| GET | `/api/v1/me/guest-stays/awaiting-my-approval` | [Guest stays awaiting my approval](#get-api-v1-me-guest-stays-awaiting-my-approval) | resident |
| POST | `/api/v1/me/guest-stays/{guest_stay_id}/roommate-decision` | [Approve or reject as a roommate](#post-api-v1-me-guest-stays-guest_stay_id-roommate-decision) | resident who is a current roommate of the host |
| GET | `/api/v1/me/guest-stays/{guest_stay_id}` | [Own guest stay](#get-api-v1-me-guest-stays-guest_stay_id) | resident, and only for a stay they host |
| PATCH | `/api/v1/me/guest-stays/{guest_stay_id}` | [Edit own guest stay](#patch-api-v1-me-guest-stays-guest_stay_id) | resident, and only for a stay they host |
| POST | `/api/v1/me/guest-stays/{guest_stay_id}/cancel` | [Cancel own guest application](#post-api-v1-me-guest-stays-guest_stay_id-cancel) | resident |
| POST | `/api/v1/me/guest-stays/{guest_stay_id}/identity-document` | [Upload a guest identity document](#post-api-v1-me-guest-stays-guest_stay_id-identity-document) | the host |
| GET | `/api/v1/me/guest-stays/{guest_stay_id}/identity-document` | [Own guest identity document](#get-api-v1-me-guest-stays-guest_stay_id-identity-document) | the host |
| GET | `/api/v1/me/guest-stays/{guest_stay_id}/identity-document/file` | [Download own guest identity document](#get-api-v1-me-guest-stays-guest_stay_id-identity-document-file) | the host |
| GET | `/api/v1/guest-stays` | [Guest stays](#get-api-v1-guest-stays) | warden or provost |
| GET | `/api/v1/guest-stays/{guest_stay_id}` | [Guest stay for review](#get-api-v1-guest-stays-guest_stay_id) | warden or provost |
| GET | `/api/v1/guest-stays/{guest_stay_id}/identity-document` | [Guest identity document for review](#get-api-v1-guest-stays-guest_stay_id-identity-document) | warden or provost |
| GET | `/api/v1/guest-stays/{guest_stay_id}/identity-document/file` | [Download a guest identity document](#get-api-v1-guest-stays-guest_stay_id-identity-document-file) | warden or provost |
| POST | `/api/v1/guest-stays/{guest_stay_id}/decision` | [Approve or reject a guest stay](#post-api-v1-guest-stays-guest_stay_id-decision) | warden or provost |
| POST | `/api/v1/guest-stays/{guest_stay_id}/payment` | [Mark guest payment](#post-api-v1-guest-stays-guest_stay_id-payment) | warden or provost |
| POST | `/api/v1/guest-stays/{guest_stay_id}/payment/evidence` | [Upload guest payment evidence](#post-api-v1-guest-stays-guest_stay_id-payment-evidence) | warden or provost |
| GET | `/api/v1/guest-stays/{guest_stay_id}/payment/evidence` | [Download guest payment evidence](#get-api-v1-guest-stays-guest_stay_id-payment-evidence) | warden or provost |
| DELETE | `/api/v1/guest-stays/{guest_stay_id}/payment/evidence` | [Clear guest payment evidence](#delete-api-v1-guest-stays-guest_stay_id-payment-evidence) | warden or provost |

### <a id="get-api-v1-me-guest-stays"></a>GET `/api/v1/me/guest-stays` — Own guest applications

`list_own_guest_stays`

**Who.** resident. Bearer access token.

Caller: resident. Stays this resident is hosting. Newest first. Each
item is a GuestStaySummary card; open GET by id for the full GuestStay.
With `when=upcoming` the list holds only stays that are pending or
approved, whose guest has not left, and whose end date is today or
later (hall date), soonest start first. With `when=past` it holds every
other stay, latest end date first. Leave `when` out for all stays.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `limit` | query | no | integer | 1–500. default `50`. |
| `offset` | query | no | integer | minimum 0. default `0`. |
| `when` | query | no | `upcoming` or `past` | Which stays to list. Omit for all. |

**Responses**

#### 200

Guest stay page of GuestStaySummary cards.

Body: [GuestStayPage](#schema-gueststaypage).

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [GuestStaySummary](#schema-gueststaysummary) |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-me-guest-stays"></a>POST `/api/v1/me/guest-stays` — Apply for a guest stay

`submit_guest_stay`

**Who.** resident. Bearer access token.

Caller: resident. Start date must be at least `guest_min_lead_days`
after today in Asia/Kolkata (by default, tomorrow or later). Inclusive
days from start through end must be within `guest_max_inclusive_days`
(by default, 7). Friday 18 September through Monday 21 September is 4 days.
Payment is not taken here. The stay is pending, and
`guest_identity_provided` is false. Roommates and staff are not told
until `POST /api/v1/me/guest-stays/{id}/identity-document` stores the
guest's identity document. Until that file exists, a decision returns
409 `identity_document_required`, and gate arrival does too.

**Request.** Required.

Body: [GuestStayCreate](#schema-gueststaycreate).

| Field | Required | Type | Notes |
|---|---|---|---|
| `guest_name` | yes | string | 1–120 characters. |
| `relation` | yes | string | 1–80 characters. |
| `guest_start_date` | yes | date |  |
| `guest_end_date` | yes | date |  |
| `reason` | yes | string | 1–500 characters. |

**Example**

```json
{
  "guest_name": "Zara Ahmed",
  "relation": "Cousin",
  "guest_start_date": "2026-09-18",
  "guest_end_date": "2026-09-21",
  "reason": "Family wedding in Aligarh. Staying with Aisha, B-204."
}
```

**Responses**

#### 201

Guest stay is pending. Payment is unpaid. The guest identity document is not stored yet.

Body: [GuestStay](#schema-gueststay).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `host_resident_id` | yes | uuid |  |
| `host_name` | yes | string |  |
| `host_room_label` | yes | string |  |
| `guest_name` | yes | string |  |
| `relation` | yes | string |  |
| `guest_start_date` | yes | date |  |
| `guest_end_date` | yes | date |  |
| `inclusive_days` | yes | integer |  |
| `reason` | yes | string |  |
| `status` | yes | `pending` or `approved` or `rejected` or `cancelled` or `departed` |  |
| `payment_status` | yes | `unpaid` or `paid` |  |
| `payment_note` | no | string or null | Off-system payment proof (transaction reference, who collected cash, screenshot mention, and similar). Set when payment is marked paid; null when unpaid. |
| `bucket` | yes | `pending` or `upcoming` or `expected` or `not_expected` or `in_hall` or `should_have_left` or `departed` or `rejected` or `cancelled` |  |
| `decision_note` | no | string or null |  |
| `decided_by` | no | uuid or null | UUID of the warden or the provost who decided. Empty while waiting, and empty if the resident cancels before a decision. Set once a warden or the provost approves or rejects. |
| `decisions` | yes | list of [GuestStayDecision](#schema-gueststaydecision) | Recorded yeses and nos for this stay, oldest first. Empty when nobody has decided yet. A roommate's no is here even though `decided_by` stays empty. |
| `roommate_approval_required` | yes | boolean | True when another active resident currently shares the host's room. |
| `waiting_on_roommate` | yes | boolean | True while the stay is pending and a current roommate has not yet approved. False when she has no roommate, after every current roommate has approved, or once the stay is no longer pending. |
| `waiting_on_provost` | yes | boolean | True while the stay is pending and the provost has not yet approved. |
| `arrived_recorded_by` | no | uuid or null | UUID of the staff member who recorded arrival. Empty until arrival is recorded. |
| `departed_recorded_by` | no | uuid or null | UUID of the staff member who recorded departure. Empty until departure is recorded. |
| `arrived_at` | no | date-time or null |  |
| `departed_at` | no | date-time or null |  |
| `payment_evidence_original_name` | no | string or null | Original client filename when optional payment evidence was uploaded. Empty when no evidence is stored. Never a filesystem path. |
| `payment_evidence_content_type` | no | string or null | Stored content type when evidence exists (`image/jpeg`, `image/png`, or `application/pdf`). Empty when no evidence is stored. |
| `payment_evidence_uploaded_at` | no | date-time or null | UTC instant when evidence was last uploaded. Empty when none. |
| `payment_evidence_uploaded_by` | no | uuid or null | UUID of the warden or provost who uploaded the evidence. Empty when no evidence is stored. |
| `created_at` | yes | date-time |  |
| `guest_identity_provided` | yes | boolean | True when the host has stored the guest's identity document. Lists read this flag from the stay row and do not join the blob. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-me-guest-stays-awaiting-my-approval"></a>GET `/api/v1/me/guest-stays/awaiting-my-approval` — Guest stays awaiting my approval

`list_guest_stays_awaiting_my_approval`

**Who.** resident. Bearer access token.

Caller: resident.

Stays where she is a current active roommate of the host, the stay is
still `pending`, she has not yet recorded a roommate decision, and the
host has stored the guest's identity document. A stay with no document
is absent. Newest first. Each item is a GuestStaySummary card, including the
host's name and room. Her own stays are absent. A stay leaves this
list once she has decided, even while it is still pending on the
hall office.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `limit` | query | no | integer | 1–500. default `50`. |
| `offset` | query | no | integer | minimum 0. default `0`. |

**Responses**

#### 200

Guest stay page of GuestStaySummary cards.

Body: [GuestStayPage](#schema-gueststaypage).

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [GuestStaySummary](#schema-gueststaysummary) |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-me-guest-stays-guest_stay_id-roommate-decision"></a>POST `/api/v1/me/guest-stays/{guest_stay_id}/roommate-decision` — Approve or reject as a roommate

`decide_guest_stay_as_roommate`

**Who.** resident who is a current roommate of the host. Bearer access token.

Caller: resident who is a current roommate of the host.

Her yes or no is stored as a roommate decision. The stay stays
`pending` until every roommate required now and the hall office have
approved. Her no rejects the stay at once and leaves the staff
decision empty. Her yes approves the stay only when the hall office has
already approved and no other current roommate is still required;
`decided_by` is then that warden or provost. Someone who is not a current
roommate receives 403 `forbidden`. A missing stay receives 404
`not_found`. A stay that is not pending receives 409 `not_pending`.
The same roommate deciding again while the stay is still pending
receives 409 `already_decided`. A pending stay with no guest identity
document receives 409 `identity_document_required`.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `guest_stay_id` | path | yes | uuid |  |

**Request.** Required.

Body: [DecisionRequest](#schema-decisionrequest).

| Field | Required | Type | Notes |
|---|---|---|---|
| `decision` | yes | `approved` or `rejected` |  |
| `note` | no | string | at most 500 characters. |

**Example**

```json
{
  "decision": "approved",
  "note": "Fine with me."
}
```

**Responses**

#### 200

Decision stored. The stay may still be pending.

Body: [GuestStay](#schema-gueststay).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `host_resident_id` | yes | uuid |  |
| `host_name` | yes | string |  |
| `host_room_label` | yes | string |  |
| `guest_name` | yes | string |  |
| `relation` | yes | string |  |
| `guest_start_date` | yes | date |  |
| `guest_end_date` | yes | date |  |
| `inclusive_days` | yes | integer |  |
| `reason` | yes | string |  |
| `status` | yes | `pending` or `approved` or `rejected` or `cancelled` or `departed` |  |
| `payment_status` | yes | `unpaid` or `paid` |  |
| `payment_note` | no | string or null | Off-system payment proof (transaction reference, who collected cash, screenshot mention, and similar). Set when payment is marked paid; null when unpaid. |
| `bucket` | yes | `pending` or `upcoming` or `expected` or `not_expected` or `in_hall` or `should_have_left` or `departed` or `rejected` or `cancelled` |  |
| `decision_note` | no | string or null |  |
| `decided_by` | no | uuid or null | UUID of the warden or the provost who decided. Empty while waiting, and empty if the resident cancels before a decision. Set once a warden or the provost approves or rejects. |
| `decisions` | yes | list of [GuestStayDecision](#schema-gueststaydecision) | Recorded yeses and nos for this stay, oldest first. Empty when nobody has decided yet. A roommate's no is here even though `decided_by` stays empty. |
| `roommate_approval_required` | yes | boolean | True when another active resident currently shares the host's room. |
| `waiting_on_roommate` | yes | boolean | True while the stay is pending and a current roommate has not yet approved. False when she has no roommate, after every current roommate has approved, or once the stay is no longer pending. |
| `waiting_on_provost` | yes | boolean | True while the stay is pending and the provost has not yet approved. |
| `arrived_recorded_by` | no | uuid or null | UUID of the staff member who recorded arrival. Empty until arrival is recorded. |
| `departed_recorded_by` | no | uuid or null | UUID of the staff member who recorded departure. Empty until departure is recorded. |
| `arrived_at` | no | date-time or null |  |
| `departed_at` | no | date-time or null |  |
| `payment_evidence_original_name` | no | string or null | Original client filename when optional payment evidence was uploaded. Empty when no evidence is stored. Never a filesystem path. |
| `payment_evidence_content_type` | no | string or null | Stored content type when evidence exists (`image/jpeg`, `image/png`, or `application/pdf`). Empty when no evidence is stored. |
| `payment_evidence_uploaded_at` | no | date-time or null | UTC instant when evidence was last uploaded. Empty when none. |
| `payment_evidence_uploaded_by` | no | uuid or null | UUID of the warden or provost who uploaded the evidence. Empty when no evidence is stored. |
| `created_at` | yes | date-time |  |
| `guest_identity_provided` | yes | boolean | True when the host has stored the guest's identity document. Lists read this flag from the stay row and do not join the blob. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

Not a resident, or not a current active roommate of the host.
Code `forbidden`.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

That guest stay was not found. Code `not_found`.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

Not pending. Code `not_pending`. The same roommate deciding again
while the stay is still pending returns code `already_decided`.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-me-guest-stays-guest_stay_id"></a>GET `/api/v1/me/guest-stays/{guest_stay_id}` — Own guest stay

`get_own_guest_stay`

**Who.** resident, and only for a stay they host. Bearer access token.

Caller: resident, and only for a stay they host. The body includes
each recorded decision and whether the stay is still waiting on a
roommate or the hall office.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `guest_stay_id` | path | yes | uuid |  |

**Responses**

#### 200

Guest stay.

Body: [GuestStay](#schema-gueststay).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `host_resident_id` | yes | uuid |  |
| `host_name` | yes | string |  |
| `host_room_label` | yes | string |  |
| `guest_name` | yes | string |  |
| `relation` | yes | string |  |
| `guest_start_date` | yes | date |  |
| `guest_end_date` | yes | date |  |
| `inclusive_days` | yes | integer |  |
| `reason` | yes | string |  |
| `status` | yes | `pending` or `approved` or `rejected` or `cancelled` or `departed` |  |
| `payment_status` | yes | `unpaid` or `paid` |  |
| `payment_note` | no | string or null | Off-system payment proof (transaction reference, who collected cash, screenshot mention, and similar). Set when payment is marked paid; null when unpaid. |
| `bucket` | yes | `pending` or `upcoming` or `expected` or `not_expected` or `in_hall` or `should_have_left` or `departed` or `rejected` or `cancelled` |  |
| `decision_note` | no | string or null |  |
| `decided_by` | no | uuid or null | UUID of the warden or the provost who decided. Empty while waiting, and empty if the resident cancels before a decision. Set once a warden or the provost approves or rejects. |
| `decisions` | yes | list of [GuestStayDecision](#schema-gueststaydecision) | Recorded yeses and nos for this stay, oldest first. Empty when nobody has decided yet. A roommate's no is here even though `decided_by` stays empty. |
| `roommate_approval_required` | yes | boolean | True when another active resident currently shares the host's room. |
| `waiting_on_roommate` | yes | boolean | True while the stay is pending and a current roommate has not yet approved. False when she has no roommate, after every current roommate has approved, or once the stay is no longer pending. |
| `waiting_on_provost` | yes | boolean | True while the stay is pending and the provost has not yet approved. |
| `arrived_recorded_by` | no | uuid or null | UUID of the staff member who recorded arrival. Empty until arrival is recorded. |
| `departed_recorded_by` | no | uuid or null | UUID of the staff member who recorded departure. Empty until departure is recorded. |
| `arrived_at` | no | date-time or null |  |
| `departed_at` | no | date-time or null |  |
| `payment_evidence_original_name` | no | string or null | Original client filename when optional payment evidence was uploaded. Empty when no evidence is stored. Never a filesystem path. |
| `payment_evidence_content_type` | no | string or null | Stored content type when evidence exists (`image/jpeg`, `image/png`, or `application/pdf`). Empty when no evidence is stored. |
| `payment_evidence_uploaded_at` | no | date-time or null | UTC instant when evidence was last uploaded. Empty when none. |
| `payment_evidence_uploaded_by` | no | uuid or null | UUID of the warden or provost who uploaded the evidence. Empty when no evidence is stored. |
| `created_at` | yes | date-time |  |
| `guest_identity_provided` | yes | boolean | True when the host has stored the guest's identity document. Lists read this flag from the stay row and do not join the blob. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="patch-api-v1-me-guest-stays-guest_stay_id"></a>PATCH `/api/v1/me/guest-stays/{guest_stay_id}` — Edit own guest stay

`edit_guest_stay`

**Who.** resident, and only for a stay they host. Bearer access token.

Caller: resident, and only for a stay they host.

Allowed only while the stay is `pending` and arrival has not been
recorded. Send all of `guest_name`, `relation`, `guest_start_date`,
`guest_end_date`, and `reason` (full replace of those fields). Status,
payment, arrival, and departure are not editable here.

An approved stay cannot be edited. A stay cannot be edited after
arrival, including when it is still `pending`. `departed`, `rejected`,
and `cancelled` cannot be edited. Each of those returns 409
`not_editable`.

A successful edit leaves the stay `pending` (it stays pending, and the
decision fields stay empty) and leaves `payment_status` unchanged.
Staff still have to approve it.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `guest_stay_id` | path | yes | uuid |  |

**Request.** Required.

Body: [GuestStayUpdate](#schema-gueststayupdate).

| Field | Required | Type | Notes |
|---|---|---|---|
| `guest_name` | no | string | 1–120 characters. |
| `relation` | no | string | 1–80 characters. |
| `guest_start_date` | no | date |  |
| `guest_end_date` | no | date |  |
| `reason` | no | string | 1–500 characters. |

**Example**

```json
{
  "guest_name": "Zara Ahmed",
  "relation": "Cousin",
  "guest_start_date": "2026-10-02",
  "guest_end_date": "2026-10-06",
  "reason": "Family wedding in Aligarh. Staying with Aisha, B-204."
}
```

**Responses**

#### 200

Guest stay updated and still pending. Decision fields stay empty;
payment_status is unchanged.

Body: [GuestStay](#schema-gueststay).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `host_resident_id` | yes | uuid |  |
| `host_name` | yes | string |  |
| `host_room_label` | yes | string |  |
| `guest_name` | yes | string |  |
| `relation` | yes | string |  |
| `guest_start_date` | yes | date |  |
| `guest_end_date` | yes | date |  |
| `inclusive_days` | yes | integer |  |
| `reason` | yes | string |  |
| `status` | yes | `pending` or `approved` or `rejected` or `cancelled` or `departed` |  |
| `payment_status` | yes | `unpaid` or `paid` |  |
| `payment_note` | no | string or null | Off-system payment proof (transaction reference, who collected cash, screenshot mention, and similar). Set when payment is marked paid; null when unpaid. |
| `bucket` | yes | `pending` or `upcoming` or `expected` or `not_expected` or `in_hall` or `should_have_left` or `departed` or `rejected` or `cancelled` |  |
| `decision_note` | no | string or null |  |
| `decided_by` | no | uuid or null | UUID of the warden or the provost who decided. Empty while waiting, and empty if the resident cancels before a decision. Set once a warden or the provost approves or rejects. |
| `decisions` | yes | list of [GuestStayDecision](#schema-gueststaydecision) | Recorded yeses and nos for this stay, oldest first. Empty when nobody has decided yet. A roommate's no is here even though `decided_by` stays empty. |
| `roommate_approval_required` | yes | boolean | True when another active resident currently shares the host's room. |
| `waiting_on_roommate` | yes | boolean | True while the stay is pending and a current roommate has not yet approved. False when she has no roommate, after every current roommate has approved, or once the stay is no longer pending. |
| `waiting_on_provost` | yes | boolean | True while the stay is pending and the provost has not yet approved. |
| `arrived_recorded_by` | no | uuid or null | UUID of the staff member who recorded arrival. Empty until arrival is recorded. |
| `departed_recorded_by` | no | uuid or null | UUID of the staff member who recorded departure. Empty until departure is recorded. |
| `arrived_at` | no | date-time or null |  |
| `departed_at` | no | date-time or null |  |
| `payment_evidence_original_name` | no | string or null | Original client filename when optional payment evidence was uploaded. Empty when no evidence is stored. Never a filesystem path. |
| `payment_evidence_content_type` | no | string or null | Stored content type when evidence exists (`image/jpeg`, `image/png`, or `application/pdf`). Empty when no evidence is stored. |
| `payment_evidence_uploaded_at` | no | date-time or null | UTC instant when evidence was last uploaded. Empty when none. |
| `payment_evidence_uploaded_by` | no | uuid or null | UUID of the warden or provost who uploaded the evidence. Empty when no evidence is stored. |
| `created_at` | yes | date-time |  |
| `guest_identity_provided` | yes | boolean | True when the host has stored the guest's identity document. Lists read this flag from the stay row and do not join the blob. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

The stay cannot be edited. Code `not_editable` when it is not
pending (approved, rejected, cancelled, or departed) or when the
guest has already arrived.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-me-guest-stays-guest_stay_id-cancel"></a>POST `/api/v1/me/guest-stays/{guest_stay_id}/cancel` — Cancel own guest application

`cancel_guest_stay`

**Who.** resident. Bearer access token.

Caller: resident. Allowed while `pending` or `approved`, and only before arrival is recorded.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `guest_stay_id` | path | yes | uuid |  |

**Responses**

#### 200

Guest stay cancelled.

Body: [GuestStay](#schema-gueststay).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `host_resident_id` | yes | uuid |  |
| `host_name` | yes | string |  |
| `host_room_label` | yes | string |  |
| `guest_name` | yes | string |  |
| `relation` | yes | string |  |
| `guest_start_date` | yes | date |  |
| `guest_end_date` | yes | date |  |
| `inclusive_days` | yes | integer |  |
| `reason` | yes | string |  |
| `status` | yes | `pending` or `approved` or `rejected` or `cancelled` or `departed` |  |
| `payment_status` | yes | `unpaid` or `paid` |  |
| `payment_note` | no | string or null | Off-system payment proof (transaction reference, who collected cash, screenshot mention, and similar). Set when payment is marked paid; null when unpaid. |
| `bucket` | yes | `pending` or `upcoming` or `expected` or `not_expected` or `in_hall` or `should_have_left` or `departed` or `rejected` or `cancelled` |  |
| `decision_note` | no | string or null |  |
| `decided_by` | no | uuid or null | UUID of the warden or the provost who decided. Empty while waiting, and empty if the resident cancels before a decision. Set once a warden or the provost approves or rejects. |
| `decisions` | yes | list of [GuestStayDecision](#schema-gueststaydecision) | Recorded yeses and nos for this stay, oldest first. Empty when nobody has decided yet. A roommate's no is here even though `decided_by` stays empty. |
| `roommate_approval_required` | yes | boolean | True when another active resident currently shares the host's room. |
| `waiting_on_roommate` | yes | boolean | True while the stay is pending and a current roommate has not yet approved. False when she has no roommate, after every current roommate has approved, or once the stay is no longer pending. |
| `waiting_on_provost` | yes | boolean | True while the stay is pending and the provost has not yet approved. |
| `arrived_recorded_by` | no | uuid or null | UUID of the staff member who recorded arrival. Empty until arrival is recorded. |
| `departed_recorded_by` | no | uuid or null | UUID of the staff member who recorded departure. Empty until departure is recorded. |
| `arrived_at` | no | date-time or null |  |
| `departed_at` | no | date-time or null |  |
| `payment_evidence_original_name` | no | string or null | Original client filename when optional payment evidence was uploaded. Empty when no evidence is stored. Never a filesystem path. |
| `payment_evidence_content_type` | no | string or null | Stored content type when evidence exists (`image/jpeg`, `image/png`, or `application/pdf`). Empty when no evidence is stored. |
| `payment_evidence_uploaded_at` | no | date-time or null | UTC instant when evidence was last uploaded. Empty when none. |
| `payment_evidence_uploaded_by` | no | uuid or null | UUID of the warden or provost who uploaded the evidence. Empty when no evidence is stored. |
| `created_at` | yes | date-time |  |
| `guest_identity_provided` | yes | boolean | True when the host has stored the guest's identity document. Lists read this flag from the stay row and do not join the blob. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

The guest has already arrived, or the stay is decided in a terminal way.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-me-guest-stays-guest_stay_id-identity-document"></a>POST `/api/v1/me/guest-stays/{guest_stay_id}/identity-document` — Upload a guest identity document

`upload_guest_identity_document`

**Who.** the host. Bearer access token.

Caller: the host. Multipart field `document`, form field `kind`
(`aadhaar`, `student_id`, or `passport`), and optional `note` of at most
200 characters. The hall reads the file header and ignores the client's
content type. JPEG, PNG, or PDF, at most 2 MiB. The first file returns
201 and, while the stay is still pending, tells roommates and staff.
A replacement returns 200 and does not tell them again. Allowed while
the stay is pending or approved and the guest has not arrived.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `guest_stay_id` | path | yes | uuid |  |

**Request.** Required.

Body: object.

| Field | Required | Type | Notes |
|---|---|---|---|
| `document` | yes | binary |  |
| `kind` | yes | `aadhaar` or `student_id` or `passport` |  |
| `note` | no | string | at most 200 characters. |

**Responses**

#### 201

The first guest identity document is stored. Metadata only.

Body: [IdentityDocument](#schema-identitydocument).

| Field | Required | Type | Notes |
|---|---|---|---|
| `kind` | yes | `aadhaar` or `student_id` or `passport` |  |
| `note` | yes | string or null | at most 200 characters. |
| `original_name` | yes | string | Display name. Path characters are removed. At most 255 characters. |
| `content_type` | yes | `image/jpeg` or `image/png` or `application/pdf` |  |
| `uploaded_at` | yes | string | UTC instant `YYYY-MM-DDTHH:MM:SSZ`. |
| `uploaded_by` | yes | string | User id of the resident or the staff member who stored the file. |

#### 200

A later upload replaced the stored document. Metadata only.

Body: [IdentityDocument](#schema-identitydocument).

| Field | Required | Type | Notes |
|---|---|---|---|
| `kind` | yes | `aadhaar` or `student_id` or `passport` |  |
| `note` | yes | string or null | at most 200 characters. |
| `original_name` | yes | string | Display name. Path characters are removed. At most 255 characters. |
| `content_type` | yes | `image/jpeg` or `image/png` or `application/pdf` |  |
| `uploaded_at` | yes | string | UTC instant `YYYY-MM-DDTHH:MM:SSZ`. |
| `uploaded_by` | yes | string | User id of the resident or the staff member who stored the file. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

The stay is not pending or approved, or the guest has arrived. Code `not_editable`.

Body: [ErrorResponse](#schema-errorresponse).

#### 413

The file is larger than 2 MiB. Code `payload_too_large`.

Body: [ErrorResponse](#schema-errorresponse).

#### 415

The file header is not JPEG, PNG, or PDF. Code `unsupported_media_type`.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The file, kind, or note is not acceptable. Code `validation_error`.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-me-guest-stays-guest_stay_id-identity-document"></a>GET `/api/v1/me/guest-stays/{guest_stay_id}/identity-document` — Own guest identity document

`read_guest_identity_document`

**Who.** the host. Bearer access token.

Caller: the host. Metadata only. A roommate receives 404 `not_found`.
No document returns 404 `not_found`.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `guest_stay_id` | path | yes | uuid |  |

**Responses**

#### 200

Stored metadata.

Body: [IdentityDocument](#schema-identitydocument).

| Field | Required | Type | Notes |
|---|---|---|---|
| `kind` | yes | `aadhaar` or `student_id` or `passport` |  |
| `note` | yes | string or null | at most 200 characters. |
| `original_name` | yes | string | Display name. Path characters are removed. At most 255 characters. |
| `content_type` | yes | `image/jpeg` or `image/png` or `application/pdf` |  |
| `uploaded_at` | yes | string | UTC instant `YYYY-MM-DDTHH:MM:SSZ`. |
| `uploaded_by` | yes | string | User id of the resident or the staff member who stored the file. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-me-guest-stays-guest_stay_id-identity-document-file"></a>GET `/api/v1/me/guest-stays/{guest_stay_id}/identity-document/file` — Download own guest identity document

`download_guest_identity_document`

**Who.** the host. Bearer access token.

Caller: the host. `Cache-Control: private, no-store`. The download name
is `guest-identity-<stay id>.<ext>`.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `guest_stay_id` | path | yes | uuid |  |

**Responses**

#### 200

The stored file.

Body: binary.

No fields.

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-guest-stays"></a>GET `/api/v1/guest-stays` — Guest stays

`list_guest_stays`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Filter by derived bucket. `in_hall` here is
the dining set and includes guests who should have left. Use
`should_have_left` for that subset. By default the list omits terminal
buckets `cancelled` and `rejected` so the warden queue stays clean.
Pass `include_terminal=true` to include those rows. An explicit
`bucket=cancelled` or `bucket=rejected` still returns that subset
without needing `include_terminal`. `q` matches the guest's name, the
host's name, or the host's room label. `block_id` is the block of the
host's current room. Each item is a GuestStaySummary card; open GET by
id for the full GuestStay. `bucket=pending` omits a stay until the
host has stored the guest's identity document.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `bucket` | query | no | `pending` or `upcoming` or `expected` or `not_expected` or `in_hall` or `should_have_left` or `departed` or `rejected` or `cancelled` |  |
| `include_terminal` | query | no | boolean | When false (default), omit buckets `cancelled` and `rejected` unless `bucket` is set to one of those values. When true, include terminal rows (still subject to `bucket` when set). default `False`. |
| `q` | query | no | string | Guest name, host name, or host room. at most 80 characters. |
| `block_id` | query | no | uuid | Limit to hosts whose current room is in this block. |
| `limit` | query | no | integer | 1–500. default `50`. |
| `offset` | query | no | integer | minimum 0. default `0`. |

**Responses**

#### 200

Guest stay page of GuestStaySummary cards.

Body: [GuestStayPage](#schema-gueststaypage).

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [GuestStaySummary](#schema-gueststaysummary) |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-guest-stays-guest_stay_id"></a>GET `/api/v1/guest-stays/{guest_stay_id}` — Guest stay for review

`get_guest_stay`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `guest_stay_id` | path | yes | uuid |  |

**Responses**

#### 200

Guest stay, including the host and the decision summary.

Body: [GuestStay](#schema-gueststay).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `host_resident_id` | yes | uuid |  |
| `host_name` | yes | string |  |
| `host_room_label` | yes | string |  |
| `guest_name` | yes | string |  |
| `relation` | yes | string |  |
| `guest_start_date` | yes | date |  |
| `guest_end_date` | yes | date |  |
| `inclusive_days` | yes | integer |  |
| `reason` | yes | string |  |
| `status` | yes | `pending` or `approved` or `rejected` or `cancelled` or `departed` |  |
| `payment_status` | yes | `unpaid` or `paid` |  |
| `payment_note` | no | string or null | Off-system payment proof (transaction reference, who collected cash, screenshot mention, and similar). Set when payment is marked paid; null when unpaid. |
| `bucket` | yes | `pending` or `upcoming` or `expected` or `not_expected` or `in_hall` or `should_have_left` or `departed` or `rejected` or `cancelled` |  |
| `decision_note` | no | string or null |  |
| `decided_by` | no | uuid or null | UUID of the warden or the provost who decided. Empty while waiting, and empty if the resident cancels before a decision. Set once a warden or the provost approves or rejects. |
| `decisions` | yes | list of [GuestStayDecision](#schema-gueststaydecision) | Recorded yeses and nos for this stay, oldest first. Empty when nobody has decided yet. A roommate's no is here even though `decided_by` stays empty. |
| `roommate_approval_required` | yes | boolean | True when another active resident currently shares the host's room. |
| `waiting_on_roommate` | yes | boolean | True while the stay is pending and a current roommate has not yet approved. False when she has no roommate, after every current roommate has approved, or once the stay is no longer pending. |
| `waiting_on_provost` | yes | boolean | True while the stay is pending and the provost has not yet approved. |
| `arrived_recorded_by` | no | uuid or null | UUID of the staff member who recorded arrival. Empty until arrival is recorded. |
| `departed_recorded_by` | no | uuid or null | UUID of the staff member who recorded departure. Empty until departure is recorded. |
| `arrived_at` | no | date-time or null |  |
| `departed_at` | no | date-time or null |  |
| `payment_evidence_original_name` | no | string or null | Original client filename when optional payment evidence was uploaded. Empty when no evidence is stored. Never a filesystem path. |
| `payment_evidence_content_type` | no | string or null | Stored content type when evidence exists (`image/jpeg`, `image/png`, or `application/pdf`). Empty when no evidence is stored. |
| `payment_evidence_uploaded_at` | no | date-time or null | UTC instant when evidence was last uploaded. Empty when none. |
| `payment_evidence_uploaded_by` | no | uuid or null | UUID of the warden or provost who uploaded the evidence. Empty when no evidence is stored. |
| `created_at` | yes | date-time |  |
| `guest_identity_provided` | yes | boolean | True when the host has stored the guest's identity document. Lists read this flag from the stay row and do not join the blob. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-guest-stays-guest_stay_id-identity-document"></a>GET `/api/v1/guest-stays/{guest_stay_id}/identity-document` — Guest identity document for review

`read_guest_stay_identity`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Metadata only. Gate staff receive 403
`forbidden`. No document returns 404 `not_found`.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `guest_stay_id` | path | yes | uuid |  |

**Responses**

#### 200

Stored metadata.

Body: [IdentityDocument](#schema-identitydocument).

| Field | Required | Type | Notes |
|---|---|---|---|
| `kind` | yes | `aadhaar` or `student_id` or `passport` |  |
| `note` | yes | string or null | at most 200 characters. |
| `original_name` | yes | string | Display name. Path characters are removed. At most 255 characters. |
| `content_type` | yes | `image/jpeg` or `image/png` or `application/pdf` |  |
| `uploaded_at` | yes | string | UTC instant `YYYY-MM-DDTHH:MM:SSZ`. |
| `uploaded_by` | yes | string | User id of the resident or the staff member who stored the file. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-guest-stays-guest_stay_id-identity-document-file"></a>GET `/api/v1/guest-stays/{guest_stay_id}/identity-document/file` — Download a guest identity document

`download_guest_stay_identity`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. `Cache-Control: private, no-store`. The
download name is `guest-identity-<stay id>.<ext>`. Gate staff receive
403 `forbidden`.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `guest_stay_id` | path | yes | uuid |  |

**Responses**

#### 200

The stored file.

Body: binary.

No fields.

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-guest-stays-guest_stay_id-decision"></a>POST `/api/v1/guest-stays/{guest_stay_id}/decision` — Approve or reject a guest stay

`decide_guest_stay`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Only while `pending`. Gate staff cannot
decide. A resident cannot edit an approved stay,
and cannot edit after arrival, so those stays are not sent back for
another decision. When the guest has already arrived, only `approved`
is allowed — reject is refused (the guest is in the hall).

The hall-office yes is stored as a decision row with `role` `provost`.
That role is the hall-office slot, not the account role. `actor_user_id`
is the warden or provost who decided. The stay becomes `approved`
only when every roommate required now has also approved. If the host
has no other active roommate, this yes approves the stay. If a
roommate is still required, the response is 200 and `status` stays
`pending`, and `decided_by` stays empty. The host is not notified that
the stay is approved until `status` is `approved`. A no sets
`rejected` at once. Approval does not mark payment and does not clear
or set arrival. The same person deciding again, while the stay is
still pending, returns 409 `already_decided`. A pending stay with no
guest identity document returns 409 `identity_document_required`.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `guest_stay_id` | path | yes | uuid |  |

**Request.** Required.

Body: [DecisionRequest](#schema-decisionrequest).

| Field | Required | Type | Notes |
|---|---|---|---|
| `decision` | yes | `approved` or `rejected` |  |
| `note` | no | string | at most 500 characters. |

**Responses**

#### 200

Decision stored.

Body: [GuestStay](#schema-gueststay).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `host_resident_id` | yes | uuid |  |
| `host_name` | yes | string |  |
| `host_room_label` | yes | string |  |
| `guest_name` | yes | string |  |
| `relation` | yes | string |  |
| `guest_start_date` | yes | date |  |
| `guest_end_date` | yes | date |  |
| `inclusive_days` | yes | integer |  |
| `reason` | yes | string |  |
| `status` | yes | `pending` or `approved` or `rejected` or `cancelled` or `departed` |  |
| `payment_status` | yes | `unpaid` or `paid` |  |
| `payment_note` | no | string or null | Off-system payment proof (transaction reference, who collected cash, screenshot mention, and similar). Set when payment is marked paid; null when unpaid. |
| `bucket` | yes | `pending` or `upcoming` or `expected` or `not_expected` or `in_hall` or `should_have_left` or `departed` or `rejected` or `cancelled` |  |
| `decision_note` | no | string or null |  |
| `decided_by` | no | uuid or null | UUID of the warden or the provost who decided. Empty while waiting, and empty if the resident cancels before a decision. Set once a warden or the provost approves or rejects. |
| `decisions` | yes | list of [GuestStayDecision](#schema-gueststaydecision) | Recorded yeses and nos for this stay, oldest first. Empty when nobody has decided yet. A roommate's no is here even though `decided_by` stays empty. |
| `roommate_approval_required` | yes | boolean | True when another active resident currently shares the host's room. |
| `waiting_on_roommate` | yes | boolean | True while the stay is pending and a current roommate has not yet approved. False when she has no roommate, after every current roommate has approved, or once the stay is no longer pending. |
| `waiting_on_provost` | yes | boolean | True while the stay is pending and the provost has not yet approved. |
| `arrived_recorded_by` | no | uuid or null | UUID of the staff member who recorded arrival. Empty until arrival is recorded. |
| `departed_recorded_by` | no | uuid or null | UUID of the staff member who recorded departure. Empty until departure is recorded. |
| `arrived_at` | no | date-time or null |  |
| `departed_at` | no | date-time or null |  |
| `payment_evidence_original_name` | no | string or null | Original client filename when optional payment evidence was uploaded. Empty when no evidence is stored. Never a filesystem path. |
| `payment_evidence_content_type` | no | string or null | Stored content type when evidence exists (`image/jpeg`, `image/png`, or `application/pdf`). Empty when no evidence is stored. |
| `payment_evidence_uploaded_at` | no | date-time or null | UTC instant when evidence was last uploaded. Empty when none. |
| `payment_evidence_uploaded_by` | no | uuid or null | UUID of the warden or provost who uploaded the evidence. Empty when no evidence is stored. |
| `created_at` | yes | date-time |  |
| `guest_identity_provided` | yes | boolean | True when the host has stored the guest's identity document. Lists read this flag from the stay row and do not join the blob. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

Not pending. Code `not_pending`. The same provost deciding again
while the stay is still pending returns code `already_decided`.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-guest-stays-guest_stay_id-payment"></a>POST `/api/v1/guest-stays/{guest_stay_id}/payment` — Mark guest payment

`mark_guest_payment`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Records that the hall office has or has not
taken payment outside the system. Allowed before arrival, whether the
stay is pending or approved. The app does not collect money. When
marking paid, `payment_note` is required (off-system proof such as a
transaction reference, who collected cash, or a screenshot mention).
When marking unpaid, `payment_note` is optional and any stored note is
cleared together with the payment staff member, the payment time, and
any optional payment evidence. A file is never required to mark paid.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `guest_stay_id` | path | yes | uuid |  |

**Request.** Required.

Body: [PaymentRequest](#schema-paymentrequest).

| Field | Required | Type | Notes |
|---|---|---|---|
| `payment_status` | yes | `paid` or `unpaid` |  |
| `payment_note` | no | string | Off-system payment proof for the hall office (transaction reference, who collected cash, screenshot mention, and similar). Required when marking paid. Optional when marking unpaid; cleared on unpaid. at most 500 characters. |

**Example**

```json
{
  "payment_status": "paid",
  "payment_note": "UPI ref TXN123456; collected at desk"
}
```

**Responses**

#### 200

Payment status stored.

Body: [GuestStay](#schema-gueststay).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `host_resident_id` | yes | uuid |  |
| `host_name` | yes | string |  |
| `host_room_label` | yes | string |  |
| `guest_name` | yes | string |  |
| `relation` | yes | string |  |
| `guest_start_date` | yes | date |  |
| `guest_end_date` | yes | date |  |
| `inclusive_days` | yes | integer |  |
| `reason` | yes | string |  |
| `status` | yes | `pending` or `approved` or `rejected` or `cancelled` or `departed` |  |
| `payment_status` | yes | `unpaid` or `paid` |  |
| `payment_note` | no | string or null | Off-system payment proof (transaction reference, who collected cash, screenshot mention, and similar). Set when payment is marked paid; null when unpaid. |
| `bucket` | yes | `pending` or `upcoming` or `expected` or `not_expected` or `in_hall` or `should_have_left` or `departed` or `rejected` or `cancelled` |  |
| `decision_note` | no | string or null |  |
| `decided_by` | no | uuid or null | UUID of the warden or the provost who decided. Empty while waiting, and empty if the resident cancels before a decision. Set once a warden or the provost approves or rejects. |
| `decisions` | yes | list of [GuestStayDecision](#schema-gueststaydecision) | Recorded yeses and nos for this stay, oldest first. Empty when nobody has decided yet. A roommate's no is here even though `decided_by` stays empty. |
| `roommate_approval_required` | yes | boolean | True when another active resident currently shares the host's room. |
| `waiting_on_roommate` | yes | boolean | True while the stay is pending and a current roommate has not yet approved. False when she has no roommate, after every current roommate has approved, or once the stay is no longer pending. |
| `waiting_on_provost` | yes | boolean | True while the stay is pending and the provost has not yet approved. |
| `arrived_recorded_by` | no | uuid or null | UUID of the staff member who recorded arrival. Empty until arrival is recorded. |
| `departed_recorded_by` | no | uuid or null | UUID of the staff member who recorded departure. Empty until departure is recorded. |
| `arrived_at` | no | date-time or null |  |
| `departed_at` | no | date-time or null |  |
| `payment_evidence_original_name` | no | string or null | Original client filename when optional payment evidence was uploaded. Empty when no evidence is stored. Never a filesystem path. |
| `payment_evidence_content_type` | no | string or null | Stored content type when evidence exists (`image/jpeg`, `image/png`, or `application/pdf`). Empty when no evidence is stored. |
| `payment_evidence_uploaded_at` | no | date-time or null | UTC instant when evidence was last uploaded. Empty when none. |
| `payment_evidence_uploaded_by` | no | uuid or null | UUID of the warden or provost who uploaded the evidence. Empty when no evidence is stored. |
| `created_at` | yes | date-time |  |
| `guest_identity_provided` | yes | boolean | True when the host has stored the guest's identity document. Lists read this flag from the stay row and do not join the blob. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

The guest has already arrived or the stay is closed. Code `payment_locked`.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-guest-stays-guest_stay_id-payment-evidence"></a>POST `/api/v1/guest-stays/{guest_stay_id}/payment/evidence` — Upload guest payment evidence

`upload_guest_payment_evidence`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Optional file proof that payment was taken
off-system (receipt photo or PDF). Uploading is never required to mark
a stay paid. Allowed while payment is still mutable (pending or approved,
before arrival), whether the stay is unpaid or already paid. Replaces any
previous evidence. Multipart field name is `evidence`. The hall reads the
file header and ignores the client's content type. JPEG starts `FF D8 FF`,
PNG starts `89 50 4E 47 0D 0A 1A 0A`, and PDF starts `%PDF-`. Anything
else is 415. Maximum size is 2 MiB; a larger file is 413. An empty or
truncated file is 422. The bytes are stored as given, in the hall
database. The download name is `payment-evidence-<stay id>.<ext>`.
The original filename is display only. Clients never receive a file path.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `guest_stay_id` | path | yes | uuid |  |

**Request.** Required.

Body: object.

| Field | Required | Type | Notes |
|---|---|---|---|
| `evidence` | yes | binary | Receipt image (JPEG/PNG) or PDF, at most 2 MiB. The type is taken from the file header. |

**Responses**

#### 200

Evidence stored. Full GuestStay with evidence metadata (no binary).

Body: [GuestStay](#schema-gueststay).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `host_resident_id` | yes | uuid |  |
| `host_name` | yes | string |  |
| `host_room_label` | yes | string |  |
| `guest_name` | yes | string |  |
| `relation` | yes | string |  |
| `guest_start_date` | yes | date |  |
| `guest_end_date` | yes | date |  |
| `inclusive_days` | yes | integer |  |
| `reason` | yes | string |  |
| `status` | yes | `pending` or `approved` or `rejected` or `cancelled` or `departed` |  |
| `payment_status` | yes | `unpaid` or `paid` |  |
| `payment_note` | no | string or null | Off-system payment proof (transaction reference, who collected cash, screenshot mention, and similar). Set when payment is marked paid; null when unpaid. |
| `bucket` | yes | `pending` or `upcoming` or `expected` or `not_expected` or `in_hall` or `should_have_left` or `departed` or `rejected` or `cancelled` |  |
| `decision_note` | no | string or null |  |
| `decided_by` | no | uuid or null | UUID of the warden or the provost who decided. Empty while waiting, and empty if the resident cancels before a decision. Set once a warden or the provost approves or rejects. |
| `decisions` | yes | list of [GuestStayDecision](#schema-gueststaydecision) | Recorded yeses and nos for this stay, oldest first. Empty when nobody has decided yet. A roommate's no is here even though `decided_by` stays empty. |
| `roommate_approval_required` | yes | boolean | True when another active resident currently shares the host's room. |
| `waiting_on_roommate` | yes | boolean | True while the stay is pending and a current roommate has not yet approved. False when she has no roommate, after every current roommate has approved, or once the stay is no longer pending. |
| `waiting_on_provost` | yes | boolean | True while the stay is pending and the provost has not yet approved. |
| `arrived_recorded_by` | no | uuid or null | UUID of the staff member who recorded arrival. Empty until arrival is recorded. |
| `departed_recorded_by` | no | uuid or null | UUID of the staff member who recorded departure. Empty until departure is recorded. |
| `arrived_at` | no | date-time or null |  |
| `departed_at` | no | date-time or null |  |
| `payment_evidence_original_name` | no | string or null | Original client filename when optional payment evidence was uploaded. Empty when no evidence is stored. Never a filesystem path. |
| `payment_evidence_content_type` | no | string or null | Stored content type when evidence exists (`image/jpeg`, `image/png`, or `application/pdf`). Empty when no evidence is stored. |
| `payment_evidence_uploaded_at` | no | date-time or null | UTC instant when evidence was last uploaded. Empty when none. |
| `payment_evidence_uploaded_by` | no | uuid or null | UUID of the warden or provost who uploaded the evidence. Empty when no evidence is stored. |
| `created_at` | yes | date-time |  |
| `guest_identity_provided` | yes | boolean | True when the host has stored the guest's identity document. Lists read this flag from the stay row and do not join the blob. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

The guest has already arrived or the stay is closed. Code `payment_locked`.

Body: [ErrorResponse](#schema-errorresponse).

#### 413

The file is larger than 2 MiB. Code `payload_too_large`.

Body: [ErrorResponse](#schema-errorresponse).

#### 415

The file header is not JPEG, PNG, or PDF. Code `unsupported_media_type`.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The file is empty or truncated. Code `validation_error`.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-guest-stays-guest_stay_id-payment-evidence"></a>GET `/api/v1/guest-stays/{guest_stay_id}/payment/evidence` — Download guest payment evidence

`download_guest_payment_evidence`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Returns the stored evidence bytes when a blob
row exists. The response type is the sniffed type. `Cache-Control` is
`private, no-store`. The download name is `payment-evidence-<stay id>.<ext>`.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `guest_stay_id` | path | yes | uuid |  |

**Responses**

#### 200

The evidence file bytes.

Body: binary.

No fields.

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

Stay not found, or no evidence on this stay. Code `not_found`.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="delete-api-v1-guest-stays-guest_stay_id-payment-evidence"></a>DELETE `/api/v1/guest-stays/{guest_stay_id}/payment/evidence` — Clear guest payment evidence

`clear_guest_payment_evidence`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Removes stored evidence without changing
payment_status. Allowed while payment is still mutable. Marking unpaid
also clears evidence.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `guest_stay_id` | path | yes | uuid |  |

**Responses**

#### 200

Evidence cleared. Full GuestStay.

Body: [GuestStay](#schema-gueststay).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `host_resident_id` | yes | uuid |  |
| `host_name` | yes | string |  |
| `host_room_label` | yes | string |  |
| `guest_name` | yes | string |  |
| `relation` | yes | string |  |
| `guest_start_date` | yes | date |  |
| `guest_end_date` | yes | date |  |
| `inclusive_days` | yes | integer |  |
| `reason` | yes | string |  |
| `status` | yes | `pending` or `approved` or `rejected` or `cancelled` or `departed` |  |
| `payment_status` | yes | `unpaid` or `paid` |  |
| `payment_note` | no | string or null | Off-system payment proof (transaction reference, who collected cash, screenshot mention, and similar). Set when payment is marked paid; null when unpaid. |
| `bucket` | yes | `pending` or `upcoming` or `expected` or `not_expected` or `in_hall` or `should_have_left` or `departed` or `rejected` or `cancelled` |  |
| `decision_note` | no | string or null |  |
| `decided_by` | no | uuid or null | UUID of the warden or the provost who decided. Empty while waiting, and empty if the resident cancels before a decision. Set once a warden or the provost approves or rejects. |
| `decisions` | yes | list of [GuestStayDecision](#schema-gueststaydecision) | Recorded yeses and nos for this stay, oldest first. Empty when nobody has decided yet. A roommate's no is here even though `decided_by` stays empty. |
| `roommate_approval_required` | yes | boolean | True when another active resident currently shares the host's room. |
| `waiting_on_roommate` | yes | boolean | True while the stay is pending and a current roommate has not yet approved. False when she has no roommate, after every current roommate has approved, or once the stay is no longer pending. |
| `waiting_on_provost` | yes | boolean | True while the stay is pending and the provost has not yet approved. |
| `arrived_recorded_by` | no | uuid or null | UUID of the staff member who recorded arrival. Empty until arrival is recorded. |
| `departed_recorded_by` | no | uuid or null | UUID of the staff member who recorded departure. Empty until departure is recorded. |
| `arrived_at` | no | date-time or null |  |
| `departed_at` | no | date-time or null |  |
| `payment_evidence_original_name` | no | string or null | Original client filename when optional payment evidence was uploaded. Empty when no evidence is stored. Never a filesystem path. |
| `payment_evidence_content_type` | no | string or null | Stored content type when evidence exists (`image/jpeg`, `image/png`, or `application/pdf`). Empty when no evidence is stored. |
| `payment_evidence_uploaded_at` | no | date-time or null | UTC instant when evidence was last uploaded. Empty when none. |
| `payment_evidence_uploaded_by` | no | uuid or null | UUID of the warden or provost who uploaded the evidence. Empty when no evidence is stored. |
| `created_at` | yes | date-time |  |
| `guest_identity_provided` | yes | boolean | True when the host has stored the guest's identity document. Lists read this flag from the stay row and do not join the blob. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

The guest has already arrived or the stay is closed. Code `payment_locked`.

Body: [ErrorResponse](#schema-errorresponse).


## <a id="tag-gate"></a>Gate

Scan the permanent hall pass, and record guest arrival and departure. Guests have no hall pass.

| Method | Path | Purpose | Who |
|---|---|---|---|
| POST | `/api/v1/gate/scans` | [Scan a hall pass](#post-api-v1-gate-scans) | gate, warden, or provost |
| GET | `/api/v1/gate/activity/export` | [Export gate activity](#get-api-v1-gate-activity-export) | gate, warden, or provost |
| GET | `/api/v1/gate/activity` | [Recent gate activity](#get-api-v1-gate-activity) | gate, warden, or provost |
| GET | `/api/v1/gate/occupancy` | [Guest dining occupancy at the gate](#get-api-v1-gate-occupancy) | gate, warden, or provost |
| GET | `/api/v1/gate/guests` | [Guests for the gate](#get-api-v1-gate-guests) | gate, warden, or provost |
| POST | `/api/v1/gate/guests/{guest_stay_id}/arrival` | [Record guest arrival](#post-api-v1-gate-guests-guest_stay_id-arrival) | gate, warden, or provost |
| POST | `/api/v1/gate/guests/{guest_stay_id}/departure` | [Record guest departure](#post-api-v1-gate-guests-guest_stay_id-departure) | gate, warden, or provost |

### <a id="post-api-v1-gate-scans"></a>POST `/api/v1/gate/scans` — Scan a hall pass

`scan_hall_pass`

**Who.** gate, warden, or provost. Bearer access token.

Caller: gate, warden, or provost.

Send the raw QR text. Both `bsj:v1:{token}` and the bare token are accepted.

While the resident is inside, a scan records an exit on the outing she
can use now: the same rule as `GET /api/v1/me/hall-pass`, for every
outing type. A planned ordinary outing is usable from 30 minutes before
its `starts_at` until its expected return, and only inside ordinary
hours. An approved late-night or home-going permission is usable from
`permission_lead_minutes` before its departure until its expected
return, and is opened as an outing and marked in use. If both are open,
the permission wins and the ordinary plan stays planned. If none is
open the scan is refused: `outing_not_yet_open` or
`permission_not_yet_valid` when one is coming, `no_outing_planned`
when none is. An ordinary exit needs a destination and an expected
return saved before the resident reaches the gate. A plan saved before
`starts_at` existed is usable for its hall day.

While the resident is outside, a scan records the return. Nothing else
is filled in. A suspended resident who is already outside may still be
scanned back in; suspension blocks a new exit only.

The 200 body is a discriminated union on `outcome`. Shared envelope
fields are only `outcome`, `full_name`, `room_label`, and `message`.
`recorded_at` is not on the envelope: it sits inside the nested variant.
On `exit_recorded` the nest is `outing` (outing movement fields, including
`lateness` `on_time` or `late`, plus `recorded_at`). Exit has no
`return_timeliness`. On `return_recorded` the nest is `return_record`
(`recorded_at`, `return_timeliness`, `returned_at`, `return_recorded_by_name`).
`return_timeliness` is `on_time` (at or before expected return),
`within_grace` (after expected return, at or before grace), or `late`
(after grace). No booleans on the scan response. Exit has no
`return_record`; return has no `outing`. The JSON key is
`return_record` (not `return`) so OpenAPI and Python clients avoid the
reserved word.

A second scan inside `scan_duplicate_window_seconds` of the previous
exit or return for that resident is refused, so one presentation at the
gate cannot undo itself. The refusal for a fresh exit uses the gate
copy: the resident is already outside and should present the same pass
on return.

**Request.** Required.

Body: [ScanRequest](#schema-scanrequest).

| Field | Required | Type | Notes |
|---|---|---|---|
| `qr_payload` | yes | string | Raw QR text, either `bsj:v1:{token}` or the token alone. 1–300 characters. |

**Example**

```json
{
  "qr_payload": "bsj:v1:example-token"
}
```

**Responses**

#### 200

Exit recorded, or return recorded.

One of: [ScanExitResult](#schema-scanexitresult), [ScanReturnResult](#schema-scanreturnresult).

**ScanExitResult**

| Field | Required | Type | Notes |
|---|---|---|---|
| `outcome` | yes | `exit_recorded` |  |
| `full_name` | yes | string |  |
| `room_label` | yes | string |  |
| `message` | yes | string |  |
| `outing` | yes | [ScanExitOuting](#schema-scanexitouting) |  |

**ScanReturnResult**

| Field | Required | Type | Notes |
|---|---|---|---|
| `outcome` | yes | `return_recorded` |  |
| `full_name` | yes | string |  |
| `room_label` | yes | string |  |
| `message` | yes | string |  |
| `return_record` | yes | [ScanReturnRecord](#schema-scanreturnrecord) | Nested return payload. Named `return_record` (not `return`) so OpenAPI and Python clients avoid the reserved word. |

**exit**

```json
{
  "outcome": "exit_recorded",
  "full_name": "Aisha Khan",
  "room_label": "B-204",
  "message": "The resident is now outside.",
  "outing": {
    "id": "e7700000-0000-4000-8000-000000000011",
    "permission_id": null,
    "outing_type": "ordinary",
    "status": "outside",
    "place": "Library",
    "expected_return_at": "2026-09-13T13:00:00Z",
    "grace_ends_at": "2026-09-13T13:15:00Z",
    "exited_at": "2026-09-13T12:42:00Z",
    "exit_recorded_by_name": "Fatima Khan",
    "returned_at": null,
    "return_recorded_by_name": null,
    "created_at": "2026-09-13T12:30:00Z",
    "recorded_at": "2026-09-13T12:42:00Z"
  }
}
```

**return**

```json
{
  "outcome": "return_recorded",
  "full_name": "Aisha Khan",
  "room_label": "B-204",
  "message": "On time. Status is now inside.",
  "return_record": {
    "recorded_at": "2026-09-13T13:24:00Z",
    "return_timeliness": "on_time",
    "returned_at": "2026-09-13T13:24:00Z",
    "return_recorded_by_name": "Fatima Khan",
    "outing_type": "ordinary",
    "place": "Maulana Azad Library",
    "expected_return_at": "2026-09-13T13:30:00Z",
    "minutes_late": 0
  }
}
```

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

Hall pass not recognised. Code `unknown_hall_pass`.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

`duplicate_scan`, `no_outing_planned`, `outside_ordinary_hours`,
`outing_not_yet_open` (an ordinary outing, before 30 minutes ahead of
its `starts_at`), `permission_not_yet_valid` (a permission, before
its use window), `open_outing_exists`,
`resident_suspended`, or `return_already_planned`. The body includes
the resident name and room when the pass is known, so the gate
screen can say what to do.

Body: [ErrorResponse](#schema-errorresponse).

**Example**

```json
{
  "error": {
    "code": "duplicate_scan",
    "message": "This resident is already recorded as outside (exit 8:14 PM). Ask the resident to present the same hall pass on return. The register already has an exit.",
    "details": {
      "full_name": "Aisha Khan",
      "room_label": "B-204",
      "presence": "outside"
    }
  }
}
```


### <a id="get-api-v1-gate-activity-export"></a>GET `/api/v1/gate/activity/export` — Export gate activity

`export_gate_activity`

**Who.** gate, warden, or provost. Bearer access token.

Caller: gate, warden, or provost. One CSV file. UTF-8, comma separated,
header row required. Same filters as the activity list (`q`, `event`,
hall-day `from` / `to`). Newest first. At most 10000 data rows. A data
cell whose text starts with `=`, `+`, `-`, `@`, a tab, or a carriage
return is prefixed with one single quote so a spreadsheet keeps the
text. The header row is not prefixed.

Header, in this order:

`occurred_at,event,resident_name,room_label,guest_name,host_name,host_room_label`

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `q` | query | no | string | at most 80 characters. |
| `event` | query | no | `exit` or `return` or `guest_arrival` or `guest_departure` |  |
| `from` | query | no | date |  |
| `to` | query | no | date |  |

**Responses**

#### 200

CSV file.

Body: string.

No fields.

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-gate-activity"></a>GET `/api/v1/gate/activity` — Recent gate activity

`gate_activity`

**Who.** gate, warden, or provost. Bearer access token.

Caller: gate, warden, or provost. Newest first. Lines are resident exits,
resident returns, guest arrivals, and guest departures. Optional `q` matches
resident, room, guest, host, or host room. Optional `event` limits the line
type. Optional `from` and `to` are hall calendar dates (Asia/Kolkata). The
phone Gate history screen opens on the newest page with no date filter; use
`GET /api/v1/gate/activity/export` for a spreadsheet of the filtered log.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `q` | query | no | string | at most 80 characters. |
| `event` | query | no | `exit` or `return` or `guest_arrival` or `guest_departure` |  |
| `from` | query | no | date |  |
| `to` | query | no | date |  |
| `limit` | query | no | integer | 1–500. default `50`. |
| `offset` | query | no | integer | minimum 0. default `0`. |

**Responses**

#### 200

Activity page.

Body: [GateActivityPage](#schema-gateactivitypage).

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [GateActivityItem](#schema-gateactivityitem) |  |

**Resident exit**

```json
{
  "total": 3,
  "limit": 50,
  "offset": 0,
  "items": [
    {
      "event": "exit",
      "occurred_at": "2026-09-13T14:39:00Z",
      "resident_name": "Zoya Siddiqui",
      "room_label": "A-118",
      "guest_name": null,
      "host_name": null,
      "host_room_label": null
    }
  ]
}
```

**Guest arrival**

```json
{
  "total": 3,
  "limit": 50,
  "offset": 0,
  "items": [
    {
      "event": "guest_arrival",
      "occurred_at": "2026-09-18T10:11:00Z",
      "resident_name": null,
      "room_label": null,
      "guest_name": "Fatima Begum",
      "host_name": "Aisha Khan",
      "host_room_label": "B-204"
    }
  ]
}
```

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-gate-occupancy"></a>GET `/api/v1/gate/occupancy` — Guest dining occupancy at the gate

`gate_occupancy`

**Who.** gate, warden, or provost. Bearer access token.

Caller: gate, warden, or provost. Hall-wide guest dining counts for the
gate home strip. `guests_in_hall_count` is every stay that has arrived
and has not departed (includes should-have-left).
`guests_should_have_left_count` is the subset whose hall date is after
`guest_end_date`. This is not the full register presence board; use
`GET /api/v1/register/summary` for resident inside/outside/late counts.

**Responses**

#### 200

Dining occupancy counts.

Body: [GateOccupancy](#schema-gateoccupancy).

| Field | Required | Type | Notes |
|---|---|---|---|
| `guests_in_hall_count` | yes | integer | Dining count: arrived_at IS NOT NULL AND departed_at IS NULL (includes should-have-left). minimum 0. |
| `guests_should_have_left_count` | yes | integer | Subset of dining where the hall date is after guest_end_date. minimum 0. |

**Example**

```json
{
  "guests_in_hall_count": 2,
  "guests_should_have_left_count": 1
}
```

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-gate-guests"></a>GET `/api/v1/gate/guests` — Guests for the gate

`gate_guests`

**Who.** gate, warden, or provost. Bearer access token.

Caller: gate, warden, or provost. Buckets are timing-based. `expected` is
approved, not yet arrived, and the hall date is inside the stay.
`in_hall` includes guests who should already have left, because departure
is still recorded here. Optional `payment_status` is a separate axis
(`paid` or `unpaid`); omit it to return every guest that matches the
bucket. `limit` and `offset` page that list. The default page is 50
guests. That number is a page size, not a cap on how many guests the
hall can have. `q` matches the guest name, the host name, or the room
label.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `bucket` | query | yes | `expected` or `in_hall` |  |
| `payment_status` | query | no | `paid` or `unpaid` | When set, keep only guests with that payment status. Omit to include both paid and unpaid for the chosen bucket. |
| `limit` | query | no | integer | 1–500. default `50`. |
| `offset` | query | no | integer | minimum 0. default `0`. |
| `q` | query | no | string | at most 80 characters. |

**Responses**

#### 200

Guest cards for the gate.

Body: [GateGuestList](#schema-gateguestlist).

| Field | Required | Type | Notes |
|---|---|---|---|
| `items` | yes | list of [GateGuestCard](#schema-gateguestcard) |  |
| `total` | yes | integer | Guests that match the bucket, payment filter, and search. Not the page length. minimum 0. |
| `limit` | yes | integer | 1–500. |
| `offset` | yes | integer | minimum 0. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-gate-guests-guest_stay_id-arrival"></a>POST `/api/v1/gate/guests/{guest_stay_id}/arrival` — Record guest arrival

`record_guest_arrival`

**Who.** gate, warden, or provost. Bearer access token.

Caller: gate, warden, or provost. The stay must be approved, paid, not
yet arrived, and today's hall date must fall within the stay. The guest
identity document must already be stored; otherwise the call returns
409 `identity_document_required`. Guests are
not scanned. Empty POST body; no client-supplied time.
`arrival_time` equals `recorded_at` (same server clock tick).

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `guest_stay_id` | path | yes | uuid |  |

**Responses**

#### 200

Arrival recorded.
`arrival_time` equals `recorded_at` (same server clock tick; no client-supplied time).

Body: [GuestArrivalResult](#schema-guestarrivalresult).

| Field | Required | Type | Notes |
|---|---|---|---|
| `guest_name` | yes | string |  |
| `host_name` | yes | string |  |
| `host_room_label` | yes | string |  |
| `recorded_at` | yes | date-time | When the API wrote the arrival record and audit entry. |
| `recorded_by` | yes | string | Full display name of the staff member who recorded the arrival. |
| `arrival_time` | yes | date-time | When the guest entered the hall (stored `arrived_at`). Must equal `recorded_at` (same clock tick; no independent second timestamp). |
| `message` | yes | string |  |

**Example**

```json
{
  "guest_name": "Zara Ahmed",
  "host_name": "Aisha Khan",
  "host_room_label": "B-204",
  "recorded_at": "2026-09-18T10:11:00Z",
  "recorded_by": "Fatima Khan",
  "arrival_time": "2026-09-18T10:11:00Z",
  "message": "The guest is now in the hall."
}
```

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

`guest_not_expected`, `payment_required`, or `identity_document_required`.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-gate-guests-guest_stay_id-departure"></a>POST `/api/v1/gate/guests/{guest_stay_id}/departure` — Record guest departure

`record_guest_departure`

**Who.** gate, warden, or provost. Bearer access token.

Caller: gate, warden, or provost. The guest must currently be in the hall
(arrived, not yet departed). The stay may be approved, or still waiting if
arrival was already recorded. Arrival itself stays approved-only. Closes the
stay. Departure is still recorded when the end date has already passed.
Empty POST body; no client-supplied time. `departure_time` equals
`recorded_at` (same server clock tick).

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `guest_stay_id` | path | yes | uuid |  |

**Responses**

#### 200

Departure recorded.
`departure_time` equals `recorded_at` (same server clock tick; no client-supplied time).

Body: [GuestDepartureResult](#schema-guestdepartureresult).

| Field | Required | Type | Notes |
|---|---|---|---|
| `guest_name` | yes | string |  |
| `host_name` | yes | string |  |
| `host_room_label` | yes | string |  |
| `recorded_at` | yes | date-time | When the API wrote the departure record and audit entry. |
| `recorded_by` | yes | string | Full display name of the staff member who recorded the departure. |
| `departure_time` | yes | date-time | When the guest left the hall (stored `departed_at`). Must equal `recorded_at` (same clock tick; no independent second timestamp). |
| `message` | yes | string |  |

**Example**

```json
{
  "guest_name": "Zara Ahmed",
  "host_name": "Aisha Khan",
  "host_room_label": "B-204",
  "recorded_at": "2026-09-18T10:11:00Z",
  "recorded_by": "Fatima Khan",
  "departure_time": "2026-09-18T10:11:00Z",
  "message": "The guest has left the hall."
}
```

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

The guest is not in the hall. Code `guest_not_in_hall`.

Body: [ErrorResponse](#schema-errorresponse).


## <a id="tag-register"></a>Register

Warden and provost presence board under /api/v1/register. Inside, outside, and late for the hall and each block.

| Method | Path | Purpose | Who |
|---|---|---|---|
| GET | `/api/v1/register/summary` | [Hall register counts](#get-api-v1-register-summary) | warden or provost |
| GET | `/api/v1/register/residents` | [Resident register](#get-api-v1-register-residents) | warden or provost |
| GET | `/api/v1/register/residents/{resident_id}` | [Resident record](#get-api-v1-register-residents-resident_id) | warden or provost |
| GET | `/api/v1/register/late` | [Late list](#get-api-v1-register-late) | warden or provost |
| GET | `/api/v1/register/late-returns` | [Late returns, current and past](#get-api-v1-register-late-returns) | warden or provost |
| GET | `/api/v1/register/notifications` | [Staff inbox, newest first, one page](#get-api-v1-register-notifications) | warden or provost |
| POST | `/api/v1/register/notifications/read` | [Mark the caller's inbox read, up to an instant](#post-api-v1-register-notifications-read) | warden or provost |
| POST | `/api/v1/register/notifications/{notification_id}/read` | [Mark one event read for the caller](#post-api-v1-register-notifications-notification_id-read) | warden or provost |

### <a id="get-api-v1-register-summary"></a>GET `/api/v1/register/summary` — Hall register counts

`register_summary`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Counts for the whole hall, and the same counts
for each block. A resident is counted in the block of her current room.
A guest is counted in the host's block. The hall totals are the sum of
the blocks. A suspended resident who is outside remains in the outside
or late counts; a suspended resident who is inside is left out.

**Responses**

#### 200

Counts.

Body: [RegisterSummary](#schema-registersummary).

| Field | Required | Type | Notes |
|---|---|---|---|
| `inside_count` | yes | integer |  |
| `outside_count` | yes | integer |  |
| `late_count` | yes | integer |  |
| `pending_permission_count` | yes | integer |  |
| `guests_in_hall_count` | yes | integer |  |
| `guests_should_have_left_count` | yes | integer |  |
| `pending_guest_stay_count` | yes | integer |  |
| `blocks` | yes | list of [BlockRegisterCounts](#schema-blockregistercounts) | The same counts for each block. Hall totals are the sum of these rows. |
| `notifications_unread` | yes | boolean | True when `notifications_unread_count` is above zero. |
| `notifications_unread_count` | yes | integer | Events unread by the caller, any age. Use it for the bell and the app badge. minimum 0. |

**Example**

```json
{
  "inside_count": 186,
  "outside_count": 22,
  "late_count": 3,
  "pending_permission_count": 4,
  "guests_in_hall_count": 6,
  "guests_should_have_left_count": 1,
  "pending_guest_stay_count": 2,
  "blocks": [
    {
      "block_id": "00000000-0000-4000-8000-0000000000b1",
      "code": "B",
      "name": "Block-B",
      "inside_count": 40,
      "outside_count": 6,
      "late_count": 1,
      "pending_permission_count": 1,
      "guests_in_hall_count": 2,
      "guests_should_have_left_count": 0,
      "pending_guest_stay_count": 1
    }
  ],
  "notifications_unread": true,
  "notifications_unread_count": 4
}
```

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-register-residents"></a>GET `/api/v1/register/residents` — Resident register

`list_register`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Search matches full name or room label.
`block_id` limits the list to one block. `state=late` is outside and
past grace; `state=out` is outside and late together. Results are
ordered by name, or with `order=back_by` by the open outing's expected
return, soonest first, residents inside last.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `q` | query | no | string | Name or room. at most 80 characters. |
| `state` | query | no | `inside` or `outside` or `late` or `out` |  |
| `order` | query | no | `name` or `back_by` | default `name`. |
| `block_id` | query | no | uuid | Limit the list to residents whose current room is in this block. |
| `limit` | query | no | integer | 1–500. default `50`. |
| `offset` | query | no | integer | minimum 0. default `0`. |

**Responses**

#### 200

Register page.

Body: [RegisterPage](#schema-registerpage).

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [RegisterRow](#schema-registerrow) |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-register-residents-resident_id"></a>GET `/api/v1/register/residents/{resident_id}` — Resident record

`register_resident`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. The open outside outing when she is outside
(status `outside`), or null when she is inside. Cancelled, returned, and
planned outings are not returned here. The outing may be ordinary or a
permission. Whether the guardian was told is included.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `resident_id` | path | yes | uuid |  |

**Responses**

#### 200

Resident record.

Body: [ResidentRecord](#schema-residentrecord).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `full_name` | yes | string |  |
| `enrolment_number` | yes | string |  |
| `course` | no | string or null |  |
| `room_label` | yes | string |  |
| `presence` | yes | `inside` or `outside` |  |
| `state` | yes | `inside` or `outside` or `late` |  |
| `outing` | no | [Outing](#schema-outing) or null | The open outing with status outside, or null when the resident is inside. Cancelled, returned, and planned outings are omitted. |
| `guardian_name` | yes | string | Parent or guardian the hall contacts. |
| `guardian_notice` | yes | `not_due` or `sent` or `failed` |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-register-late"></a>GET `/api/v1/register/late` — Late list

`late_list`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Residents still outside after grace.
Parent SMS has been sent where a number is on file.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `limit` | query | no | integer | 1–500. default `50`. |
| `offset` | query | no | integer | minimum 0. default `0`. |

**Responses**

#### 200

Late page.

Body: [RegisterPage](#schema-registerpage).

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [RegisterRow](#schema-registerrow) |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-register-late-returns"></a>GET `/api/v1/register/late-returns` — Late returns, current and past

`late_returns`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. One row per outing that went past grace:
still outside (`state=now`) or returned after grace (`state=past`).
Omit `state` for both. `source` limits to ordinary, late-night, or
home-going outings. `from` and `to` are inclusive hall dates
(Asia/Kolkata) of the due time. Ordered by due time, newest first.
Room and block are her current ones.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `source` | query | no | `ordinary` or `late_night` or `home_going` |  |
| `state` | query | no | `now` or `past` |  |
| `from` | query | no | date | First hall date, inclusive. |
| `to` | query | no | date | Last hall date, inclusive. Not before `from`. |
| `limit` | query | no | integer | 1–500. default `50`. |
| `offset` | query | no | integer | minimum 0. default `0`. |

**Responses**

#### 200

Late-returns page.

Body: [LateReturnPage](#schema-latereturnpage).

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [LateReturn](#schema-latereturn) |  |

**Example**

```json
{
  "total": 1,
  "limit": 50,
  "offset": 0,
  "items": [
    {
      "id": "00000000-0000-4000-8000-0000000000c1",
      "resident_id": "00000000-0000-4000-8000-0000000000a1",
      "resident_name": "Aisha Khan",
      "room_label": "B-204",
      "block_id": "00000000-0000-4000-8000-0000000000b1",
      "block_name": "Block-B",
      "source": "ordinary",
      "due_at": "2026-09-30T12:00:00Z",
      "returned_at": null,
      "minutes_late": 60
    }
  ]
}
```

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-register-notifications"></a>GET `/api/v1/register/notifications` — Staff inbox, newest first, one page

`list_staff_notifications`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Hall events from the last 90 days: a
permission requested, a guest stay requested, or an outing passing
grace while she was out. Events are read from those records, so a
decided request stays listed with its `outcome`, and a late entry
shows `returned` once the gate records her return. The records are
the permanent history; older ones are reached through the
permission and guest-stay queues, late returns, and the register
export. Ordered by (`occurred_at`, `id`) descending. Reading does
not mark anything read. Gate staff get 403: the inbox is for the
warden and the provost.

Unread for the caller means after her mark-all instant (which starts
at her account creation) and not marked one by one.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `cursor` | query | no | string | Opaque `next_cursor` from the previous page. Omit for the first page. A cursor that does not decode is 422 `validation_error`. at most 200 characters. |
| `limit` | query | no | integer | 1–500. default `50`. |
| `filter` | query | no | `all` or `unread` or `needs_action` | `all` (default), `unread`, or `needs_action`. `needs_action` keeps a request still pending or a resident still out late. default `all`. |
| `q` | query | no | string | Part of the resident's name or room label, any case. at most 80 characters. |
| `from` | query | no | date | First Asia/Kolkata date of `occurred_at`, inclusive. |
| `to` | query | no | date | Last Asia/Kolkata date of `occurred_at`, inclusive. |
| `block_id` | query | no | string | Block of the resident's current room. |

**Responses**

#### 200

One page of events.

Body: [StaffNotificationPage](#schema-staffnotificationpage).

| Field | Required | Type | Notes |
|---|---|---|---|
| `items` | yes | list of [StaffNotification](#schema-staffnotification) |  |
| `next_cursor` | yes | string or null | Pass as `cursor` for the next page. Null on the last page. |

**Example**

```json
{
  "items": [
    {
      "id": "resident_late:00000000-0000-4000-8000-0000000000c1",
      "kind": "resident_late",
      "record_id": "00000000-0000-4000-8000-0000000000c1",
      "resident_id": "b22de000-0000-4000-8000-000000000002",
      "resident_name": "Aisha Khan",
      "room_label": "B-204",
      "block_name": "Block-B",
      "occurred_at": "2026-09-30T12:15:00Z",
      "read_at": null,
      "unread": true,
      "needs_action": false,
      "outcome": "returned",
      "decided_at": "2026-09-30T12:40:00Z",
      "decided_by_name": "Fatima Khan"
    }
  ],
  "next_cursor": "MjAyNi0wOS0zMFQxMjoxNTowMFp8cmVzaWRlbnRfbGF0ZTowMDAw"
}
```

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-register-notifications-read"></a>POST `/api/v1/register/notifications/read` — Mark the caller's inbox read, up to an instant

`mark_staff_notifications_read`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Moves the caller's mark-all instant to
now, or to `up_to` (a UTC instant or a `next_cursor`) when given, so
events after the page she saw stay unread. The instant never moves
back. Counts every event, not only the last 90 days.

**Request.** Optional.

Body: [NotificationsReadRequest](#schema-notificationsreadrequest).

| Field | Required | Type | Notes |
|---|---|---|---|
| `up_to` | no | string or null | A UTC instant (`YYYY-MM-DDTHH:MM:SSZ`) or a `next_cursor`. Omit for now. at most 200 characters. |

**Example**

```json
{
  "up_to": "2026-09-30T13:00:00Z"
}
```

**Responses**

#### 200

How many events were unread up to that instant, and what is still unread.

Body: [NotificationsMarked](#schema-notificationsmarked).

| Field | Required | Type | Notes |
|---|---|---|---|
| `marked` | yes | integer | minimum 0. |
| `unread_count` | yes | integer | minimum 0. |

**Example**

```json
{
  "marked": 3,
  "unread_count": 0
}
```

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-register-notifications-notification_id-read"></a>POST `/api/v1/register/notifications/{notification_id}/read` — Mark one event read for the caller

`mark_staff_notification_read`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. `notification_id` is the item `id`
(`<kind>:<record_id>`). Idempotent. An id that names no event is 404.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `notification_id` | path | yes | string | at most 80 characters. |

**Responses**

#### 200

The caller's unread count after the change.

Body: [UnreadCount](#schema-unreadcount).

| Field | Required | Type | Notes |
|---|---|---|---|
| `unread_count` | yes | integer | minimum 0. |

**Example**

```json
{
  "unread_count": 4
}
```

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).


## <a id="tag-devices"></a>Devices

Expo push tokens under /api/v1/devices for any signed-in account. Push is best effort and never blocks the request that caused it.

| Method | Path | Purpose | Who |
|---|---|---|---|
| POST | `/api/v1/devices/push-token` | [Register this phone for push](#post-api-v1-devices-push-token) | Signed-in account |
| DELETE | `/api/v1/devices/push-token` | [Stop push to this phone](#delete-api-v1-devices-push-token) | Signed-in account |

### <a id="post-api-v1-devices-push-token"></a>POST `/api/v1/devices/push-token` — Register this phone for push

`register_push_token`

**Who.** Signed-in account. Bearer access token.

Any signed-in account (resident, gate, warden, provost). Stores the
Expo push token for the caller. Idempotent: the same token again is
204. A token held by another account moves to the caller, because
the phone changed hands. Push goes to residents (decisions on her
requests, and when she is late), to wardens (a new permission
request), and to wardens and the provost (a new guest-stay request,
and a resident becoming late). Gate accounts may register and receive
nothing today.

**Request.** Required.

Body: [PushTokenRegister](#schema-pushtokenregister).

| Field | Required | Type | Notes |
|---|---|---|---|
| `token` | yes | string | From expo-notifications getExpoPushTokenAsync({ projectId }). at most 200 characters. pattern `^Expo(nent)?PushToken\[[A-Za-z0-9_-]+\]$`. |
| `platform` | yes | `ios` or `android` |  |

**Example**

```json
{
  "token": "ExponentPushToken[xxxxxxxxxxxxxxxxxxxxxx]",
  "platform": "android"
}
```

**Responses**

#### 204

Stored for the caller.

No body.

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="delete-api-v1-devices-push-token"></a>DELETE `/api/v1/devices/push-token` — Stop push to this phone

`delete_push_token`

**Who.** Signed-in account. Bearer access token.

Any signed-in account. Call before sign-out. Deletes the token only
if the caller holds it. Idempotent: 204 either way.

**Request.** Required.

Body: [PushTokenDelete](#schema-pushtokendelete).

| Field | Required | Type | Notes |
|---|---|---|---|
| `token` | yes | string | How many events were unread for her before this call. at most 200 characters. |

**Example**

```json
{
  "token": "ExponentPushToken[xxxxxxxxxxxxxxxxxxxxxx]"
}
```

**Responses**

#### 204

The caller no longer holds that token.

No body.

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


## <a id="tag-hall-office"></a>Hall office

Warden or provost for residents, staff, rooms, destinations, export, SMS log, audit, and a resident's identity document. Hall settings and notification templates stay with the provost. Gate staff cannot read the identity document.

| Method | Path | Purpose | Who |
|---|---|---|---|
| GET | `/api/v1/admin/residents` | [List resident accounts](#get-api-v1-admin-residents) | warden or provost |
| POST | `/api/v1/admin/residents` | [Create a resident](#post-api-v1-admin-residents) | warden or provost |
| POST | `/api/v1/admin/residents/offboard` | [Offboard residents](#post-api-v1-admin-residents-offboard) | provost |
| GET | `/api/v1/admin/residents/{resident_id}` | [Resident account](#get-api-v1-admin-residents-resident_id) | warden or provost |
| PATCH | `/api/v1/admin/residents/{resident_id}` | [Update a resident](#patch-api-v1-admin-residents-resident_id) | warden or provost |
| POST | `/api/v1/admin/residents/{resident_id}/hall-pass/reissue` | [Reissue a hall pass](#post-api-v1-admin-residents-resident_id-hall-pass-reissue) | warden or provost |
| POST | `/api/v1/admin/residents/{resident_id}/offboard` | [Offboard a resident](#post-api-v1-admin-residents-resident_id-offboard) | provost |
| POST | `/api/v1/admin/residents/{resident_id}/identity-document` | [Upload a resident identity document](#post-api-v1-admin-residents-resident_id-identity-document) | warden or provost |
| GET | `/api/v1/admin/residents/{resident_id}/identity-document` | [Resident identity document metadata](#get-api-v1-admin-residents-resident_id-identity-document) | warden or provost |
| GET | `/api/v1/admin/residents/{resident_id}/identity-document/file` | [Download a resident identity document](#get-api-v1-admin-residents-resident_id-identity-document-file) | warden or provost |
| GET | `/api/v1/admin/staff` | [List staff accounts](#get-api-v1-admin-staff) | warden or provost |
| POST | `/api/v1/admin/staff` | [Create a staff account](#post-api-v1-admin-staff) | warden or provost |
| PATCH | `/api/v1/admin/staff/{user_id}` | [Update a staff account](#patch-api-v1-admin-staff-user_id) | warden or provost |
| POST | `/api/v1/admin/users/{user_id}/password` | [Reset a password](#post-api-v1-admin-users-user_id-password) | provost |
| GET | `/api/v1/admin/blocks` | [List blocks](#get-api-v1-admin-blocks) | warden or provost |
| POST | `/api/v1/admin/blocks` | [Create a block](#post-api-v1-admin-blocks) | warden or provost |
| PATCH | `/api/v1/admin/blocks/{block_id}` | [Update a block](#patch-api-v1-admin-blocks-block_id) | warden or provost |
| GET | `/api/v1/admin/rooms` | [List rooms](#get-api-v1-admin-rooms) | warden or provost |
| POST | `/api/v1/admin/rooms` | [Create a room](#post-api-v1-admin-rooms) | warden or provost |
| PATCH | `/api/v1/admin/rooms/{room_id}` | [Update a room](#patch-api-v1-admin-rooms-room_id) | warden or provost |
| GET | `/api/v1/admin/destinations` | [List destinations](#get-api-v1-admin-destinations) | warden or provost |
| POST | `/api/v1/admin/destinations` | [Create a destination](#post-api-v1-admin-destinations) | warden or provost |
| PATCH | `/api/v1/admin/destinations/{destination_id}` | [Update a destination](#patch-api-v1-admin-destinations-destination_id) | warden or provost |
| GET | `/api/v1/admin/settings` | [Hall settings](#get-api-v1-admin-settings) | provost |
| PATCH | `/api/v1/admin/settings` | [Update hall settings](#patch-api-v1-admin-settings) | provost |
| GET | `/api/v1/admin/notifications` | [Hall notification settings](#get-api-v1-admin-notifications) | provost only (same gate as hall settings) |
| PATCH | `/api/v1/admin/notifications` | [Update hall notification settings](#patch-api-v1-admin-notifications) | provost only (same gate as hall settings) |
| GET | `/api/v1/admin/register/export` | [Export the register](#get-api-v1-admin-register-export) | warden or provost |
| GET | `/api/v1/admin/sms` | [SMS log](#get-api-v1-admin-sms) | warden or provost |
| POST | `/api/v1/admin/sms/guest-digest` | [Send the guest-approval digest](#post-api-v1-admin-sms-guest-digest) | provost, or `Authorization: Bearer` set to `SMS_DIGEST_TOKEN` |
| GET | `/api/v1/admin/audit/export` | [Export the audit log](#get-api-v1-admin-audit-export) | warden or provost |
| GET | `/api/v1/admin/audit` | [Audit log](#get-api-v1-admin-audit) | warden or provost |

### <a id="get-api-v1-admin-residents"></a>GET `/api/v1/admin/residents` — List resident accounts

`admin_list_residents`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Includes active and suspended residents. Does not include hall-pass tokens.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `q` | query | no | string | at most 80 characters. |
| `limit` | query | no | integer | 1–500. default `50`. |
| `offset` | query | no | integer | minimum 0. default `0`. |

**Responses**

#### 200

Resident account page.

Body: [ResidentAccountPage](#schema-residentaccountpage).

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [ResidentAccount](#schema-residentaccount) |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-admin-residents"></a>POST `/api/v1/admin/residents` — Create a resident

`admin_create_resident`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Username is the enrolment number. Required fields include
the resident's own phone in E.164 form, as well as the room, guardian
details, and temporary password. The response includes the hall pass
payload once, so the office can place it on the resident's phone. Later
reads of the account do not return the token.

**Request.** Required.

Body: [ResidentCreate](#schema-residentcreate).

| Field | Required | Type | Notes |
|---|---|---|---|
| `full_name` | yes | string | 1–120 characters. |
| `enrolment_number` | yes | string | 1–40 characters. |
| `course` | no | string | at most 120 characters. |
| `room_id` | yes | uuid |  |
| `phone` | yes | string | The resident's own phone in E.164 with country code. Required on office create. Not the guardian phone. pattern `^\+[1-9][0-9]{7,14}$`. |
| `guardian_name` | yes | string | Parent or guardian. Required. 1–120 characters. |
| `guardian_phone` | yes | string | E.164 with country code, for example +919876543210. pattern `^\+[1-9][0-9]{7,14}$`. |
| `temporary_password` | yes | string | 10–200 characters. |

**Responses**

#### 201

Resident created.

Body: [ResidentCreated](#schema-residentcreated).

| Field | Required | Type | Notes |
|---|---|---|---|
| `account` | yes | [ResidentAccount](#schema-residentaccount) |  |
| `hall_pass` | yes | [HallPass](#schema-hallpass) |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

Enrolment number already in use. Code `duplicate_username`.
That room is not in use. Code `room_inactive`.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-admin-residents-offboard"></a>POST `/api/v1/admin/residents/offboard` — Offboard residents

`admin_offboard_residents`

**Who.** provost. Bearer access token.

Caller: provost. Ends residency for each id, in order, at most 100.
Each resident reaches the same end state as deleting her own account.
The room is freed, sessions end, and the enrolment can be used again.
Outings, permissions, guest stays, and guardian messages already kept stay.
A resident who is outside, or who still has a guest in the hall, is
refused, and the others still leave. An unknown id is refused. A
resident who has already left is ok again, and that does not write
another audit row. A warden receives 403.

**Request.** Required.

Body: [OffboardRequest](#schema-offboardrequest).

| Field | Required | Type | Notes |
|---|---|---|---|
| `resident_ids` | yes | list of string | Resident ids, at most 100, in the order to offboard. |

**Responses**

#### 200

One result per id, in the same order.

Body: [OffboardBatch](#schema-offboardbatch).

| Field | Required | Type | Notes |
|---|---|---|---|
| `results` | yes | list of [OffboardOk](#schema-offboardok) or [OffboardRefused](#schema-offboardrefused) |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-admin-residents-resident_id"></a>GET `/api/v1/admin/residents/{resident_id}` — Resident account

`admin_get_resident`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. No hall-pass token.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `resident_id` | path | yes | uuid |  |

**Responses**

#### 200

Resident account.

Body: [ResidentAccount](#schema-residentaccount).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `full_name` | yes | string |  |
| `enrolment_number` | yes | string |  |
| `course` | no | string or null |  |
| `room_id` | yes | uuid |  |
| `room_label` | yes | string |  |
| `phone` | no | string or null | The resident's own phone in E.164 with country code. Empty when the hall has not entered it. Optional; not the guardian phone. |
| `guardian_name` | yes | string |  |
| `guardian_phone` | yes | string | E.164, country code required. |
| `status` | yes | `active` or `suspended` |  |
| `presence` | yes | `inside` or `outside` | Inside or outside the hall. Changes when a gate scan records an exit or a return. This is not sign-in. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="patch-api-v1-admin-residents-resident_id"></a>PATCH `/api/v1/admin/residents/{resident_id}` — Update a resident

`admin_update_resident`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Send only the fields that change. Name, enrolment
number, and course are set at create or onboard and are not editable
here. `phone` may be set to null to clear it. `guardian_name` and
`guardian_phone` may be replaced and may not be cleared. A phone
includes the country code. Only the provost may set `status` to suspend
or reinstate. Suspension revokes refresh tokens. It does not close an
open outing or mark the resident inside. A suspended resident who is
outside stays on the register until a return scan; she cannot start a
new exit until reinstated.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `resident_id` | path | yes | uuid |  |

**Request.** Required.

Body: [ResidentUpdate](#schema-residentupdate).

| Field | Required | Type | Notes |
|---|---|---|---|
| `room_id` | no | uuid |  |
| `phone` | no | string or null | The resident's own phone. Set to null to clear. Same E.164 pattern as guardian_phone when present. |
| `guardian_name` | no | string | 1–120 characters. |
| `guardian_phone` | no | string | pattern `^\+[1-9][0-9]{7,14}$`. |
| `status` | no | `active` or `suspended` |  |

**Responses**

#### 200

Updated account.

Body: [ResidentAccount](#schema-residentaccount).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `full_name` | yes | string |  |
| `enrolment_number` | yes | string |  |
| `course` | no | string or null |  |
| `room_id` | yes | uuid |  |
| `room_label` | yes | string |  |
| `phone` | no | string or null | The resident's own phone in E.164 with country code. Empty when the hall has not entered it. Optional; not the guardian phone. |
| `guardian_name` | yes | string |  |
| `guardian_phone` | yes | string | E.164, country code required. |
| `status` | yes | `active` or `suspended` |  |
| `presence` | yes | `inside` or `outside` | Inside or outside the hall. Changes when a gate scan records an exit or a return. This is not sign-in. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

That room is not in use. Code `room_inactive`.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-admin-residents-resident_id-hall-pass-reissue"></a>POST `/api/v1/admin/residents/{resident_id}/hall-pass/reissue` — Reissue a hall pass

`reissue_hall_pass`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Replaces the token immediately. The previous QR stops
working. The new payload is returned once.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `resident_id` | path | yes | uuid |  |

**Responses**

#### 200

New hall pass.

Body: [HallPass](#schema-hallpass).

| Field | Required | Type | Notes |
|---|---|---|---|
| `qr_payload` | yes | string | Text encoded in the QR image. Prefix `bsj:v1:`. |
| `full_name` | yes | string |  |
| `room_label` | yes | string |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-admin-residents-resident_id-offboard"></a>POST `/api/v1/admin/residents/{resident_id}/offboard` — Offboard a resident

`admin_offboard_resident`

**Who.** provost. Bearer access token.

Caller: provost. Frees her room and revokes access, matching account
deletion. Refused while she is outside or a guest of hers is still
in the hall. History stays. Calling this again after she has left
returns ok and does not write another audit row.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `resident_id` | path | yes | uuid |  |

**Responses**

#### 200

She has left, or she had already left.

Body: [OffboardOk](#schema-offboardok).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | string |  |
| `outcome` | yes | `ok` |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

She is outside, or a guest of hers is still in the hall.
Code `account_in_use`.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-admin-residents-resident_id-identity-document"></a>POST `/api/v1/admin/residents/{resident_id}/identity-document` — Upload a resident identity document

`upload_resident_identity_document`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Same multipart as the resident upload
(`document`, `kind`, optional `note`). Used after office create, which
does not store a file. Upsert. 201 the first time, 200 when replacing.
Metadata only. Gate staff receive 403 `forbidden`.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `resident_id` | path | yes | uuid |  |

**Request.** Required.

Body: object.

| Field | Required | Type | Notes |
|---|---|---|---|
| `document` | yes | binary |  |
| `kind` | yes | `aadhaar` or `student_id` or `passport` |  |
| `note` | no | string | at most 200 characters. |

**Responses**

#### 201

The first identity document is stored. Metadata only.

Body: [IdentityDocument](#schema-identitydocument).

| Field | Required | Type | Notes |
|---|---|---|---|
| `kind` | yes | `aadhaar` or `student_id` or `passport` |  |
| `note` | yes | string or null | at most 200 characters. |
| `original_name` | yes | string | Display name. Path characters are removed. At most 255 characters. |
| `content_type` | yes | `image/jpeg` or `image/png` or `application/pdf` |  |
| `uploaded_at` | yes | string | UTC instant `YYYY-MM-DDTHH:MM:SSZ`. |
| `uploaded_by` | yes | string | User id of the resident or the staff member who stored the file. |

#### 200

A later upload replaced the stored document. Metadata only.

Body: [IdentityDocument](#schema-identitydocument).

| Field | Required | Type | Notes |
|---|---|---|---|
| `kind` | yes | `aadhaar` or `student_id` or `passport` |  |
| `note` | yes | string or null | at most 200 characters. |
| `original_name` | yes | string | Display name. Path characters are removed. At most 255 characters. |
| `content_type` | yes | `image/jpeg` or `image/png` or `application/pdf` |  |
| `uploaded_at` | yes | string | UTC instant `YYYY-MM-DDTHH:MM:SSZ`. |
| `uploaded_by` | yes | string | User id of the resident or the staff member who stored the file. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).

#### 413

The file is larger than 2 MiB. Code `payload_too_large`.

Body: [ErrorResponse](#schema-errorresponse).

#### 415

The file header is not JPEG, PNG, or PDF. Code `unsupported_media_type`.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-admin-residents-resident_id-identity-document"></a>GET `/api/v1/admin/residents/{resident_id}/identity-document` — Resident identity document metadata

`read_resident_identity_document`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Metadata only. 404 when no document is stored.
Gate staff receive 403 `forbidden`.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `resident_id` | path | yes | uuid |  |

**Responses**

#### 200

Stored metadata.

Body: [IdentityDocument](#schema-identitydocument).

| Field | Required | Type | Notes |
|---|---|---|---|
| `kind` | yes | `aadhaar` or `student_id` or `passport` |  |
| `note` | yes | string or null | at most 200 characters. |
| `original_name` | yes | string | Display name. Path characters are removed. At most 255 characters. |
| `content_type` | yes | `image/jpeg` or `image/png` or `application/pdf` |  |
| `uploaded_at` | yes | string | UTC instant `YYYY-MM-DDTHH:MM:SSZ`. |
| `uploaded_by` | yes | string | User id of the resident or the staff member who stored the file. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No resident, or no identity document. Code `not_found`.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-admin-residents-resident_id-identity-document-file"></a>GET `/api/v1/admin/residents/{resident_id}/identity-document/file` — Download a resident identity document

`download_resident_identity_document`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. The response type is the sniffed type.
`Cache-Control` is `private, no-store`. `X-Content-Type-Options` is
`nosniff`. The download name is `identity-document-<user id>.<ext>`.
Gate staff receive 403 `forbidden`.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `resident_id` | path | yes | uuid |  |

**Responses**

#### 200

The identity document bytes.

Body: binary.

No fields.

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No resident, or no identity document. Code `not_found`.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-admin-staff"></a>GET `/api/v1/admin/staff` — List staff accounts

`admin_list_staff`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Gate, warden, and provost accounts. Optional `q` matches
full name, username, or job title.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `q` | query | no | string | at most 80 characters. |
| `limit` | query | no | integer | 1–500. default `50`. |
| `offset` | query | no | integer | minimum 0. default `0`. |

**Responses**

#### 200

Staff page.

Body: [StaffPage](#schema-staffpage).

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [StaffAccount](#schema-staffaccount) |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-admin-staff"></a>POST `/api/v1/admin/staff` — Create a staff account

`admin_create_staff`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Role is gate, warden, or provost. A warden cannot
create a provost. Only the provost can suspend or reinstate accounts. The
sample body leaves the temporary password out of this repository. The field
is required.

**Request.** Required.

Body: [StaffCreate](#schema-staffcreate).

| Field | Required | Type | Notes |
|---|---|---|---|
| `full_name` | yes | string | 1–120 characters. |
| `username` | yes | string | 1–80 characters. |
| `role` | yes | `gate` or `warden` or `provost` |  |
| `job_title` | yes | string | Name of the post. Gate staff scan. The provost approves requests and keeps hall records. 1–80 characters. |
| `temporary_password` | yes | string | 10–200 characters. |

**Example**

```json
{
  "full_name": "Imran Qureshi",
  "username": "imran.qureshi",
  "role": "gate",
  "job_title": "Gatekeeper"
}
```

**Responses**

#### 201

Staff account created. The password is not returned.

Body: [StaffAccount](#schema-staffaccount).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `full_name` | yes | string |  |
| `username` | yes | string |  |
| `role` | yes | `gate` or `warden` or `provost` |  |
| `job_title` | yes | string |  |
| `status` | yes | `active` or `suspended` |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

Username already in use. Code `duplicate_username`.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="patch-api-v1-admin-staff-user_id"></a>PATCH `/api/v1/admin/staff/{user_id}` — Update a staff account

`admin_update_staff`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Role cannot be changed on this route, and a staff
account cannot become a resident. Only the provost can suspend or reinstate,
and a warden cannot edit a provost. Suspension revokes refresh tokens.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `user_id` | path | yes | uuid |  |

**Request.** Required.

Body: [StaffUpdate](#schema-staffupdate).

| Field | Required | Type | Notes |
|---|---|---|---|
| `full_name` | no | string | 1–120 characters. |
| `job_title` | no | string | 1–80 characters. |
| `status` | no | `active` or `suspended` |  |

**Responses**

#### 200

Updated staff account.

Body: [StaffAccount](#schema-staffaccount).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `full_name` | yes | string |  |
| `username` | yes | string |  |
| `role` | yes | `gate` or `warden` or `provost` |  |
| `job_title` | yes | string |  |
| `status` | yes | `active` or `suspended` |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-admin-users-user_id-password"></a>POST `/api/v1/admin/users/{user_id}/password` — Reset a password

`reset_password`

**Who.** provost. Bearer access token.

Caller: provost. Sets a temporary password, stamps `password_changed_at`,
raises `token_version`, and revokes that user's refresh tokens so old
access tokens stop working.
Resets a resident, gate, or warden account. A caller cannot reset her own
password on this route (use change-password). A warden cannot reset anyone
on this route; she changes only her own password via change-password. A
provost cannot reset another provost here. Every reset writes
`user.password_reset` with the actor and target, never the password. The
temporary password is at least 10 characters and includes an uppercase
letter, a lowercase letter, a number, and a symbol.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `user_id` | path | yes | uuid |  |

**Request.** Required.

Body: [PasswordResetRequest](#schema-passwordresetrequest).

| Field | Required | Type | Notes |
|---|---|---|---|
| `temporary_password` | yes | string | At least 10 characters, with one uppercase letter, one lowercase letter, one number, and one symbol (a character that is not a letter or number). Shorter than 10 says "Use at least 10 characters." Missing a class says "Include an uppercase letter, a lowercase letter, a number, and a symbol.". 10–200 characters. pattern `^(?=.*[A-Z])(?=.*[a-z])(?=.*[0-9])(?=.*[^A-Za-z0-9]).+$`. |

**Responses**

#### 204

Password reset.

No body.

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-admin-blocks"></a>GET `/api/v1/admin/blocks` — List blocks

`list_blocks`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Includes inactive blocks.

**Responses**

#### 200

Blocks.

Body: list of [Block](#schema-block).

No fields.

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-admin-blocks"></a>POST `/api/v1/admin/blocks` — Create a block

`create_block`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. `code` is the short label used in room names, such as B.

**Request.** Required.

Body: [BlockCreate](#schema-blockcreate).

| Field | Required | Type | Notes |
|---|---|---|---|
| `code` | yes | string | 1–16 characters. |
| `name` | yes | string | 1–80 characters. |
| `floors` | no | integer or null |  |
| `room_count` | yes | integer | 1–500. |
| `beds_per_room` | yes | integer | 1–6. |

**Responses**

#### 201

Block created.

Body: [Block](#schema-block).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `code` | yes | string | Short code used in room labels. Utility has no letter on the hall page, so its code is Utility. |
| `name` | yes | string |  |
| `floors` | yes | integer or null | A, B, C, and D have 4. The hall page does not state a floor count for Utility. |
| `room_count` | yes | integer | Published room count for this block. Block-A 50, Block-B 58, Block-C 42, Block-D 40, Utility 16. |
| `rooms_on_file` | yes | integer | How many room rows exist for this block. Utility starts at 0 until the provost adds doors. Resident blocks A–D are seeded to match room_count. minimum 0. |
| `beds_per_room` | yes | integer | The hall page states a room capacity of 2. |
| `status` | yes | `active` or `inactive` | `active` while the hall uses this block. `inactive` when retired. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

Code already in use. Code `duplicate_block`.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="patch-api-v1-admin-blocks-block_id"></a>PATCH `/api/v1/admin/blocks/{block_id}` — Update a block

`update_block`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Deactivate with `status` `inactive`. Rooms in the block remain.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `block_id` | path | yes | uuid |  |

**Request.** Required.

Body: [BlockUpdate](#schema-blockupdate).

| Field | Required | Type | Notes |
|---|---|---|---|
| `name` | no | string | 1–80 characters. |
| `floors` | no | integer or null |  |
| `room_count` | no | integer | 1–500. |
| `beds_per_room` | no | integer | 1–6. |
| `status` | no | `active` or `inactive` |  |

**Responses**

#### 200

Block updated.

Body: [Block](#schema-block).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `code` | yes | string | Short code used in room labels. Utility has no letter on the hall page, so its code is Utility. |
| `name` | yes | string |  |
| `floors` | yes | integer or null | A, B, C, and D have 4. The hall page does not state a floor count for Utility. |
| `room_count` | yes | integer | Published room count for this block. Block-A 50, Block-B 58, Block-C 42, Block-D 40, Utility 16. |
| `rooms_on_file` | yes | integer | How many room rows exist for this block. Utility starts at 0 until the provost adds doors. Resident blocks A–D are seeded to match room_count. minimum 0. |
| `beds_per_room` | yes | integer | The hall page states a room capacity of 2. |
| `status` | yes | `active` or `inactive` | `active` while the hall uses this block. `inactive` when retired. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-admin-rooms"></a>GET `/api/v1/admin/rooms` — List rooms

`list_rooms`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Newest not applicable; rooms are ordered by block code,
then door number as an integer (so A-2 before A-10), then the door text,
then id. Optional `block_id` limits to one block. Optional `q` matches
label or door number. Pages with `limit` and `offset`.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `block_id` | query | no | uuid |  |
| `q` | query | no | string |  |
| `limit` | query | no | integer | 1–500. default `50`. |
| `offset` | query | no | integer | minimum 0. default `0`. |

**Responses**

#### 200

Room page.

Body: [RoomPage](#schema-roompage).

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [Room](#schema-room) |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-admin-rooms"></a>POST `/api/v1/admin/rooms` — Create a room

`create_room`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. `label` is stored as `{block code}-{number}`. The number
is text, so `087` stays `087`.

**Request.** Required.

Body: [RoomCreate](#schema-roomcreate).

| Field | Required | Type | Notes |
|---|---|---|---|
| `block_id` | yes | uuid |  |
| `number` | yes | string | 1–12 characters. |

**Example**

```json
{
  "block_id": "00000000-0000-4000-8000-0000000000b1",
  "number": "204"
}
```

**Responses**

#### 201

Room created.

Body: [Room](#schema-room).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `block_id` | yes | uuid |  |
| `number` | yes | string | Door number, kept as written. The hall page does not publish door numbers. |
| `label` | yes | string |  |
| `bed_count` | yes | integer | Copied from the block when the room is created. Active residents assigned here, including a suspended resident who has not moved, cannot exceed this. |
| `status` | yes | `active` or `inactive` | `active` while the room can be assigned. `inactive` when retired. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

That number is already used in the block. Code `duplicate_room`.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="patch-api-v1-admin-rooms-room_id"></a>PATCH `/api/v1/admin/rooms/{room_id}` — Update a room

`update_room`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. A room with residents assigned to it can be deactivated only after they are moved.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `room_id` | path | yes | uuid |  |

**Request.** Required.

Body: [RoomUpdate](#schema-roomupdate).

| Field | Required | Type | Notes |
|---|---|---|---|
| `number` | no | string | 1–12 characters. |
| `bed_count` | no | integer | 1–6. |
| `status` | no | `active` or `inactive` |  |

**Responses**

#### 200

Room updated.

Body: [Room](#schema-room).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `block_id` | yes | uuid |  |
| `number` | yes | string | Door number, kept as written. The hall page does not publish door numbers. |
| `label` | yes | string |  |
| `bed_count` | yes | integer | Copied from the block when the room is created. Active residents assigned here, including a suspended resident who has not moved, cannot exceed this. |
| `status` | yes | `active` or `inactive` | `active` while the room can be assigned. `inactive` when retired. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

Residents are still assigned. Code `room_in_use`.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-admin-destinations"></a>GET `/api/v1/admin/destinations` — List destinations

`admin_list_destinations`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Includes inactive rows. Named places are alphabetical, ignoring capitals. The free-text choice is last. The resident catalog route returns active rows only.

**Responses**

#### 200

Destinations.

Body: [DestinationList](#schema-destinationlist).

| Field | Required | Type | Notes |
|---|---|---|---|
| `items` | yes | list of [Destination](#schema-destination) |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-admin-destinations"></a>POST `/api/v1/admin/destinations` — Create a destination

`create_destination`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Only one active destination may have `source` `custom`.

**Request.** Required.

Body: [DestinationCreate](#schema-destinationcreate).

| Field | Required | Type | Notes |
|---|---|---|---|
| `name` | yes | string | 1–80 characters. |
| `source` | no | `preset` or `custom` | `preset` for a fixed named place. `custom` for the free-text Other choice. default `preset`. |

**Responses**

#### 201

Destination created.

Body: [Destination](#schema-destination).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `name` | yes | string | Named places are shown alphabetical by this name, ignoring capitals. The free-text choice is last. |
| `source` | yes | `preset` or `custom` | Where the place comes from. `preset` is a fixed named place on the list. `custom` is the single free-text (Other) choice. |
| `status` | yes | `active` or `inactive` | `active` while it can be chosen. `inactive` when retired. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

`duplicate_destination` or `other_exists`.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="patch-api-v1-admin-destinations-destination_id"></a>PATCH `/api/v1/admin/destinations/{destination_id}` — Update a destination

`update_destination`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Deactivating a destination does not change the place already stored on an outing.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `destination_id` | path | yes | uuid |  |

**Request.** Required.

Body: [DestinationUpdate](#schema-destinationupdate).

| Field | Required | Type | Notes |
|---|---|---|---|
| `name` | no | string | 1–80 characters. |
| `source` | no | `preset` or `custom` | `preset` for a fixed named place. `custom` for the free-text Other choice. |
| `status` | no | `active` or `inactive` |  |

**Responses**

#### 200

Destination updated.

Body: [Destination](#schema-destination).

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `name` | yes | string | Named places are shown alphabetical by this name, ignoring capitals. The free-text choice is last. |
| `source` | yes | `preset` or `custom` | Where the place comes from. `preset` is a fixed named place on the list. `custom` is the single free-text (Other) choice. |
| `status` | yes | `active` or `inactive` | `active` while it can be chosen. `inactive` when retired. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 404

No record with that id is visible to the caller.

Body: [ErrorResponse](#schema-errorresponse).

#### 409

Another active Other row exists. Code `other_exists`.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-admin-settings"></a>GET `/api/v1/admin/settings` — Hall settings

`get_settings`

**Who.** provost. Bearer access token.

Caller: provost. Ordinary outing windows are hall-local HH:MM. Season starts are MM-DD. Clients show both on a 12-hour clock and as a day and month. SMS templates are under /api/v1/admin/notifications.

**Responses**

#### 200

Settings.

Body: [HallSettings](#schema-hallsettings).

| Field | Required | Type | Notes |
|---|---|---|---|
| `hall_name` | yes | string |  |
| `university_name` | yes | string |  |
| `timezone` | yes | string |  |
| `grace_minutes` | yes | integer |  |
| `summer_outing_start` | yes | string | Ordinary outing window start (summer). Kept as HH:MM. Shown as 6:00 AM. Starts as 06:00. pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `summer_outing_end` | yes | string | Ordinary outing window end (summer). Kept as HH:MM. Shown as 6:30 PM. Starts as 18:30. pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `winter_outing_start` | yes | string | Ordinary outing window start (winter). Same as summer for now. Starts as 06:00. pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `winter_outing_end` | yes | string | Ordinary outing window end (winter). Same as summer for now. Starts as 18:30. pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `summer_season_start` | yes | string | Month and day the summer ordinary outing window begins. Shown as 01 April. Starts as 04-01. pattern `^(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$`. |
| `winter_season_start` | yes | string | Month and day the winter ordinary outing window begins. Shown as 01 October. Starts as 10-01. pattern `^(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$`. |
| `permission_lead_minutes` | yes | integer | Minutes before a permission start when a resident may leave. Aligns with guest_min_lead_days naming. |
| `guest_max_inclusive_days` | yes | integer |  |
| `guest_min_lead_days` | yes | integer |  |
| `scan_duplicate_window_seconds` | yes | integer |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="patch-api-v1-admin-settings"></a>PATCH `/api/v1/admin/settings` — Update hall settings

`update_settings`

**Who.** provost. Bearer access token.

Caller: provost. Send only the fields that change. Summer and winter
ordinary outing windows, and the two season start dates, are always set.
Changing grace does not rewrite outings that already have a
`grace_ends_at`. SMS templates live under `/api/v1/admin/notifications`.
A time of day is sent as HH:MM. A season start is sent as MM-DD.

**Request.** Required.

Body: [HallSettingsUpdate](#schema-hallsettingsupdate).

| Field | Required | Type | Notes |
|---|---|---|---|
| `hall_name` | no | string | 1–160 characters. |
| `university_name` | no | string | 1–160 characters. |
| `grace_minutes` | no | integer | 0–180. |
| `summer_outing_start` | no | string | pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `summer_outing_end` | no | string | pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `winter_outing_start` | no | string | pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `winter_outing_end` | no | string | pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `summer_season_start` | no | string | pattern `^(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$`. |
| `winter_season_start` | no | string | pattern `^(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$`. |
| `permission_lead_minutes` | no | integer | 0–180. |
| `guest_max_inclusive_days` | no | integer | 1–30. |
| `guest_min_lead_days` | no | integer | 0–14. |
| `scan_duplicate_window_seconds` | no | integer | 0–600. |

**Responses**

#### 200

Settings saved.

Body: [HallSettings](#schema-hallsettings).

| Field | Required | Type | Notes |
|---|---|---|---|
| `hall_name` | yes | string |  |
| `university_name` | yes | string |  |
| `timezone` | yes | string |  |
| `grace_minutes` | yes | integer |  |
| `summer_outing_start` | yes | string | Ordinary outing window start (summer). Kept as HH:MM. Shown as 6:00 AM. Starts as 06:00. pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `summer_outing_end` | yes | string | Ordinary outing window end (summer). Kept as HH:MM. Shown as 6:30 PM. Starts as 18:30. pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `winter_outing_start` | yes | string | Ordinary outing window start (winter). Same as summer for now. Starts as 06:00. pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `winter_outing_end` | yes | string | Ordinary outing window end (winter). Same as summer for now. Starts as 18:30. pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `summer_season_start` | yes | string | Month and day the summer ordinary outing window begins. Shown as 01 April. Starts as 04-01. pattern `^(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$`. |
| `winter_season_start` | yes | string | Month and day the winter ordinary outing window begins. Shown as 01 October. Starts as 10-01. pattern `^(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$`. |
| `permission_lead_minutes` | yes | integer | Minutes before a permission start when a resident may leave. Aligns with guest_min_lead_days naming. |
| `guest_max_inclusive_days` | yes | integer |  |
| `guest_min_lead_days` | yes | integer |  |
| `scan_duplicate_window_seconds` | yes | integer |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-admin-notifications"></a>GET `/api/v1/admin/notifications` — Hall notification settings

`get_notifications`

**Who.** provost only (same gate as hall settings). Bearer access token.

Caller: provost only (same gate as hall settings). Returns guardian SMS
templates, the academic-year start, office digest phones, and the digest
hour. Placeholders are listed on `HallNotifications`. These fields are
not on hall settings.

**Responses**

#### 200

Notification settings.

Body: [HallNotifications](#schema-hallnotifications).

| Field | Required | Type | Notes |
|---|---|---|---|
| `late_sms_template` | yes | string | Placeholders: {resident_name}, {room}, {expected_return_local}, {hall_name}. |
| `return_sms_template` | yes | string | Placeholders: {resident_name}, {room}, {returned_at_local}, {hall_name}. |
| `third_late_sms_template` | yes | string | Placeholders: {resident_name}, {room}, {late_count}, {academic_year}, {hall_name}. |
| `permission_approved_sms_template` | yes | string | Placeholders: {resident_name}, {room}, {permission_type}, {leave_local}, {return_local}, {hall_name}. |
| `guest_digest_sms_template` | yes | string | Placeholders: {hall_name}, {hall_date}, {count}, {lines}. |
| `academic_year_start` | yes | string | Month and day the academic year opens, hall local. Default 1 July. pattern `^(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$`. |
| `office_sms_phones` | yes | list of string | E.164 numbers for the guest digest. Empty means the digest sends nothing. |
| `guest_digest_hour` | yes | integer | Hall-local hour a later job should call the digest. The route itself does not check it. Default 20. 0–23. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="patch-api-v1-admin-notifications"></a>PATCH `/api/v1/admin/notifications` — Update hall notification settings

`update_notifications`

**Who.** provost only (same gate as hall settings). Bearer access token.

Caller: provost only (same gate as hall settings). Send only the fields
that change. Each template must keep the placeholders listed on
`HallNotifications`.

**Request.** Required.

Body: [HallNotificationsUpdate](#schema-hallnotificationsupdate).

| Field | Required | Type | Notes |
|---|---|---|---|
| `late_sms_template` | no | string | at least 1 characters. |
| `return_sms_template` | no | string | at least 1 characters. |
| `third_late_sms_template` | no | string | at least 1 characters. |
| `permission_approved_sms_template` | no | string | at least 1 characters. |
| `guest_digest_sms_template` | no | string | at least 1 characters. |
| `academic_year_start` | no | string | pattern `^(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$`. |
| `office_sms_phones` | no | list of string |  |
| `guest_digest_hour` | no | integer | 0–23. |

**Responses**

#### 200

Notification settings saved.

Body: [HallNotifications](#schema-hallnotifications).

| Field | Required | Type | Notes |
|---|---|---|---|
| `late_sms_template` | yes | string | Placeholders: {resident_name}, {room}, {expected_return_local}, {hall_name}. |
| `return_sms_template` | yes | string | Placeholders: {resident_name}, {room}, {returned_at_local}, {hall_name}. |
| `third_late_sms_template` | yes | string | Placeholders: {resident_name}, {room}, {late_count}, {academic_year}, {hall_name}. |
| `permission_approved_sms_template` | yes | string | Placeholders: {resident_name}, {room}, {permission_type}, {leave_local}, {return_local}, {hall_name}. |
| `guest_digest_sms_template` | yes | string | Placeholders: {hall_name}, {hall_date}, {count}, {lines}. |
| `academic_year_start` | yes | string | Month and day the academic year opens, hall local. Default 1 July. pattern `^(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$`. |
| `office_sms_phones` | yes | list of string | E.164 numbers for the guest digest. Empty means the digest sends nothing. |
| `guest_digest_hour` | yes | integer | Hall-local hour a later job should call the digest. The route itself does not check it. Default 20. 0–23. |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).

#### 422

The JSON is the wrong shape, or a field fails a constraint that does not depend on existing rows.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-admin-register-export"></a>GET `/api/v1/admin/register/export` — Export the register

`export_register`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. One CSV file. UTF-8, comma separated, header row required.
Resident rows and guest rows share one header. Cells that do not apply
to the row are empty.

Header, in this order:

`record_type,full_name,enrolment_number,room_label,block_code,course,presence,state,place,exited_at,expected_return_at,grace_ends_at,returned_at,outing_type,guardian_name,guardian_phone,guest_name,relation,host_name,host_room_label,guest_start_date,guest_end_date,payment_status,guest_bucket,arrived_at,departed_at`

`record_type` is `resident` or `guest`. Instants are UTC. Dates are
YYYY-MM-DD. This export contains guardian phone numbers and is not a
warden route. `block_code` is the resident's block, or the host's block
on a guest row. A data cell whose text starts with `=`, `+`, `-`, `@`,
a tab, or a carriage return is prefixed with one single quote so a
spreadsheet keeps the text. The header row is not prefixed. Other text
is unchanged.

**Responses**

#### 200

CSV file.

Body: string.

No fields.

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-admin-sms"></a>GET `/api/v1/admin/sms` — SMS log

`list_sms`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Newest first. A row is a late notice, a return
notice, a third-late notice, a permission-approval notice, or a guest
digest. A digest row has no resident and no outing. Optional `q` matches
resident name, phone, or body. Optional `notice_type`, `status`, and
hall-day `from`/`to`.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `q` | query | no | string | at most 80 characters. |
| `notice_type` | query | no | `late_notice` or `return_notice` or `third_late` or `permission_approved` or `guest_digest` |  |
| `status` | query | no | `sent` or `failed` |  |
| `from` | query | no | date |  |
| `to` | query | no | date |  |
| `limit` | query | no | integer | 1–500. default `50`. |
| `offset` | query | no | integer | minimum 0. default `0`. |

**Responses**

#### 200

SMS page.

Body: [SmsPage](#schema-smspage).

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [SmsMessage](#schema-smsmessage) |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="post-api-v1-admin-sms-guest-digest"></a>POST `/api/v1/admin/sms/guest-digest` — Send the guest-approval digest

`post_guest_digest`

**Who.** provost, or `Authorization: Bearer` set to `SMS_DIGEST_TOKEN`. Bearer access token.

Caller: provost, or `Authorization: Bearer` set to `SMS_DIGEST_TOKEN`
when that secret is configured. Records one mock SMS to each office
phone for guest stays that became approved (or later departed) after
the last successful digest, or since the start of the earliest failed
digest's hall day when none has succeeded, or since the start of today
when there is no digest row. A second call on the same hall date after
a successful send does nothing. A failed digest for that day may be
tried again. No office phones, or no stays in that window, returns 204
and records nothing. The body is at most 480 characters. When the lines
do not fit it ends with `+N more in app`. `guest_digest_hour` is the
clock a later job should use. This route does not check the hour, and
Fly cron is not enabled.

**Responses**

#### 200

Digest recorded for this hall date.

Body: [GuestDigestResult](#schema-guestdigestresult).

| Field | Required | Type | Notes |
|---|---|---|---|
| `hall_date` | yes | date | Hall calendar date the digest covers. |
| `stay_count` | yes | integer | minimum 1. |
| `message_count` | yes | integer | One recorded SMS per office phone. minimum 1. |
| `truncated` | yes | boolean | True when the body dropped lines and ends with +N more in app. |

#### 204

Nothing new to send.

No body.

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-admin-audit-export"></a>GET `/api/v1/admin/audit/export` — Export the audit log

`export_audit`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. One CSV file. UTF-8, comma separated, header row required.
Same filters as the audit list (`q`, `entity_type`, `entity_id`, hall-day
`from` / `to`). Newest first. At most 10000 data rows. Detail is omitted.
A data cell whose text starts with `=`, `+`, `-`, `@`, a tab, or a
carriage return is prefixed with one single quote so a spreadsheet keeps
the text. The header row is not prefixed.

Header, in this order:

`occurred_at,actor_name,actor_user_id,action,entity_type,entity_id,summary`

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `q` | query | no | string | at most 80 characters. |
| `entity_type` | query | no | string |  |
| `entity_id` | query | no | string |  |
| `from` | query | no | date |  |
| `to` | query | no | date |  |

**Responses**

#### 200

CSV file.

Body: string.

No fields.

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


### <a id="get-api-v1-admin-audit"></a>GET `/api/v1/admin/audit` — Audit log

`list_audit`

**Who.** warden or provost. Bearer access token.

Caller: warden or provost. Newest first. Detail never contains a password, a refresh
token, or a hall-pass token. Optional `q` matches summary, action, or
actor name. Optional `entity_type` / `entity_id`. Optional hall-day
`from` / `to`. The phone office screen shows the first page only; use
`GET /api/v1/admin/audit/export` for the full filtered log.

**Parameters**

| Name | In | Required | Type | Notes |
|---|---|---|---|---|
| `q` | query | no | string | at most 80 characters. |
| `entity_type` | query | no | string |  |
| `entity_id` | query | no | string |  |
| `from` | query | no | date |  |
| `to` | query | no | date |  |
| `limit` | query | no | integer | 1–500. default `50`. |
| `offset` | query | no | integer | minimum 0. default `0`. |

**Responses**

#### 200

Audit page.

Body: [AuditPage](#schema-auditpage).

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [AuditEvent](#schema-auditevent) |  |

#### 401

The access token is missing or expired, or the username and password were refused.

Body: [ErrorResponse](#schema-errorresponse).

#### 403

The signed-in role cannot call this operation.

Body: [ErrorResponse](#schema-errorresponse).


## <a id="tag-payloads"></a>Payloads

Each JSON object used above. An operation section already shows the fields for its own request and success response.

### <a id="schema-health"></a>Health

| Field | Required | Type | Notes |
|---|---|---|---|
| `status` | yes | `ok` |  |
| `e2e_scratch` | no | `True` | Present only on the throwaway end-to-end server (`E2E_SCRATCH=1`). Production refuses to start with that variable set. |

### <a id="schema-ready"></a>Ready

| Field | Required | Type | Notes |
|---|---|---|---|
| `status` | yes | `ready` |  |
| `user_version` | yes | integer | Schema version after migrations. minimum 0. |

### <a id="schema-errorresponse"></a>ErrorResponse

| Field | Required | Type | Notes |
|---|---|---|---|
| `detail` | yes | string | The same sentence as `error.message`. Kept so a client that still reads `detail` does not break. |
| `error` | yes | [Error](#schema-error) |  |

### <a id="schema-error"></a>Error

| Field | Required | Type | Notes |
|---|---|---|---|
| `code` | yes | string | Stable machine code. Known codes: `unauthenticated`, `rate_limited`, `not_ready`, `forbidden`, `not_found`, `validation_error`, `duplicate_username`, `duplicate_block`, `duplicate_room`, `duplicate_destination`, `room_in_use`, `room_inactive`, `other_exists`, `already_outside`, `return_already_planned`, `open_outing_exists`, `outside_ordinary_hours`, `permission_required`, `no_outing_planned`, `permission_not_yet_valid`, `outing_not_yet_open`, `permission_overlap`, `duplicate_scan`, `resident_suspended`, `unknown_hall_pass`, `not_pending`, `already_decided`, `permission_in_use`, `not_cancellable`, `not_editable`, `guest_not_expected`, `guest_not_in_hall`, `payment_required`, `payment_locked`, `account_in_use`, `identity_document_required`. |
| `message` | yes | string | Sentence the phone can show. Not a stack trace. |
| `request_id` | no | string | The X-Request-ID echoed on this response. Always present. The same value is on the response header. |
| `details` | no | object |  |

### <a id="schema-listmeta"></a>ListMeta

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |

### <a id="schema-loginrequest"></a>LoginRequest

| Field | Required | Type | Notes |
|---|---|---|---|
| `username` | yes | string | 1–80 characters. |
| `password` | yes | string | 1–200 characters. |

### <a id="schema-refreshrequest"></a>RefreshRequest

| Field | Required | Type | Notes |
|---|---|---|---|
| `refresh_token` | yes | string |  |

### <a id="schema-identitydocument"></a>IdentityDocument

| Field | Required | Type | Notes |
|---|---|---|---|
| `kind` | yes | `aadhaar` or `student_id` or `passport` |  |
| `note` | yes | string or null | at most 200 characters. |
| `original_name` | yes | string | Display name. Path characters are removed. At most 255 characters. |
| `content_type` | yes | `image/jpeg` or `image/png` or `application/pdf` |  |
| `uploaded_at` | yes | string | UTC instant `YYYY-MM-DDTHH:MM:SSZ`. |
| `uploaded_by` | yes | string | User id of the resident or the staff member who stored the file. |

### <a id="schema-deleteaccountrequest"></a>DeleteAccountRequest

| Field | Required | Type | Notes |
|---|---|---|---|
| `password` | yes | string | Her current password, sent once to confirm the deletion. 1–200 characters. |

### <a id="schema-changepasswordrequest"></a>ChangePasswordRequest

| Field | Required | Type | Notes |
|---|---|---|---|
| `current_password` | yes | string | 1–200 characters. |
| `new_password` | yes | string | At least 10 characters, with one uppercase letter, one lowercase letter, one number, and one symbol (a character that is not a letter or number). Shorter than 10 says "Use at least 10 characters." Missing a class says "Include an uppercase letter, a lowercase letter, a number, and a symbol.". 10–200 characters. pattern `^(?=.*[A-Z])(?=.*[a-z])(?=.*[0-9])(?=.*[^A-Za-z0-9]).+$`. |

### <a id="schema-residentonboardrequest"></a>ResidentOnboardRequest

| Field | Required | Type | Notes |
|---|---|---|---|
| `full_name` | yes | string | 1–120 characters. |
| `enrolment_number` | yes | string | Roll / enrolment number. Becomes the username. Unique hall-wide, ignoring capitals. 1–40 characters. |
| `password` | yes | string | First password she chooses. Stored as Argon2id. Not returned. Sample bodies in this repository omit the value; the field is required. At least 10 characters, with one uppercase letter, one lowercase letter, one number, and one symbol (a character that is not a letter or number). Shorter than 10 says "Use at least 10 characters." Missing a class says "Include an uppercase letter, a lowercase letter, a number, and a symbol.". 10–200 characters. pattern `^(?=.*[A-Z])(?=.*[a-z])(?=.*[0-9])(?=.*[^A-Za-z0-9]).+$`. |
| `course` | no | string | Optional. For example B.A. LL.B. (Hons.). at most 120 characters. |
| `phone` | yes | string | The resident's own Indian mobile. +91 followed by exactly 10 digits. Required on self-onboard. Not the guardian phone. Another country or another length says "Use an Indian mobile: +91 and exactly 10 digits.". pattern `^\+91[0-9]{10}$`. |
| `block_id` | yes | uuid | The block selected for self-onboard. The room must belong to it. |
| `room_id` | yes | uuid | The active room selected for self-onboard. |
| `guardian_name` | yes | string | Parent or guardian the hall contacts. 1–120 characters. |
| `guardian_phone` | yes | string | Guardian Indian mobile. +91 followed by exactly 10 digits. Late and return SMS go here. Another country or another length says "Use an Indian mobile: +91 and exactly 10 digits.". pattern `^\+91[0-9]{10}$`. |

### <a id="schema-residentonboardresponse"></a>ResidentOnboardResponse

| Field | Required | Type | Notes |
|---|---|---|---|
| `enrolment_number` | yes | string | Stored spelling of the enrolment number. |
| `status` | yes | `active` |  |
| `message` | yes | string | Ready copy for the phone. Exact sentence for clients. |

### <a id="schema-onboardblockoption"></a>OnboardBlockOption

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `name` | yes | string |  |
| `rooms` | yes | list of [OnboardRoomOption](#schema-onboardroomoption) | Active rooms in this block that still have a free bed. May be empty when every room is full or inactive. |

### <a id="schema-onboardroomoption"></a>OnboardRoomOption

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `label` | yes | string |  |

### <a id="schema-passwordresetrequest"></a>PasswordResetRequest

| Field | Required | Type | Notes |
|---|---|---|---|
| `temporary_password` | yes | string | At least 10 characters, with one uppercase letter, one lowercase letter, one number, and one symbol (a character that is not a letter or number). Shorter than 10 says "Use at least 10 characters." Missing a class says "Include an uppercase letter, a lowercase letter, a number, and a symbol.". 10–200 characters. pattern `^(?=.*[A-Z])(?=.*[a-z])(?=.*[0-9])(?=.*[^A-Za-z0-9]).+$`. |

### <a id="schema-tokenresponse"></a>TokenResponse

| Field | Required | Type | Notes |
|---|---|---|---|
| `access_token` | yes | string |  |
| `token_type` | yes | `bearer` |  |
| `expires_in` | yes | integer | Access token lifetime in seconds. |
| `refresh_token` | yes | string |  |
| `user` | yes | [UserSummary](#schema-usersummary) |  |

### <a id="schema-usersummary"></a>UserSummary

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `role` | yes | `resident` or `gate` or `warden` or `provost` |  |
| `full_name` | yes | string |  |
| `username` | yes | string |  |
| `status` | yes | `active` or `suspended` |  |

### <a id="schema-role"></a>Role

One of: `resident`, `gate`, `warden`, `provost`.

### <a id="schema-staffrole"></a>StaffRole

One of: `gate`, `warden`, `provost`.

### <a id="schema-accountstatus"></a>AccountStatus

`active` may sign in. `suspended` may not. A suspended resident who is already outside may still be scanned back in; she cannot start a new exit.

One of: `active`, `suspended`.

### <a id="schema-currentuser"></a>CurrentUser

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `role` | yes | `resident` or `gate` or `warden` or `provost` |  |
| `full_name` | yes | string |  |
| `username` | yes | string |  |
| `status` | yes | `active` or `suspended` |  |
| `resident` | no | [ResidentSummary](#schema-residentsummary) or null |  |
| `staff` | no | [StaffSummary](#schema-staffsummary) or null |  |

### <a id="schema-residentsummary"></a>ResidentSummary

| Field | Required | Type | Notes |
|---|---|---|---|
| `enrolment_number` | yes | string |  |
| `course` | no | string or null |  |
| `room_label` | yes | string |  |
| `block_name` | no | string |  |
| `presence` | yes | `inside` or `outside` |  |

### <a id="schema-staffsummary"></a>StaffSummary

| Field | Required | Type | Notes |
|---|---|---|---|
| `job_title` | yes | string | Name of the post, such as Gatekeeper or Resident warden. The role decides what the account may do. |

### <a id="schema-presence"></a>Presence

One of: `inside`, `outside`.

### <a id="schema-registerstate"></a>RegisterState

One of: `inside`, `outside`, `late`.

### <a id="schema-outingsource"></a>OutingSource

An ordinary outing, or one made under a late-night or home-going permission.

One of: `ordinary`, `late_night`, `home_going`.

### <a id="schema-latereturn"></a>LateReturn

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid | The outing. |
| `resident_id` | yes | uuid |  |
| `resident_name` | yes | string |  |
| `room_label` | yes | string | Her current room. |
| `block_id` | yes | uuid |  |
| `block_name` | yes | string |  |
| `source` | yes | `ordinary` or `late_night` or `home_going` |  |
| `due_at` | yes | date-time | The outing's expected return. |
| `returned_at` | yes | date-time or null | Gate return. Null while she is still out. |
| `minutes_late` | yes | integer | Whole minutes from due_at to returned_at, or to now while she is still out. minimum 0. |

### <a id="schema-latereturnpage"></a>LateReturnPage

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [LateReturn](#schema-latereturn) |  |

### <a id="schema-staffnotification"></a>StaffNotification

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | string | Stable `<kind>:<record_id>`. Use it to mark one event read. |
| `kind` | yes | `permission_requested` or `guest_stay_requested` or `resident_late` |  |
| `record_id` | yes | uuid | The permission, the guest stay, or the outing. Open it with GET /api/v1/permissions/{id}, GET /api/v1/guest-stays/{id}, or GET /api/v1/register/residents/{resident_id}. |
| `resident_id` | yes | uuid |  |
| `resident_name` | yes | string | The resident who asked, hosts the guest, or is late. |
| `room_label` | yes | string |  |
| `block_name` | yes | string |  |
| `occurred_at` | yes | date-time | When the request was made, or when grace ended on the outing. |
| `read_at` | yes | string or null | When the caller read it, one by one or by mark-all. Null while unread. |
| `unread` | yes | boolean | Same as `read_at` being null. Kept for older clients. |
| `needs_action` | yes | boolean | A request still pending, or a resident still out late. |
| `outcome` | yes | `approved` or `declined` or `cancelled` or `returned` or `None` | Null while pending or while she is still out. `approved` covers a permission later used or expired and a guest stay that departed. `returned` is for `resident_late` once the gate recorded her return. |
| `decided_at` | yes | string or null | When it was approved, declined, or cancelled, or when she returned. |
| `decided_by_name` | yes | string or null | The provost who decided, the resident who cancelled, or the gate staff who recorded her return. |

### <a id="schema-staffnotificationpage"></a>StaffNotificationPage

| Field | Required | Type | Notes |
|---|---|---|---|
| `items` | yes | list of [StaffNotification](#schema-staffnotification) |  |
| `next_cursor` | yes | string or null | Pass as `cursor` for the next page. Null on the last page. |

### <a id="schema-notificationsreadrequest"></a>NotificationsReadRequest

| Field | Required | Type | Notes |
|---|---|---|---|
| `up_to` | no | string or null | A UTC instant (`YYYY-MM-DDTHH:MM:SSZ`) or a `next_cursor`. Omit for now. at most 200 characters. |

### <a id="schema-notificationsmarked"></a>NotificationsMarked

| Field | Required | Type | Notes |
|---|---|---|---|
| `marked` | yes | integer | minimum 0. |
| `unread_count` | yes | integer | minimum 0. |

### <a id="schema-unreadcount"></a>UnreadCount

| Field | Required | Type | Notes |
|---|---|---|---|
| `unread_count` | yes | integer | minimum 0. |

### <a id="schema-pushtokenregister"></a>PushTokenRegister

| Field | Required | Type | Notes |
|---|---|---|---|
| `token` | yes | string | From expo-notifications getExpoPushTokenAsync({ projectId }). at most 200 characters. pattern `^Expo(nent)?PushToken\[[A-Za-z0-9_-]+\]$`. |
| `platform` | yes | `ios` or `android` |  |

### <a id="schema-pushtokendelete"></a>PushTokenDelete

| Field | Required | Type | Notes |
|---|---|---|---|
| `token` | yes | string | How many events were unread for her before this call. at most 200 characters. |

### <a id="schema-homeresident"></a>HomeResident

| Field | Required | Type | Notes |
|---|---|---|---|
| `full_name` | yes | string |  |
| `enrolment_number` | yes | string |  |
| `course` | no | string or null |  |
| `room_label` | yes | string |  |
| `block_name` | yes | string |  |
| `presence` | yes | `inside` or `outside` |  |
| `hall_name` | yes | string | The hall's name, from hall settings. |
| `permissions_requested` | yes | integer | Late-night and home-going permissions she has sent. minimum 0. |
| `permissions_rejected` | yes | integer | Permissions a warden or the provost rejected. minimum 0. |
| `ordinary_returns` | yes | integer | Ordinary outings she has returned from. minimum 0. |
| `late_night_returns` | yes | integer | Late-night outings she has returned from. minimum 0. |
| `home_going_returns` | yes | integer | Home-going outings she has returned from. minimum 0. |
| `guest_stays` | yes | integer | Guest stays she has requested. minimum 0. |

### <a id="schema-ordinaryhours"></a>OrdinaryHours

Posted ordinary outing clocks from hall settings. Summer and winter
may differ later; for now both seasons use 6:00 AM to 6:30 PM. The
phone uses these for Leave/Return defaults and the pre-submit preview.

| Field | Required | Type | Notes |
|---|---|---|---|
| `summer_outing_start` | yes | string | pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `summer_outing_end` | yes | string | pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `winter_outing_start` | yes | string | pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `winter_outing_end` | yes | string | pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `summer_season_start` | yes | string | pattern `^(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$`. |
| `winter_season_start` | yes | string | pattern `^(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$`. |

### <a id="schema-residenthome"></a>ResidentHome

| Field | Required | Type | Notes |
|---|---|---|---|
| `resident` | yes | [HomeResident](#schema-homeresident) |  |
| `ordinary_outing_active` | yes | boolean | True when one of her ordinary outings is inside its show window now. That window opens 30 minutes before `starts_at` (a plan made inside that lead is open as soon as it exists) and lasts until the outing ends. Planning a second outing whose window would also be open now is refused while this is true. A later future plan is allowed. About ordinary outings only; `hall_pass_outing_type` covers all types. |
| `ordinary_hours` | yes | [OrdinaryHours](#schema-ordinaryhours) |  |
| `hall_pass_outing_type` | yes | `ordinary` or `late_night` or `home_going` or null | The type of outing whose hall-pass QR is showing now, by the same rule as `GET /api/v1/me/hall-pass`. Null when the QR is hidden. |
| `current_outing` | yes | [Outing](#schema-outing) or null |  |
| `upcoming_outings` | yes | list of [UpcomingOuting](#schema-upcomingouting) | Planned ordinary outings whose expected return is still in the future. Soonest start first. Not returned, cancelled, outside, or already past. |
| `active_permission` | yes | [Permission](#schema-permission) or null | The newest permission in `pending`, `approved`, or `in_use`, if any. |
| `recent_history` | yes | list of [HistoryEvent](#schema-historyevent) |  |
| `notifications_unread` | yes | boolean | True when `notifications_unread_count` is above zero. |
| `notifications_unread_count` | yes | integer | Unread rows in her inbox, any age. Use it for the bell and the app badge. minimum 0. |

### <a id="schema-residentnotification"></a>ResidentNotification

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `kind` | yes | `permission_decided` or `guest_stay_decided` or `resident_late` or `guest_stay_roommate_requested` or `guest_stay_roommate_decided` or `guest_stay_roommate_recorded` |  |
| `record_id` | yes | uuid | The permission, guest stay, or outing. |
| `occurred_at` | yes | string | When the row was written. |
| `read_at` | yes | string or null |  |
| `unread` | yes | boolean | Same as `read_at` being null. Kept for older clients. |
| `needs_action` | yes | boolean | True for `resident_late` while she is still out, and for `guest_stay_roommate_requested` while that stay is still pending and she has not decided. |
| `outcome` | yes | `approved` or `declined` or `returned` or `None` | The decision, or `returned` on a late row once she is back. Null while she is still out. |
| `decided_at` | yes | string or null |  |
| `decided_by_name` | yes | string or null | The provost who decided, or the gate staff who recorded her return. |
| `place` | yes | string or null | Permission short place or outing place. Null for a guest stay. |
| `guest_name` | yes | string or null | Set for a guest-stay notice. |
| `guest_start_date` | yes | string or null | Set for a guest-stay notice. The quieter line uses this with `guest_end_date`. |
| `guest_end_date` | yes | string or null | Set for a guest-stay notice. |
| `host_name` | yes | string or null | The host's display name on a guest-stay notice. |
| `actor_name` | yes | string or null | The roommate who decided, on `guest_stay_roommate_decided`. Null on every other kind. |
| `permission_id` | yes | string or null | Set only for `permission_decided`. Kept for older clients. |
| `permission_type` | yes | `late_night` or `home_going` or `None` |  |
| `decision` | yes | `approved` or `rejected` or `None` | Stored decision word. Kept for older clients; prefer `outcome`. |
| `departure_at` | yes | string or null |  |
| `expected_return_at` | yes | string or null | Permission or outing expected return. |
| `decided_by` | yes | string or null | Same as `decided_by_name`. Kept for older clients. |
| `created_at` | yes | string | Same as `occurred_at`. Kept for older clients. |

### <a id="schema-residentnotificationpage"></a>ResidentNotificationPage

| Field | Required | Type | Notes |
|---|---|---|---|
| `items` | yes | list of [ResidentNotification](#schema-residentnotification) |  |
| `next_cursor` | yes | string or null |  |

### <a id="schema-hallpass"></a>HallPass

| Field | Required | Type | Notes |
|---|---|---|---|
| `qr_payload` | yes | string | Text encoded in the QR image. Prefix `bsj:v1:`. |
| `full_name` | yes | string |  |
| `room_label` | yes | string |  |

### <a id="schema-residenthallpass"></a>ResidentHallPass

| Field | Required | Type | Notes |
|---|---|---|---|
| `qr_payload` | yes | string or null | Permanent hall-pass text (`bsj:v1:` plus the token) when `qr_visible` is true. Null when the phone must not show a QR yet. The gate still scans this same text. |
| `full_name` | yes | string |  |
| `room_label` | yes | string |  |
| `outing_id` | yes | uuid or null | The outing row this pass is for: a planned ordinary outing, or any outing she is outside on. Null for an approved permission she has not used yet, and when she has nothing coming. |
| `permission_id` | yes | uuid or null | The permission this pass is for. Null for an ordinary outing. |
| `outing_type` | yes | `ordinary` or `late_night` or `home_going` or null | Which kind of outing the pass is for. Null when she has nothing coming. |
| `place` | yes | string or null | Stored place on that outing: the list name, the words typed for Other, or the permission's short place. Same meaning as `place` on an outing. Null when `outing_id` is null. |
| `starts_at` | yes | date-time or null | When she leaves. Null when `outing_id` is null, on a permission outing, and on an ordinary plan saved before this field existed. |
| `expected_return_at` | yes | date-time or null | When she comes back. Null when `outing_id` is null. |
| `qr_visible` | yes | boolean |  |
| `qr_visible_from` | yes | date-time or null | When the QR may be shown. Null when she has nothing coming, and on a plan saved before `starts_at` existed. |
| `qr_visible_until` | yes | date-time or null | Planned outings and permissions close at `expected_return_at`. Null while she is outside, because the outing ends at the return scan. |

### <a id="schema-historyevent"></a>HistoryEvent

| Field | Required | Type | Notes |
|---|---|---|---|
| `event` | yes | `exited` or `returned` |  |
| `place` | yes | string | Place remembered on the outing. |
| `outing_id` | yes | uuid |  |
| `exited_at` | yes | date-time or null | Set when event is exited; null when event is returned. |
| `returned_at` | yes | date-time or null | Set when event is returned; null when event is exited. |
| `recorded_by` | yes | string | Display name of the staff member who recorded that exit or return (from outings.exit_recorded_by or outings.return_recorded_by). |

### <a id="schema-historyitem"></a>HistoryItem

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `kind` | yes | `late_night` or `home_going` or `guest_stay` or `outing` |  |
| `place` | yes | string or null | Null when the record has nowhere, such as a guest stay. |
| `who` | yes | string or null | Guest name for a guest stay. Null for every other kind. |
| `started_at` | yes | date-time | Outing: planned leave when unused, gate exit when finished. Permission: departure_at. Guest stay: start of guest_start_date in Asia/Kolkata. |
| `ended_at` | yes | date-time | Outing: planned return when unused, gate return when finished. Permission: expected_return_at. Guest stay: end of guest_end_date in Asia/Kolkata (23:59:59). |
| `exit_recorded_by` | yes | string or null | Display name of the staff member who recorded the gate exit. Null when there was no gate exit, including every unused row and every guest stay. |
| `return_recorded_by` | yes | string or null | Display name of the staff member who recorded the gate return. Null when there was no gate return, including every unused row and every guest stay. |
| `unused` | yes | boolean | True when an approved window or planned outing ended without use. False when the outing has both a gate exit and a gate return, the permission status is completed, or the guest stay status is departed. False on a decision line. |
| `notice_kind` | yes | `guest_stay_decided` or `guest_stay_roommate_decided` or `guest_stay_roommate_recorded` or `None` | Set on a guest-stay decision line. Null on an outing, a permission, and the guest stay's own finished or unused row. |
| `host_name` | yes | string or null | The host's display name on a decision line. Null otherwise. |
| `actor_name` | yes | string or null | The roommate on `guest_stay_roommate_decided`, or the warden or the provost who decided on `guest_stay_decided`. Null otherwise. |
| `decision` | yes | `approved` or `rejected` or `None` | The stored decision on a decision line. Null otherwise. |
| `guest_stay_id` | yes | string or null | The guest stay a decision line opens. Null on every other row, whose `id` is already that record. |

### <a id="schema-historylist"></a>HistoryList

| Field | Required | Type | Notes |
|---|---|---|---|
| `items` | yes | list of [HistoryItem](#schema-historyitem) |  |
| `next_cursor` | yes | string or null | Pass as `cursor` for the next page. Null on the last page. |

### <a id="schema-destination"></a>Destination

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `name` | yes | string | Named places are shown alphabetical by this name, ignoring capitals. The free-text choice is last. |
| `source` | yes | `preset` or `custom` | Where the place comes from. `preset` is a fixed named place on the list. `custom` is the single free-text (Other) choice. |
| `status` | yes | `active` or `inactive` | `active` while it can be chosen. `inactive` when retired. |

### <a id="schema-destinationlist"></a>DestinationList

| Field | Required | Type | Notes |
|---|---|---|---|
| `items` | yes | list of [Destination](#schema-destination) |  |

### <a id="schema-destinationcreate"></a>DestinationCreate

| Field | Required | Type | Notes |
|---|---|---|---|
| `name` | yes | string | 1–80 characters. |
| `source` | no | `preset` or `custom` | `preset` for a fixed named place. `custom` for the free-text Other choice. default `preset`. |

### <a id="schema-destinationupdate"></a>DestinationUpdate

| Field | Required | Type | Notes |
|---|---|---|---|
| `name` | no | string | 1–80 characters. |
| `source` | no | `preset` or `custom` | `preset` for a fixed named place. `custom` for the free-text Other choice. |
| `status` | no | `active` or `inactive` |  |

### <a id="schema-planoutingrequest"></a>PlanOutingRequest

| Field | Required | Type | Notes |
|---|---|---|---|
| `destination_id` | yes | uuid |  |
| `destination_text` | no | string | Required when the destination is the Other row. Ignored otherwise. 1–120 characters. |
| `starts_at` | yes | date-time | When she plans to leave. UTC instant. Same hall day as the expected return, inside ordinary hours. |
| `expected_return_at` | yes | date-time |  |

### <a id="schema-upcomingouting"></a>UpcomingOuting

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `place` | yes | string | List name, or the words typed for Other. |
| `starts_at` | yes | date-time or null | When she plans to leave. Empty only on an ordinary plan saved before this field existed. |
| `expected_return_at` | yes | date-time | When she plans to be back. |
| `can_modify` | yes | boolean | True only while she may still change or cancel this outing. False once its hall-pass window is open, and false while she is outside on it. The phone does not decide this from the clock. |

### <a id="schema-outingtype"></a>OutingType

Ordinary, late-night, and home going are one outing record. This says which.

One of: `ordinary`, `late_night`, `home_going`.

### <a id="schema-outingstatus"></a>OutingStatus

One of: `planned`, `outside`, `returned`, `cancelled`.

### <a id="schema-outing"></a>Outing

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `permission_id` | no | uuid or null | Empty for an ordinary outing. Set when the exit used a permission. |
| `outing_type` | yes | `ordinary` or `late_night` or `home_going` |  |
| `status` | yes | `planned` or `outside` or `returned` or `cancelled` |  |
| `place` | yes | string | List name, the words typed for Other, or the permission's short place. |
| `starts_at` | yes | date-time or null | When she planned to leave. Empty on a permission outing and on an ordinary outing saved before this field existed. |
| `qr_visible` | yes | boolean | True when the phone may show this outing's hall-pass QR now. A planned ordinary outing opens 30 minutes before `starts_at` (a plan made inside that lead is open as soon as it exists) and closes at `expected_return_at`. An outing she is outside on, of any type, stays true until the return scan. |
| `qr_visible_from` | yes | date-time or null |  |
| `qr_visible_until` | yes | date-time or null | `expected_return_at` while the ordinary outing is still planned. Null while she is outside, until the return scan. |
| `expected_return_at` | yes | date-time | UTC instant. Clients show India time on a 12-hour clock. |
| `grace_ends_at` | yes | date-time |  |
| `exited_at` | no | date-time or null | Empty only while an ordinary outing is still planned. Required once the resident has left. |
| `exit_recorded_by_name` | no | string or null | Staff member who scanned the exit. Empty only while exited_at is empty. |
| `returned_at` | no | date-time or null | Empty until the return scan. Required once the resident has returned. |
| `return_recorded_by_name` | no | string or null | Staff member who scanned the return. Empty only while returned_at is empty. |
| `lateness` | yes | `on_time` or `late` | For a planned or outside outing, `late` when now is after `grace_ends_at`; otherwise `on_time`. Returned and cancelled outings keep the value at read time. |
| `created_at` | yes | date-time |  |

### <a id="schema-outinglist"></a>OutingList

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [Outing](#schema-outing) |  |

### <a id="schema-currentouting"></a>CurrentOuting

| Field | Required | Type | Notes |
|---|---|---|---|
| `outing` | yes | [Outing](#schema-outing) or null |  |

### <a id="schema-expirepassedresult"></a>ExpirePassedResult

| Field | Required | Type | Notes |
|---|---|---|---|
| `plans_expired` | yes | integer | Planned ordinary outings cancelled because expected return passed. minimum 0. |
| `permissions_expired` | yes | integer | Unused approved permissions marked expired. minimum 0. |

### <a id="schema-expirepassedpermissionsresult"></a>ExpirePassedPermissionsResult

| Field | Required | Type | Notes |
|---|---|---|---|
| `permissions_expired` | yes | integer | Unused approved permissions marked expired. minimum 0. |

### <a id="schema-permissiontype"></a>PermissionType

One of: `late_night`, `home_going`.

### <a id="schema-permissionstatus"></a>PermissionStatus

One of: `pending`, `approved`, `rejected`, `cancelled`, `in_use`, `completed`, `expired`.

### <a id="schema-permissioncreate"></a>PermissionCreate

The `type` field selects the object:

- `late_night` → [LateNightCreate](#schema-latenightcreate)
- `home_going` → [HomeGoingCreate](#schema-homegoingcreate)

### <a id="schema-latenightcreate"></a>LateNightCreate

| Field | Required | Type | Notes |
|---|---|---|---|
| `permission_type` | yes | `late_night` |  |
| `short_place` | yes | string | Typed by the resident. Not chosen from the ordinary destination list. 1–120 characters. |
| `destination_detail` | no | string | 1–120 characters. |
| `reason` | yes | string | 1–500 characters. |
| `departure_at` | yes | date-time |  |
| `expected_return_at` | yes | date-time |  |

### <a id="schema-homegoingcreate"></a>HomeGoingCreate

| Field | Required | Type | Notes |
|---|---|---|---|
| `permission_type` | yes | `home_going` |  |
| `short_place` | yes | string | Short place on the warden card, such as Lucknow. 1–120 characters. |
| `address` | yes | string | 1–300 characters. |
| `reason` | yes | string | 1–500 characters. |
| `departure_at` | yes | date-time |  |
| `expected_return_at` | yes | date-time |  |

### <a id="schema-permission"></a>Permission

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `permission_type` | yes | `late_night` or `home_going` |  |
| `status` | yes | `pending` or `approved` or `rejected` or `cancelled` or `in_use` or `completed` or `expired` |  |
| `short_place` | yes | string |  |
| `destination_detail` | no | string or null |  |
| `address` | no | string or null |  |
| `reason` | yes | string |  |
| `departure_at` | yes | date-time |  |
| `expected_return_at` | yes | date-time |  |
| `decision_note` | no | string or null |  |
| `decided_at` | no | date-time or null |  |
| `decided_by` | no | string or null | Display name of the warden or the provost who decided. Not a user id. Empty while waiting. |
| `created_at` | yes | date-time |  |

### <a id="schema-permissionreview"></a>PermissionReview

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `permission_type` | yes | `late_night` or `home_going` |  |
| `status` | yes | `pending` or `approved` or `rejected` or `cancelled` or `in_use` or `completed` or `expired` |  |
| `short_place` | yes | string |  |
| `destination_detail` | no | string or null |  |
| `address` | no | string or null |  |
| `reason` | yes | string |  |
| `departure_at` | yes | date-time |  |
| `expected_return_at` | yes | date-time |  |
| `decision_note` | no | string or null |  |
| `decided_at` | no | date-time or null |  |
| `decided_by` | no | string or null | Display name of the warden or the provost who decided. Not a user id. Empty while waiting. |
| `created_at` | yes | date-time |  |
| `resident_id` | yes | uuid |  |
| `resident_name` | yes | string |  |
| `room_label` | yes | string |  |

### <a id="schema-permissionpage"></a>PermissionPage

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [Permission](#schema-permission) | Resident own-list cards. No resident_id/name/room on each row. |

### <a id="schema-permissionreviewpage"></a>PermissionReviewPage

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [PermissionReview](#schema-permissionreview) | Staff queue rows, including host resident identity. |

### <a id="schema-decisionrequest"></a>DecisionRequest

| Field | Required | Type | Notes |
|---|---|---|---|
| `decision` | yes | `approved` or `rejected` |  |
| `note` | no | string | at most 500 characters. |

### <a id="schema-guestbucket"></a>GuestBucket

One of: `pending`, `upcoming`, `expected`, `not_expected`, `in_hall`, `should_have_left`, `departed`, `rejected`, `cancelled`.

### <a id="schema-gueststaycreate"></a>GuestStayCreate

| Field | Required | Type | Notes |
|---|---|---|---|
| `guest_name` | yes | string | 1–120 characters. |
| `relation` | yes | string | 1–80 characters. |
| `guest_start_date` | yes | date |  |
| `guest_end_date` | yes | date |  |
| `reason` | yes | string | 1–500 characters. |

### <a id="schema-gueststayupdate"></a>GuestStayUpdate

Editable fields for PATCH own guest stay. Only while the stay is pending
and before arrival. Send all five fields (full replace of name, relation,
dates, and reason). The stay stays pending and the decision stays empty;
payment_status is left unchanged. An approved stay, and any stay after
arrival, is refused.

| Field | Required | Type | Notes |
|---|---|---|---|
| `guest_name` | no | string | 1–120 characters. |
| `relation` | no | string | 1–80 characters. |
| `guest_start_date` | no | date |  |
| `guest_end_date` | no | date |  |
| `reason` | no | string | 1–500 characters. |

### <a id="schema-gueststaydecision"></a>GuestStayDecision

One recorded yes or no on a guest stay. `actor_name` is the person's
name. `note` is empty when she left none.

| Field | Required | Type | Notes |
|---|---|---|---|
| `role` | yes | `roommate` or `provost` |  |
| `actor_user_id` | yes | uuid |  |
| `actor_name` | yes | string |  |
| `decision` | yes | `approved` or `rejected` |  |
| `decided_at` | yes | date-time |  |
| `note` | yes | string or null |  |

### <a id="schema-gueststay"></a>GuestStay

One guest stay. `decisions` lists each recorded yes or no, oldest
first. `roommate_approval_required` is true when another active
resident currently shares the host's room. `waiting_on_roommate` and
`waiting_on_provost` are true only while the stay is still pending
and that party has not yet approved.

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `host_resident_id` | yes | uuid |  |
| `host_name` | yes | string |  |
| `host_room_label` | yes | string |  |
| `guest_name` | yes | string |  |
| `relation` | yes | string |  |
| `guest_start_date` | yes | date |  |
| `guest_end_date` | yes | date |  |
| `inclusive_days` | yes | integer |  |
| `reason` | yes | string |  |
| `status` | yes | `pending` or `approved` or `rejected` or `cancelled` or `departed` |  |
| `payment_status` | yes | `unpaid` or `paid` |  |
| `payment_note` | no | string or null | Off-system payment proof (transaction reference, who collected cash, screenshot mention, and similar). Set when payment is marked paid; null when unpaid. |
| `bucket` | yes | `pending` or `upcoming` or `expected` or `not_expected` or `in_hall` or `should_have_left` or `departed` or `rejected` or `cancelled` |  |
| `decision_note` | no | string or null |  |
| `decided_by` | no | uuid or null | UUID of the warden or the provost who decided. Empty while waiting, and empty if the resident cancels before a decision. Set once a warden or the provost approves or rejects. |
| `decisions` | yes | list of [GuestStayDecision](#schema-gueststaydecision) | Recorded yeses and nos for this stay, oldest first. Empty when nobody has decided yet. A roommate's no is here even though `decided_by` stays empty. |
| `roommate_approval_required` | yes | boolean | True when another active resident currently shares the host's room. |
| `waiting_on_roommate` | yes | boolean | True while the stay is pending and a current roommate has not yet approved. False when she has no roommate, after every current roommate has approved, or once the stay is no longer pending. |
| `waiting_on_provost` | yes | boolean | True while the stay is pending and the provost has not yet approved. |
| `arrived_recorded_by` | no | uuid or null | UUID of the staff member who recorded arrival. Empty until arrival is recorded. |
| `departed_recorded_by` | no | uuid or null | UUID of the staff member who recorded departure. Empty until departure is recorded. |
| `arrived_at` | no | date-time or null |  |
| `departed_at` | no | date-time or null |  |
| `payment_evidence_original_name` | no | string or null | Original client filename when optional payment evidence was uploaded. Empty when no evidence is stored. Never a filesystem path. |
| `payment_evidence_content_type` | no | string or null | Stored content type when evidence exists (`image/jpeg`, `image/png`, or `application/pdf`). Empty when no evidence is stored. |
| `payment_evidence_uploaded_at` | no | date-time or null | UTC instant when evidence was last uploaded. Empty when none. |
| `payment_evidence_uploaded_by` | no | uuid or null | UUID of the warden or provost who uploaded the evidence. Empty when no evidence is stored. |
| `created_at` | yes | date-time |  |
| `guest_identity_provided` | yes | boolean | True when the host has stored the guest's identity document. Lists read this flag from the stay row and do not join the blob. |

### <a id="schema-gueststaysummary"></a>GuestStaySummary

Card fields for guest-stay list rows. Full stay detail (reason, decision
note, decided_by / recorder staff ids, the decision summary,
arrival/departure instants) is on GuestStay via GET by id.

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `guest_name` | yes | string |  |
| `host_name` | yes | string |  |
| `host_room_label` | yes | string |  |
| `guest_start_date` | yes | date |  |
| `guest_end_date` | yes | date |  |
| `status` | yes | `pending` or `approved` or `rejected` or `cancelled` or `departed` |  |
| `payment_status` | yes | `unpaid` or `paid` |  |
| `bucket` | yes | `pending` or `upcoming` or `expected` or `not_expected` or `in_hall` or `should_have_left` or `departed` or `rejected` or `cancelled` |  |
| `guest_identity_provided` | yes | boolean | True when the host has stored the guest's identity document. The card does not include the file, the note, or the label. |

### <a id="schema-gueststaypage"></a>GuestStayPage

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [GuestStaySummary](#schema-gueststaysummary) |  |

### <a id="schema-paymentrequest"></a>PaymentRequest

Marks guest-stay payment that happened outside the system. `payment_note`
is required when `payment_status` is `paid` (non-empty after trim; max
500). When `payment_status` is `unpaid`, `payment_note` may be omitted or
empty; any stored note is cleared with `payment_marked_by` and
`payment_marked_at`, and any optional payment evidence.

| Field | Required | Type | Notes |
|---|---|---|---|
| `payment_status` | yes | `paid` or `unpaid` |  |
| `payment_note` | no | string | Off-system payment proof for the hall office (transaction reference, who collected cash, screenshot mention, and similar). Required when marking paid. Optional when marking unpaid; cleared on unpaid. at most 500 characters. |

### <a id="schema-scanrequest"></a>ScanRequest

| Field | Required | Type | Notes |
|---|---|---|---|
| `qr_payload` | yes | string | Raw QR text, either `bsj:v1:{token}` or the token alone. 1–300 characters. |

### <a id="schema-scanreturntimeliness"></a>ScanReturnTimeliness

How the return sits against expected return and grace.
`on_time`: at or before `expected_return_at`.
`within_grace`: after expected return, at or before `grace_ends_at`.
`late`: after `grace_ends_at`.

One of: `on_time`, `within_grace`, `late`.

### <a id="schema-scanexitouting"></a>ScanExitOuting

Exit nest for the scan response. Explicit property list (not allOf
Outing). Includes outing `lateness` (`on_time` or `late`). Omits
`return_timeliness`, which is only on a return.

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `permission_id` | no | uuid or null |  |
| `outing_type` | yes | `ordinary` or `late_night` or `home_going` |  |
| `status` | yes | `planned` or `outside` or `returned` or `cancelled` | Outing lifecycle status (typically `outside` on exit). |
| `place` | yes | string |  |
| `expected_return_at` | yes | date-time |  |
| `grace_ends_at` | yes | date-time |  |
| `exited_at` | no | date-time or null |  |
| `exit_recorded_by_name` | no | string or null |  |
| `returned_at` | no | date-time or null |  |
| `return_recorded_by_name` | no | string or null |  |
| `lateness` | yes | `on_time` or `late` | For a planned or outside outing, `late` when now is after `grace_ends_at`; otherwise `on_time`. Returned and cancelled outings keep the value at read time. |
| `created_at` | yes | date-time |  |
| `recorded_at` | yes | date-time | When this exit was recorded at the gate (UTC). |

### <a id="schema-scanreturnrecord"></a>ScanReturnRecord

| Field | Required | Type | Notes |
|---|---|---|---|
| `recorded_at` | yes | date-time | When this return was recorded at the gate (UTC). |
| `return_timeliness` | yes | `on_time` or `within_grace` or `late` |  |
| `returned_at` | yes | date-time |  |
| `return_recorded_by_name` | yes | string | Staff member who scanned the return. |
| `outing_type` | yes | `ordinary` or `late_night` or `home_going` | Kind of the outing that just ended. Same values as the exit `outing.outing_type` and late-returns `source`. |
| `place` | yes | string | Where she went (the outing's `place`). |
| `expected_return_at` | yes | date-time | When she was due back (UTC). Same instant as late-returns `due_at`. |
| `minutes_late` | yes | integer | Never null. Same rule as late returns: 0 unless `return_timeliness` is `late` (returned after `grace_ends_at`). When late, whole minutes from `expected_return_at` to `returned_at`, rounded down. minimum 0. |

### <a id="schema-scanexitresult"></a>ScanExitResult

| Field | Required | Type | Notes |
|---|---|---|---|
| `outcome` | yes | `exit_recorded` |  |
| `full_name` | yes | string |  |
| `room_label` | yes | string |  |
| `message` | yes | string |  |
| `outing` | yes | [ScanExitOuting](#schema-scanexitouting) |  |

### <a id="schema-scanreturnresult"></a>ScanReturnResult

| Field | Required | Type | Notes |
|---|---|---|---|
| `outcome` | yes | `return_recorded` |  |
| `full_name` | yes | string |  |
| `room_label` | yes | string |  |
| `message` | yes | string |  |
| `return_record` | yes | [ScanReturnRecord](#schema-scanreturnrecord) | Nested return payload. Named `return_record` (not `return`) so OpenAPI and Python clients avoid the reserved word. |

### <a id="schema-scanresult"></a>ScanResult

Discriminated union on `outcome`. Shared envelope fields are only
`outcome`, `full_name`, `room_label`, and `message`. Variant nests are
mutually exclusive: `outing` on exit, `return_record` on return.
`recorded_at` lives inside each nest, not on the envelope. No boolean
timeliness fields: return uses `return_record.return_timeliness`
(`on_time` | `within_grace` | `late`). Exit outing includes `lateness`
and omits `return_timeliness`.

The `type` field selects the object:

- `exit_recorded` → [ScanExitResult](#schema-scanexitresult)
- `return_recorded` → [ScanReturnResult](#schema-scanreturnresult)

### <a id="schema-gateactivityitem"></a>GateActivityItem

One gate activity line. Always has `event` and `occurred_at`. The five
name/room fields are always present and nullable. Invariant: for
`exit` or `return`, `resident_name` and `room_label` are strings and
`guest_name`, `host_name`, and `host_room_label` are null. For
`guest_arrival` or `guest_departure`, `guest_name`, `host_name`, and
`host_room_label` are strings and `resident_name` and `room_label`
are null.

| Field | Required | Type | Notes |
|---|---|---|---|
| `event` | yes | `exit` or `return` or `guest_arrival` or `guest_departure` | What the gate recorded. |
| `occurred_at` | yes | date-time |  |
| `resident_name` | yes | string or null | Resident display name for exit/return. Null for guest lines. |
| `room_label` | yes | string or null | Resident room label for exit/return. Null for guest lines. |
| `guest_name` | yes | string or null | Guest display name for guest arrival/departure. Null for resident lines. |
| `host_name` | yes | string or null | Host resident display name for guest lines. Null for resident lines. |
| `host_room_label` | yes | string or null | Host room label for guest lines. Null for resident lines. |

### <a id="schema-gateactivitypage"></a>GateActivityPage

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [GateActivityItem](#schema-gateactivityitem) |  |

### <a id="schema-gateoccupancy"></a>GateOccupancy

| Field | Required | Type | Notes |
|---|---|---|---|
| `guests_in_hall_count` | yes | integer | Dining count: arrived_at IS NOT NULL AND departed_at IS NULL (includes should-have-left). minimum 0. |
| `guests_should_have_left_count` | yes | integer | Subset of dining where the hall date is after guest_end_date. minimum 0. |

### <a id="schema-gateguestcard"></a>GateGuestCard

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `guest_name` | yes | string |  |
| `host_name` | yes | string |  |
| `host_room_label` | yes | string |  |
| `guest_start_date` | yes | date |  |
| `guest_end_date` | yes | date |  |
| `payment_status` | yes | `paid` or `unpaid` |  |
| `bucket` | yes | `pending` or `upcoming` or `expected` or `not_expected` or `in_hall` or `should_have_left` or `departed` or `rejected` or `cancelled` |  |

### <a id="schema-gateguestlist"></a>GateGuestList

| Field | Required | Type | Notes |
|---|---|---|---|
| `items` | yes | list of [GateGuestCard](#schema-gateguestcard) |  |
| `total` | yes | integer | Guests that match the bucket, payment filter, and search. Not the page length. minimum 0. |
| `limit` | yes | integer | 1–500. |
| `offset` | yes | integer | minimum 0. |

### <a id="schema-guestarrivalresult"></a>GuestArrivalResult

Gate flash after recording arrival. Human labels for the screen.
`arrival_time` and `recorded_at` are distinct field names but must be
equal: both are the same server UTC instant written to `arrived_at` and
the audit/write timestamp. No client-supplied time in this release.

| Field | Required | Type | Notes |
|---|---|---|---|
| `guest_name` | yes | string |  |
| `host_name` | yes | string |  |
| `host_room_label` | yes | string |  |
| `recorded_at` | yes | date-time | When the API wrote the arrival record and audit entry. |
| `recorded_by` | yes | string | Full display name of the staff member who recorded the arrival. |
| `arrival_time` | yes | date-time | When the guest entered the hall (stored `arrived_at`). Must equal `recorded_at` (same clock tick; no independent second timestamp). |
| `message` | yes | string |  |

### <a id="schema-guestdepartureresult"></a>GuestDepartureResult

Gate flash after recording departure. Human labels for the screen.
`departure_time` and `recorded_at` are distinct field names but must be
equal: both are the same server UTC instant written to `departed_at` and
the audit/write timestamp. No client-supplied time in this release.

| Field | Required | Type | Notes |
|---|---|---|---|
| `guest_name` | yes | string |  |
| `host_name` | yes | string |  |
| `host_room_label` | yes | string |  |
| `recorded_at` | yes | date-time | When the API wrote the departure record and audit entry. |
| `recorded_by` | yes | string | Full display name of the staff member who recorded the departure. |
| `departure_time` | yes | date-time | When the guest left the hall (stored `departed_at`). Must equal `recorded_at` (same clock tick; no independent second timestamp). |
| `message` | yes | string |  |

### <a id="schema-registersummary"></a>RegisterSummary

| Field | Required | Type | Notes |
|---|---|---|---|
| `inside_count` | yes | integer |  |
| `outside_count` | yes | integer |  |
| `late_count` | yes | integer |  |
| `pending_permission_count` | yes | integer |  |
| `guests_in_hall_count` | yes | integer |  |
| `guests_should_have_left_count` | yes | integer |  |
| `pending_guest_stay_count` | yes | integer |  |
| `blocks` | yes | list of [BlockRegisterCounts](#schema-blockregistercounts) | The same counts for each block. Hall totals are the sum of these rows. |
| `notifications_unread` | yes | boolean | True when `notifications_unread_count` is above zero. |
| `notifications_unread_count` | yes | integer | Events unread by the caller, any age. Use it for the bell and the app badge. minimum 0. |

### <a id="schema-blockregistercounts"></a>BlockRegisterCounts

| Field | Required | Type | Notes |
|---|---|---|---|
| `block_id` | yes | uuid |  |
| `code` | yes | string |  |
| `name` | yes | string |  |
| `inside_count` | yes | integer |  |
| `outside_count` | yes | integer |  |
| `late_count` | yes | integer |  |
| `pending_permission_count` | yes | integer |  |
| `guests_in_hall_count` | yes | integer |  |
| `guests_should_have_left_count` | yes | integer |  |
| `pending_guest_stay_count` | yes | integer |  |

### <a id="schema-registerrow"></a>RegisterRow

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `full_name` | yes | string |  |
| `room_label` | yes | string |  |
| `block_name` | yes | string | Block of her current room. |
| `presence` | yes | `inside` or `outside` |  |
| `state` | yes | `inside` or `outside` or `late` |  |
| `outing_type` | no | `ordinary` or `late_night` or `home_going` or null | Source of the open outing. Null when she is inside. |
| `outside_destination` | no | string or null | Place on the open outing. Empty when the resident is inside. |
| `expected_return_at` | no | date-time or null |  |

### <a id="schema-registerpage"></a>RegisterPage

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [RegisterRow](#schema-registerrow) |  |

### <a id="schema-guardiannotice"></a>GuardianNotice

Whether the guardian has been told about the open outing.

One of: `not_due`, `sent`, `failed`.

### <a id="schema-residentrecord"></a>ResidentRecord

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `full_name` | yes | string |  |
| `enrolment_number` | yes | string |  |
| `course` | no | string or null |  |
| `room_label` | yes | string |  |
| `presence` | yes | `inside` or `outside` |  |
| `state` | yes | `inside` or `outside` or `late` |  |
| `outing` | no | [Outing](#schema-outing) or null | The open outing with status outside, or null when the resident is inside. Cancelled, returned, and planned outings are omitted. |
| `guardian_name` | yes | string | Parent or guardian the hall contacts. |
| `guardian_notice` | yes | `not_due` or `sent` or `failed` |  |

### <a id="schema-residentaccount"></a>ResidentAccount

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `full_name` | yes | string |  |
| `enrolment_number` | yes | string |  |
| `course` | no | string or null |  |
| `room_id` | yes | uuid |  |
| `room_label` | yes | string |  |
| `phone` | no | string or null | The resident's own phone in E.164 with country code. Empty when the hall has not entered it. Optional; not the guardian phone. |
| `guardian_name` | yes | string |  |
| `guardian_phone` | yes | string | E.164, country code required. |
| `status` | yes | `active` or `suspended` |  |
| `presence` | yes | `inside` or `outside` | Inside or outside the hall. Changes when a gate scan records an exit or a return. This is not sign-in. |

### <a id="schema-residentaccountpage"></a>ResidentAccountPage

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [ResidentAccount](#schema-residentaccount) |  |

### <a id="schema-residentcreate"></a>ResidentCreate

| Field | Required | Type | Notes |
|---|---|---|---|
| `full_name` | yes | string | 1–120 characters. |
| `enrolment_number` | yes | string | 1–40 characters. |
| `course` | no | string | at most 120 characters. |
| `room_id` | yes | uuid |  |
| `phone` | yes | string | The resident's own phone in E.164 with country code. Required on office create. Not the guardian phone. pattern `^\+[1-9][0-9]{7,14}$`. |
| `guardian_name` | yes | string | Parent or guardian. Required. 1–120 characters. |
| `guardian_phone` | yes | string | E.164 with country code, for example +919876543210. pattern `^\+[1-9][0-9]{7,14}$`. |
| `temporary_password` | yes | string | 10–200 characters. |

### <a id="schema-residentcreated"></a>ResidentCreated

| Field | Required | Type | Notes |
|---|---|---|---|
| `account` | yes | [ResidentAccount](#schema-residentaccount) |  |
| `hall_pass` | yes | [HallPass](#schema-hallpass) |  |

### <a id="schema-offboardrequest"></a>OffboardRequest

| Field | Required | Type | Notes |
|---|---|---|---|
| `resident_ids` | yes | list of string | Resident ids, at most 100, in the order to offboard. |

### <a id="schema-offboardok"></a>OffboardOk

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | string |  |
| `outcome` | yes | `ok` |  |

### <a id="schema-offboardrefused"></a>OffboardRefused

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | string |  |
| `outcome` | yes | `refused` |  |
| `code` | yes | `account_in_use` or `not_found` |  |
| `message` | yes | string |  |

### <a id="schema-offboardbatch"></a>OffboardBatch

| Field | Required | Type | Notes |
|---|---|---|---|
| `results` | yes | list of [OffboardOk](#schema-offboardok) or [OffboardRefused](#schema-offboardrefused) |  |

### <a id="schema-residentupdate"></a>ResidentUpdate

Contact, room, and status only. `full_name`, `enrolment_number`, and
`course` are refused (extra fields).

| Field | Required | Type | Notes |
|---|---|---|---|
| `room_id` | no | uuid |  |
| `phone` | no | string or null | The resident's own phone. Set to null to clear. Same E.164 pattern as guardian_phone when present. |
| `guardian_name` | no | string | 1–120 characters. |
| `guardian_phone` | no | string | pattern `^\+[1-9][0-9]{7,14}$`. |
| `status` | no | `active` or `suspended` |  |

### <a id="schema-staffaccount"></a>StaffAccount

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `full_name` | yes | string |  |
| `username` | yes | string |  |
| `role` | yes | `gate` or `warden` or `provost` |  |
| `job_title` | yes | string |  |
| `status` | yes | `active` or `suspended` |  |

### <a id="schema-staffpage"></a>StaffPage

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [StaffAccount](#schema-staffaccount) |  |

### <a id="schema-staffcreate"></a>StaffCreate

| Field | Required | Type | Notes |
|---|---|---|---|
| `full_name` | yes | string | 1–120 characters. |
| `username` | yes | string | 1–80 characters. |
| `role` | yes | `gate` or `warden` or `provost` |  |
| `job_title` | yes | string | Name of the post. Gate staff scan. The provost approves requests and keeps hall records. 1–80 characters. |
| `temporary_password` | yes | string | 10–200 characters. |

### <a id="schema-staffupdate"></a>StaffUpdate

| Field | Required | Type | Notes |
|---|---|---|---|
| `full_name` | no | string | 1–120 characters. |
| `job_title` | no | string | 1–80 characters. |
| `status` | no | `active` or `suspended` |  |

### <a id="schema-block"></a>Block

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `code` | yes | string | Short code used in room labels. Utility has no letter on the hall page, so its code is Utility. |
| `name` | yes | string |  |
| `floors` | yes | integer or null | A, B, C, and D have 4. The hall page does not state a floor count for Utility. |
| `room_count` | yes | integer | Published room count for this block. Block-A 50, Block-B 58, Block-C 42, Block-D 40, Utility 16. |
| `rooms_on_file` | yes | integer | How many room rows exist for this block. Utility starts at 0 until the provost adds doors. Resident blocks A–D are seeded to match room_count. minimum 0. |
| `beds_per_room` | yes | integer | The hall page states a room capacity of 2. |
| `status` | yes | `active` or `inactive` | `active` while the hall uses this block. `inactive` when retired. |

### <a id="schema-roompage"></a>RoomPage

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [Room](#schema-room) |  |

### <a id="schema-blockcreate"></a>BlockCreate

| Field | Required | Type | Notes |
|---|---|---|---|
| `code` | yes | string | 1–16 characters. |
| `name` | yes | string | 1–80 characters. |
| `floors` | no | integer or null |  |
| `room_count` | yes | integer | 1–500. |
| `beds_per_room` | yes | integer | 1–6. |

### <a id="schema-blockupdate"></a>BlockUpdate

| Field | Required | Type | Notes |
|---|---|---|---|
| `name` | no | string | 1–80 characters. |
| `floors` | no | integer or null |  |
| `room_count` | no | integer | 1–500. |
| `beds_per_room` | no | integer | 1–6. |
| `status` | no | `active` or `inactive` |  |

### <a id="schema-room"></a>Room

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `block_id` | yes | uuid |  |
| `number` | yes | string | Door number, kept as written. The hall page does not publish door numbers. |
| `label` | yes | string |  |
| `bed_count` | yes | integer | Copied from the block when the room is created. Active residents assigned here, including a suspended resident who has not moved, cannot exceed this. |
| `status` | yes | `active` or `inactive` | `active` while the room can be assigned. `inactive` when retired. |

### <a id="schema-roomcreate"></a>RoomCreate

| Field | Required | Type | Notes |
|---|---|---|---|
| `block_id` | yes | uuid |  |
| `number` | yes | string | 1–12 characters. |

### <a id="schema-roomupdate"></a>RoomUpdate

| Field | Required | Type | Notes |
|---|---|---|---|
| `number` | no | string | 1–12 characters. |
| `bed_count` | no | integer | 1–6. |
| `status` | no | `active` or `inactive` |  |

### <a id="schema-hallsettings"></a>HallSettings

| Field | Required | Type | Notes |
|---|---|---|---|
| `hall_name` | yes | string |  |
| `university_name` | yes | string |  |
| `timezone` | yes | string |  |
| `grace_minutes` | yes | integer |  |
| `summer_outing_start` | yes | string | Ordinary outing window start (summer). Kept as HH:MM. Shown as 6:00 AM. Starts as 06:00. pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `summer_outing_end` | yes | string | Ordinary outing window end (summer). Kept as HH:MM. Shown as 6:30 PM. Starts as 18:30. pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `winter_outing_start` | yes | string | Ordinary outing window start (winter). Same as summer for now. Starts as 06:00. pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `winter_outing_end` | yes | string | Ordinary outing window end (winter). Same as summer for now. Starts as 18:30. pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `summer_season_start` | yes | string | Month and day the summer ordinary outing window begins. Shown as 01 April. Starts as 04-01. pattern `^(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$`. |
| `winter_season_start` | yes | string | Month and day the winter ordinary outing window begins. Shown as 01 October. Starts as 10-01. pattern `^(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$`. |
| `permission_lead_minutes` | yes | integer | Minutes before a permission start when a resident may leave. Aligns with guest_min_lead_days naming. |
| `guest_max_inclusive_days` | yes | integer |  |
| `guest_min_lead_days` | yes | integer |  |
| `scan_duplicate_window_seconds` | yes | integer |  |

### <a id="schema-hallsettingsupdate"></a>HallSettingsUpdate

| Field | Required | Type | Notes |
|---|---|---|---|
| `hall_name` | no | string | 1–160 characters. |
| `university_name` | no | string | 1–160 characters. |
| `grace_minutes` | no | integer | 0–180. |
| `summer_outing_start` | no | string | pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `summer_outing_end` | no | string | pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `winter_outing_start` | no | string | pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `winter_outing_end` | no | string | pattern `^([01][0-9]|2[0-3]):[0-5][0-9]$`. |
| `summer_season_start` | no | string | pattern `^(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$`. |
| `winter_season_start` | no | string | pattern `^(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$`. |
| `permission_lead_minutes` | no | integer | 0–180. |
| `guest_max_inclusive_days` | no | integer | 1–30. |
| `guest_min_lead_days` | no | integer | 0–14. |
| `scan_duplicate_window_seconds` | no | integer | 0–600. |

### <a id="schema-hallnotifications"></a>HallNotifications

| Field | Required | Type | Notes |
|---|---|---|---|
| `late_sms_template` | yes | string | Placeholders: {resident_name}, {room}, {expected_return_local}, {hall_name}. |
| `return_sms_template` | yes | string | Placeholders: {resident_name}, {room}, {returned_at_local}, {hall_name}. |
| `third_late_sms_template` | yes | string | Placeholders: {resident_name}, {room}, {late_count}, {academic_year}, {hall_name}. |
| `permission_approved_sms_template` | yes | string | Placeholders: {resident_name}, {room}, {permission_type}, {leave_local}, {return_local}, {hall_name}. |
| `guest_digest_sms_template` | yes | string | Placeholders: {hall_name}, {hall_date}, {count}, {lines}. |
| `academic_year_start` | yes | string | Month and day the academic year opens, hall local. Default 1 July. pattern `^(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$`. |
| `office_sms_phones` | yes | list of string | E.164 numbers for the guest digest. Empty means the digest sends nothing. |
| `guest_digest_hour` | yes | integer | Hall-local hour a later job should call the digest. The route itself does not check it. Default 20. 0–23. |

### <a id="schema-hallnotificationsupdate"></a>HallNotificationsUpdate

| Field | Required | Type | Notes |
|---|---|---|---|
| `late_sms_template` | no | string | at least 1 characters. |
| `return_sms_template` | no | string | at least 1 characters. |
| `third_late_sms_template` | no | string | at least 1 characters. |
| `permission_approved_sms_template` | no | string | at least 1 characters. |
| `guest_digest_sms_template` | no | string | at least 1 characters. |
| `academic_year_start` | no | string | pattern `^(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])$`. |
| `office_sms_phones` | no | list of string |  |
| `guest_digest_hour` | no | integer | 0–23. |

### <a id="schema-guestdigestresult"></a>GuestDigestResult

| Field | Required | Type | Notes |
|---|---|---|---|
| `hall_date` | yes | date | Hall calendar date the digest covers. |
| `stay_count` | yes | integer | minimum 1. |
| `message_count` | yes | integer | One recorded SMS per office phone. minimum 1. |
| `truncated` | yes | boolean | True when the body dropped lines and ends with +N more in app. |

### <a id="schema-smsmessage"></a>SmsMessage

Provost SMS log row. Transport vendor is not part of the public contract.
A guest digest has no outing and no resident.

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `outing_id` | yes | uuid or null |  |
| `resident_id` | yes | uuid or null |  |
| `resident_name` | no | string or null |  |
| `notice_type` | yes | `late_notice` or `return_notice` or `third_late` or `permission_approved` or `guest_digest` | Late notice, return notice, third late in the academic year, approved permission, or guest digest. |
| `recipient_phone` | yes | string | Guardian phone copied at send time. Country code required. pattern `^\+[1-9][0-9]{7,14}$`. |
| `body` | yes | string | Filled message. Times are described for display as 12-hour; this body is the text that was sent. |
| `status` | yes | `sent` or `failed` |  |
| `created_at` | yes | date-time |  |

### <a id="schema-smspage"></a>SmsPage

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [SmsMessage](#schema-smsmessage) |  |

### <a id="schema-auditevent"></a>AuditEvent

| Field | Required | Type | Notes |
|---|---|---|---|
| `id` | yes | uuid |  |
| `occurred_at` | yes | date-time |  |
| `actor_user_id` | no | uuid or null |  |
| `actor_name` | no | string or null |  |
| `action` | yes | string |  |
| `entity_type` | yes | string |  |
| `entity_id` | yes | string |  |
| `summary` | yes | string |  |

### <a id="schema-auditpage"></a>AuditPage

| Field | Required | Type | Notes |
|---|---|---|---|
| `total` | yes | integer | minimum 0. |
| `limit` | yes | integer |  |
| `offset` | yes | integer |  |
| `items` | yes | list of [AuditEvent](#schema-auditevent) |  |
