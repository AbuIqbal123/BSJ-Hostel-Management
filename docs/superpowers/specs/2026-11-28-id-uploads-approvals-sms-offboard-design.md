# ID uploads, approval routing, SMS, and year-end offboard

**Date:** 2026-11-28  
**Status:** agreed for phased implementation (pick up PR-by-PR)  
**Area:** onboarding, guest stays, special permissions, SMS, office residents

## Goal

Add required identity-document capture for residents and guests, make wardens the primary special-permission actors without bombarding the provost, extend guardian/office SMS for three product scenarios (dormant until live SMS is configured), and give the office an industry-standard way to offboard leavers and free rooms.

## Non-goals

- Live DLT / production SMS activation in these PRs (mock path + contracts + hooks only until hall SMS is configured)
- Object storage (S3/R2); revisit only if Turso blobs become a problem
- Hard-deleting resident history
- Changing roommate approval rules for guest stays
- New visual language on the phone (additive UX only)

## Locked product decisions

| Topic | Decision |
|---|---|
| Sequencing | Independent phases / PRs from trunk where possible |
| Resident ID on onboard | Required; label Aadhaar / student ID / passport; optional short note. Phone wizard step order: (1) full name, enrolment, phone, password → (2) ID upload → (3) guardian → (4) room/course. Soft launch OK with Turso blobs. |
| Guest ID on guest-stay submit | Required; same label + optional note |
| Capture UX | Camera, camera roll, and file picker (PDF/JPEG/PNG; HEIC converted on phone) |
| Storage | Extend existing Turso BLOB pattern (≤2 MiB; magic sniff; authenticated GET) |
| Special permissions | Either warden or provost may decide (unchanged capability); warden-primary UI; **new-request push/inbox to wardens only** |
| Home-going / late-night SMS | Guardian SMS **on approval only** |
| Late escalation | Academic-year window; one SMS when the resident’s late count first reaches 3; year start configurable |
| Office guest SMS | Daily digest to configurable E.164 recipient(s); configurable hall-local hour (default 20:00); empty days send nothing |
| Digest runner | Fly cron → internal POST; **not activated** until SMS is set up (code + docs ready) |
| Move-out | Individual offboard + year-end bulk; free room; revoke access; keep history (extend self-delete / suspend pattern) |

## Principles that shaped this

- Hall [`coding-principles.md`](../../engineering/coding-principles.md): one shared document module (DRY), shy upload helpers, small blast radius per PR, persistence behind our own shapes.
- pstack **sequence-verifiable-units**: each phase ends in a checkable state before the next starts.

## Architecture overview

```mermaid
flowchart TB
  subgraph phone [Phone]
    Onboard[Onboard ID step]
    GuestForm[Guest stay form]
    UploadUX[Camera / library / files]
    Prep[prepare-upload compress]
  end
  subgraph api [Hall API]
    DocMod[shared documents module]
    OnboardAPI[auth onboard]
    GuestAPI[guest stays]
    PermAPI[permissions]
    SmsMod[shared sms]
    Offboard[office offboard]
  end
  subgraph db [Turso]
    Meta[document metadata]
    Blob[document blob tables]
    HallSet[hall_settings / notifications]
  end
  UploadUX --> Prep --> DocMod
  Onboard --> OnboardAPI --> DocMod
  GuestForm --> GuestAPI --> DocMod
  DocMod --> Meta
  DocMod --> Blob
  PermAPI -->|approve| SmsMod
  SmsMod --> HallSet
  Offboard --> db
```

---

## Phase 0 — Shared identity documents (foundation)

**One change:** a reusable document attachment seam used by later phases. No product screen required to depend on it yet if extracted behind payment-evidence-compatible helpers first; prefer extracting shared parse/store/download once before two ID features copy-paste.

### Data shape

- Document kinds: `aadhaar` | `student_id` | `passport`
- Optional `note` (short text, length-capped)
- Metadata: original name, content type (`image/jpeg` | `image/png` | `application/pdf`), size, uploaded_at, uploaded_by
- Bytes: separate blob table(s), 1…2097152 bytes, same rules as payment evidence
- Lists never join blob tables

### Phone

- Generalize [`mobile/src/prepare-upload.ts`](../../../mobile/src/prepare-upload.ts) / payment picker into a shared “pick identity or receipt file” path (camera, library, documents). HEIC → JPEG on device. Refuse unsupported types with clear copy.

### Verification

- Unit/E2E: magic sniff, size cap, replace/upsert, authz on GET
- Live: multipart upload + authenticated download round-trip on scratch API

---

## Phase 1 — Resident ID on onboarding

**Depends on:** Phase 0  
**One change:** self-onboard (and office create) cannot complete without a required identity document.

### Phone wizard (locked)

Four steps (was three). Draft state on the phone keeps the prepared file across steps until final submit.

1. **Person** — full name, enrolment number, phone, password  
2. **Identity document** — label (Aadhaar / student ID / passport), pick camera / library / file, optional short note; cannot advance without a valid prepared file  
3. **Guardian** — guardian name and phone (unchanged)  
4. **Room / course** — block, room, optional course; then submit (unchanged fields)

