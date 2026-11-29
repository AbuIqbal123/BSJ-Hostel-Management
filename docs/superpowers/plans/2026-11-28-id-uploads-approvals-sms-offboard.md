# Multi-phase plan: ID uploads, approvals, SMS, offboard

> **For operators:** This file is the deliverable. Run one PR at a time. Do not implement until explicitly told to start a named PR.  
> **Spec:** [`docs/superpowers/specs/2026-11-28-id-uploads-approvals-sms-offboard-design.md`](../specs/2026-11-28-id-uploads-approvals-sms-offboard-design.md)  
> **Workflow:** poteto multi-phase plan + hall coding principles + contract-maintenance + TDD

**What changes for the hall:** required ID capture for residents and guests; warden-first permission pings; SMS hooks for third late, permission approval, and guest digests (mock-ready, cron dormant); office offboard to free rooms.

## PR landing order and dependency graph

```mermaid
flowchart LR
  PR0[PR0 shared documents]
  PR1[PR1 resident ID]
  PR2[PR2 guest ID]
  PR3[PR3 warden-primary push]
  PR4[PR4 SMS scenarios]
  PR5[PR5 offboard]
  PR0 --> PR1
  PR0 --> PR2
  PR3
  PR4
  PR5
```

| PR | Branch from | Depends on | Review-gated UI? |
|---|---|---|---|
| **PR0** Shared document store + phone prepare-upload generalization | trunk (`dev`) | — | No (library + API helpers; optional thin test-only route if needed) |
| **PR1** Resident identity document on onboard | `dev` | PR0 merged | Yes |
| **PR2** Guest identity document on guest-stay submit | `dev` | PR0 merged | Yes |
| **PR3** Special-permission new-request notify wardens only | `dev` | — | Light (notification behavior) |
| **PR4** SMS: 3× late year, permission approved, guest digest (+ cron docs, cron **off**) | `dev` | — | No (admin settings + mock SMS log) |
| **PR5** Individual + bulk offboard | `dev` | — | Yes |

PR1 and PR2 may proceed in parallel after PR0. PR3–PR5 are independent of uploads.

## Global constraints

- Coding: [`docs/engineering/coding-principles.md`](../../engineering/coding-principles.md)
- Contract: `.grok/skills/contract-maintenance/SKILL.md`; do not bump API/DB/test/schema versions on dev
- TDD: failing check first; `docs/tests/tests.md` entry in the same change
- Verification: unit/E2E + live surface + name a perf/sanity probe where bytes or SMS volume matter
- Response field names: domain names (`guest_name`, …), never generic `title`/`subtitle`
- Live SMS / Fly cron: **not enabled** in PR4; document enablement checklist only

---

## PR0 — Shared identity / receipt document primitives

### Depends on

- [x] Nothing (from `dev`)

### Files it may touch

- `backend/app/shared/documents/` (new: sniff, size cap, store/fetch blob helpers)
- `backend/app/shared/migrations/00xx_documents_*.sql` only if a generic table is introduced; otherwise helpers only and domain tables land in PR1/PR2
- `mobile/src/prepare-upload.ts`, `mobile/src/payment-file.ts` (generalize without breaking payments)
- `docs/database/database.md` (document rules shared section if table lands here)
- `docs/tests/tests.md`
- Prefer **not** rewriting payment evidence routes in this PR unless the extract is mechanical and tests stay green

### One change

Shared parse/sniff/size/store/download helpers matching payment-evidence rules (≤2 MiB, JPEG/PNG/PDF from magic bytes). Phone prepare-upload usable for identity docs (HEIC→JPEG).

### Result you see

Payment upload still works. New helpers have tests. No product requirement yet for resident/guest ID screens.

### Verification

- [x] **Unit:** sniff/refuse/size tests green (`.venv/bin/pytest` narrow) — 12 passed incl. payment evidence
- [x] **Live:** payment evidence E2E suite green (same bytes/errors as before)
- [x] **Perf/sanity:** 2 MiB accept / oversize 413 covered in shared tests
- [x] `ruff check`; `check_docs.py` (104 tests)

**Status:** done in working tree (not committed). Ready for PR1.

---

## PR1 — Resident ID on onboarding

### Depends on

- [x] PR0 in working tree

### Files it may touch

- `backend/app/shared/migrations/` — resident identity document metadata + blob
- `backend/app/shared/auth/` onboard + gate `identity_document_required`
- `backend/app/staff/office/` admin upload/view if office create
- `backend/openapi.yaml` → `docs/api/api.md`
- `docs/database/database.md`, `docs/design/workflows.md`, `docs/tests/tests.md`
- `postman/` Auth / Devices as appropriate
- `mobile/src/app/onboard.tsx`, onboard helpers, session gate, shared picker UI
- `mobile/src/app/staff/office/resident*.tsx` view/upload

### One change

Resident onboard wizard inserts required ID as **step 2** (after name/enrolment/phone/password, before guardian and room). Account is usable as a resident only once the labeled ID document is stored; office can view it.

### Result you see

Onboard steps: person → **ID (label + camera/library/file + optional note)** → guardian → room/course → submit → auto-upload ID. Missing document blocks step 2 advance and blocks resident APIs until uploaded. Staff open resident and view ID.

### Verification

- [x] **Unit/E2E:** onboard without doc → 403; with doc → OK; wrong type 415; oversize 413 (shared upload rule)
- [x] **Live:** full pytest 182 passed (includes identity E2E)
- [x] **Perf/sanity:** download private/no-store; lists omit blob
- [ ] Operator UI review before merge