### Rules

- Account create stays JSON `POST /api/v1/auth/onboard` at the end of step 4 (no account yet during step 2). Phone holds the prepared upload in the signup draft.
- Immediately after 201, sign-in (or use returned tokens if any) and `POST /api/v1/me/identity-document` (multipart: file + label + optional note). Until a document exists, resident API returns `403 identity_document_required` except sign-in, that upload, and sign-out.
- Soft launch: Turso BLOB storage is accepted; revisit object storage only if it becomes a problem.
- Office create: provost uploads on behalf via admin route, or same gate until attached.

### Who can view

- Resident: own document metadata + download  
- Warden / provost: view/download for office review  
- Gate: no

### Verification

- Onboard without file → cannot use resident features  
- Onboard with Aadhaar JPEG → document stored; office can open it  
- Artifact optional for blob bytes (prefer metadata assertions + size/type)

---

## Phase 2 — Guest ID on guest-stay request

**Depends on:** Phase 0 (Phase 1 independent)  
**One change:** submitting a guest stay requires guest identity document + label + optional note.

### Rules

- Upload before or as part of submit; stay create refused without document (`422` / explicit error).
- Staff and host can view; roommates see that ID was provided, download only if product already allows sensitive fields to roommates — **default: host + warden/provost only** (shy: least privilege).

### Verification

- Submit without ID refused  
- Submit with passport PDF stored; staff detail can open it

---

## Phase 3 — Special permission notifications (warden-primary)

**Independent of uploads.**  
**One change:** new late-night / home-going request push (and staff inbox if any) targets **wardens only**; provost retains decide capability and queue access without a new-request ping.

### Rules

- Decision rights unchanged (`OfficeDep` / warden|provost).
- Staff UI copy can prefer “Warden review” language; provost still opens the same queue.
- Do not add dual-signature workflow.

### Verification

- Submit permission → wardens get push; provost device does not  
- Provost can still approve from queue

---

## Phase 4 — SMS scenarios (code ready; live path dormant)

**Independent of uploads; can land after Phase 3.**  
**One change:** three SMS behaviors behind existing `SMS_DRIVER` (`mock` works in tests; `dlt` remains stub until configured). Fly cron for digest is documented and implemented as an authenticated internal route, **not enabled in Fly** until SMS go-live.

### 4a — Third late in academic year → guardian

- Hall setting: `academic_year_start` (month-day or full date policy in `database.md`)
- Count late outing events that already qualify for late notice (same definition as today’s late path) since year start
- When count first reaches 3, send one guardian SMS (new `notice_type`, idempotent per resident per year)
- Template on notification settings

### 4b — Home-going / late-night approved → guardian

- On permission decision `approved`, send guardian SMS with resident name, type, leave/return details from the permission record
- Idempotent per permission id
- Template on notification settings

### 4c — Guest-approval daily digest → office numbers

- Settings: `office_sms_phones` (one or more E.164), `guest_digest_hour` (0–23, hall local, default 20), template
- `POST /api/v1/admin/sms/guest-digest` (or operations internal) — provost/service auth; idempotent for hall date
- Body: count of stays that became `approved` since last successful digest (or since start of hall day); short lines; truncate with “+N more in app”
- Empty set → 204 / no send
- **Fly:** cron snippet in engineering notes; leave commented / disabled until SMS setup

### Verification

- Mock driver records rows for 4a/4b/4c  
- Digest twice same day → one send  
- No Fly cron required for CI

---

## Phase 5 — Resident offboard (individual + year-end bulk)

**Independent.**  
**One change:** office can end residency without hard-delete, freeing beds for the next cohort.

### Rules

- Build on existing self-delete / suspend behavior: free `room_id`, revoke sessions and hall pass usability, strip or retain PII per current self-delete contract (align office offboard with that document — prefer **named `left` or reuse suspend + clear room** so enrolment can return for a new student)
- Individual: provost selects resident → offboard
- Bulk: provost selects many (or “all active except …”) for year-end
- Refuse while outside or guest still in hall (same gates as self-delete)
- History/outings/SMS rows remain

### Verification

- Offboard one → room bed free; sign-in fails appropriately; another student can take the room  
- Bulk offboards N residents with the same invariants  
- Outside resident refused

---

## Contract and docs (every phase)

Same change updates owning docs: `docs/database/database.md`, `backend/openapi.yaml` → regenerate `docs/api/api.md`, `docs/tests/tests.md`, workflows/notifications as needed, Postman folders by URL prefix. Dev versions stay at 1 (no bump).

## Open implementation notes (not product forks)

- Onboard UX step order fixed: person → ID → guardian → room; server gate is JSON create + immediate upload + `identity_document_required`.
- Thumbnail generation deferred; display via authenticated download + phone image viewer / PDF intent.
- Payment evidence may later call the shared document helpers; not required in Phase 0 if that widens blast radius — extract shared parse/size/sniff first, migrate payment in a follow-up if cheap.