**Status:** done in working tree (not committed). Soft-launch note: no recovery screen if app dies after account create and before ID upload — `/me` stays gated until upload or office attaches.

---

## PR2 — Guest ID on guest-stay submit

### Depends on

- [x] PR0 + PR1 in working tree

### Files it may touch

- Guest stay migration for guest ID metadata + blob
- `backend/app/residents/guests/`
- OpenAPI Guest Stays tag, Postman Guest Stays
- `docs/database/database.md`, workflows, tests
- `mobile/src/app/(resident)/guest.tsx`, `guest-form.ts`, staff `guests.tsx`

### One change

Guest stay create requires guest ID document + label + optional note; host and warden/provost can download.

### Result you see

Guest form blocks submit until file attached. Staff detail shows label/note and opens file.

### Verification

- [x] **E2E:** create then upload; decisions/arrival 409 without ID; notices deferred until upload
- [x] **Live:** guest-related pytest 43 + related 5 passed
- [x] **Perf/sanity:** lists expose `guest_identity_provided` only
- [ ] Operator UI review before merge

**Status:** done in working tree. Sequencing: JSON create → identity upload → then roommate/staff notify.

---

## PR3 — Warden-primary special permission notifications

### Depends on

- [x] Nothing

### Files it may touch

- Push dispatch on permission submit (`backend/app/residents/permissions/`, staff notification helpers)
- Possibly `docs/design/notifications.md`, `docs/tests/tests.md`
- Mobile staff copy only if needed (no dual-approve UI)

### One change

New permission request pushes (and equivalent staff inbox fan-out) go to **wardens only**. Provost can still list and decide.

### Result you see

Warden phone gets the ping; provost does not; provost approval still works.

### Verification

- [x] **E2E / unit:** `permission_requested` → warden tokens only; provost can still list/approve
- [x] **Live:** push + permission + staff-notification tests (10) passed
- [x] **Perf/sanity:** kind→roles on PushJob; guest/late still register (warden+provost)
- [ ] Light operator check on staff Requests tab

**Status:** done in working tree. Inbox view still lists permission_requested for provost (queue), no push ping.

---

## PR4 — SMS scenarios (dormant go-live)

### Depends on

- [x] Nothing (uploads not required)

### Files it may touch

- `backend/app/shared/sms.py` (extend notice types; keep mock/`dlt` stub)
- `hall_settings` / admin notifications routes — templates, `academic_year_start`, `office_sms_phones`, `guest_digest_hour`
- Late path call site (register/gate) for 3× year SMS
- Permission decision path for approval SMS
- `POST .../admin/sms/guest-digest` (idempotent)
- `docs/database/database.md`, OpenAPI, tests, office SMS / notifications UI
- `docs/engineering/` short “enable guest digest cron” note (Fly schedule **not** turned on)

### One change

Implement the three SMS behaviors end-to-end on the **mock** driver, with settings and idempotency. Document Fly cron; leave cron disabled.

### Result you see

Admin templates/settings editable. Mock SMS log shows third-late, permission-approved, and digest messages in tests. Production cron checklist exists but inactive.

### Verification

- [x] **E2E:** mock 4a/4b/4c; digest idempotent per hall date; empty → 204 (18 pytest)
- [x] **Live:** mock path + admin SMS log labels for new notice types
- [x] **Perf/sanity:** digest ≤480 chars; no phones → 204
- [x] Confirm Fly cron **not** enabled (`docs/engineering/guest-digest-cron.md`; fly.toml comment only)

### Enable later (checklist, not this PR)

- [ ] Live `SMS_DRIVER` / DLT credentials configured per hall policy
- [ ] Office phones + digest hour set
- [ ] Enable Fly cron → `POST` guest-digest with service auth
- [ ] Smoke one mock-off digest in staging

**Status:** done in working tree. Soft-launch: office notifications UI still edits only late/return templates; new settings via API. Digest hour is for the future scheduler; the route accepts any hour.

---

## PR5 — Offboard individual + year-end bulk

### Depends on

- [x] Nothing

### Files it may touch

- Office resident routes + OpenAPI Hall office / admin
- Align with existing self-delete semantics (`docs/database/database.md`)
- `mobile/src/app/staff/office/residents.tsx` (and detail)
- tests, Postman

### One change

Provost offboards one or many residents: room freed, access revoked, history retained; same in-hall/guest refusals as self-delete.

### Result you see

Office can clear beds at year end; new onboard can take freed rooms; leavers cannot sign in.

### Verification

- [x] **E2E:** offboard + self-delete tests (6 passed); audit `resident.offboarded` via migration 0030
- [x] **Live:** office resident detail Offboard button (provost)
- [x] **Perf/sanity:** bulk cap 100; per-id results continue after refusal
- [ ] Operator UI review before merge

**Status:** done in working tree. Shared `end_residency` in `departure.py`. Bulk multi-select list UI deferred; API + single-resident screen cover year-end via Postman/scripted ids.

---

## Unproven until a PR runs

- Exact migration numbers (assign at implement time)
- Whether payment evidence is migrated onto shared helpers in PR0 or left for a tiny follow-up
- DLT template registration / TRAI copy (out of band)
- Academic year start default date (confirm with hall; store as setting)

## How to start execution

Say which PR to implement first (recommended: **PR0**). Operator runs poteto **feature** playbook per PR with contract-first + TDD.
