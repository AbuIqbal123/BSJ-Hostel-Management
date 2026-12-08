# Begum Sultan Jahan Hall — what the hall keeps

Version: **1**

Status: agreed. The service creates these records when it starts. They match this document.

This document is the source of truth for what is stored and how a record is allowed to change. It is written for the hall. The software follows it. What a person sends and receives is in [`api.md`](../api/api.md). The picture of what is running is [`system-architecture.md`](../architecture/system-architecture.md).

The service records which migration file it has applied in `schema_migrations`, in the same transaction as the file. That list is not a hall record.

## Contents

- [Where this comes from](#where-this-comes-from)
- [What the hall already decided](#what-the-hall-already-decided)
- [Still for the hall to decide](#still-for-the-hall-to-decide)
- [How a value is kept and how it is shown](#how-a-value-is-kept-and-how-it-is-shown)
- [How the records connect](#how-the-records-connect)
- [Hall settings](#hall-settings)
- [Places](#places)
  - [Blocks](#blocks)
  - [Rooms](#rooms)
  - [Destinations](#destinations)
- [Accounts](#accounts)
  - [People](#people)
  - [Residents](#residents)
  - [Resident identity documents](#resident-identity-documents)
  - [Staff](#staff)
  - [Signed-in session](#signed-in-session)
- [Permissions](#permissions)
  - [Permission lifecycle](#permission-lifecycle)
- [Resident notifications](#resident-notifications)
- [Outings](#outings)
  - [Ordinary outing](#ordinary-outing)
  - [Leaving on a permission](#leaving-on-a-permission)
  - [Return](#return)
  - [Late](#late)
- [Guest stays](#guest-stays)
  - [Guest lifecycle](#guest-lifecycle)
  - [Guest stay decisions](#guest-stay-decisions)
  - [Guest lists](#guest-lists)
- [Messages to the parent or guardian](#messages-to-the-parent-or-guardian)
- [Audit log](#audit-log)
- [Who can do what](#who-can-do-what)
- [What the register counts](#what-the-register-counts)
- [History that is not its own list](#history-that-is-not-its-own-list)
- [What this version does not keep](#what-this-version-does-not-keep)
- [Indexes](#indexes)

## Where this comes from

The rules in this document are the contract. The room inventory is taken from the hall's own page, [Begum Sultan Jahan Hall](https://www.amu.ac.in/halls/begum-sultan-jahan-hall), read on 30 September 2026. Ordinary hours are taken from the hall's SOP 06, Outing, Late-Night Permission, Home going and Emergency Protocol, and from SOP 07, Maintenance of Register at the Gate. Both were read from the hall's SOP page on the same date. The dates when summer hours become winter hours are taken from the seasonal split published by [AMU University Health Services](https://www.amu.ac.in/miscellaneous/universiy-health-services/out-patient-department): 1 April through 30 September, and 1 October through 31 March. Where those sources do not decide a detail the system still needs, the detail is listed under Still for the hall to decide and stored as a hall setting.

## What the hall already decided

- The hall is Begum Sultan Jahan Hall, Aligarh Muslim University. The hall page lists 206 double rooms and 412 beds. For session 2025–26 the same page lists 506 resident students and 434 non-resident students. That roll is not a room count. This system keeps the provost, wardens, and gate staff.
- A resident has one permanent hall pass. It is not replaced for each outing. The same code records leaving and coming back. A warden or the provost can issue a new code from the resident's record. The steps are under Residents. The resident phone shows that code for one outing at a time, the one she can use now (see Leaving on a permission): an ordinary outing from 30 minutes before its start, or a late-night or home-going permission from its lead before departure, until that outing ends. While she is outside, the code stays available until the return scan, for every type. The gate scan still decides the movement.
- An ordinary outing is a same-day outing inside ordinary hours. The resident sets the destination and the expected return in the app before going to the gate. The gate scan does not ask for either. If either is missing, the scan does not let her out. An ordinary outing needs no warden approval. The scan records the exit, the time, and which staff member scanned.
- Ordinary hours are a window with a start and an end. Summer is 1 April through 30 September and winter is 1 October through 31 March. For now both seasons use 6:00 AM to 6:30 PM (posted hall rules). On 30 September the summer window is in force. On 1 October the winter window is in force. The clock times and the two start dates are under Hall settings.
- Grace is 30 minutes after the expected return. An expected return of 7:00 PM means grace ends at 7:30 PM.
- A message to the parent or guardian is sent only on the third late return in the academic year: one third-late message. The first and second late returns send no message, a later late return in the same year sends no further message, and a late return sends no second message. An on-time return sends nothing. Every resident has a guardian phone, so the number is always on file.
- Late-night permission is for staying in Aligarh after ordinary hours. A **warden or the provost** must approve it before the resident leaves. The hall records the place, the reason, the departure, and the expected return.
- Home going is leave for home. The hall records the home address, the reason, the departure, and the return. A **warden or the provost** must approve it before the resident leaves.
- A rejection does not block an ordinary outing inside ordinary hours.
- Gate staff scan the hall pass. A second immediate scan must not undo the movement. The gate screen for that case says the resident is already outside and should present the same pass on return.
- The register shows who is inside, outside, or late, and the permissions still waiting. It shows those counts for the whole hall and again for each block. Search is by name or room. A register list row names the outside destination when the resident is outside. A resident record includes the open outside outing when she is outside — place, exit, expected return, grace, outing type — and whether the guardian was told. When she is inside, that outing field is null; cancelled, returned, and planned outings are not shown there.
- A warden or the provost sees the whole hall and can export the register. Hall settings and notification templates stay with the provost.
- A guest stay is applied for by the host resident at least one day before the start date, for at most 7 days counting the first and last day. 18 September 2026 through 21 September 2026 is 4 days. Payment is marked at the hall office, not collected in the app. Guests have no hall pass. Gate staff record arrival and departure from a list. A guest stays on the dining count until departure is recorded, including when the end date has passed.
- A guest stay keeps one decision row for each roommate who approves or rejects it, and one hall-office row. The hall-office row stores `role` `provost` as the slot. That slot is not the account role. `actor_user_id` is the warden or provost who decided. The required roommates are the other residents on the host's room now whose accounts are active. The host is not among them. A suspended resident who has not been moved still occupies a bed, and she is not a required roommate. When no other active resident shares the room, there is no roommate to ask. The stay stays waiting until every roommate required now and the hall office have approved, in either order. Either no rejects it at once. A roommate's no leaves the staff decision on the stay empty. The hall office's no, and the yes that completes approval, name that warden or provost on the stay. The rows stay, including after a roommate moves, and a host edit does not clear them.
- Emergency alerts are not in this version. An alert must not approve leave or change whether a resident is outside.
- Parents and guardians do not use the app. A text message is the only channel to them.
- A resident may self-onboard with her full name, enrolment number, chosen password, own phone, guardian name and phone, and a selected block and room. On that form the resident phone and the guardian phone are Indian mobiles: +91 followed by exactly 10 digits. The account starts **active**, can sign in immediately, and receives its hall pass. The phone then stores her identity document. Until that file is stored, resident routes under `/api/v1/me` refuse with `identity_document_required`, except the upload and the metadata read she needs to finish. Staff (gate, warden, provost) are never self-onboarded. She can delete that account from the phone. Deletion asks for her current password, revokes her sessions, cancels planned outings and permissions and guest stays that have not arrived, and frees her room. Her name, phone, guardian, enrolment, hall pass, and identity document are removed. The account is suspended under a new username she does not know, so the old enrolment can be used again and sign-in with it fails. Outings, permissions, guest stays, and audit rows the hall already kept stay, without her name. Deletion is refused while she is outside or a guest of hers is still in the hall. The first deletion creates an inactive Utility room, `Utility-former`, that holds these accounts and is not offered at signup. The provost can end residency the same way for one resident or for a list of at most 100 (`POST /api/v1/admin/residents/{id}/offboard` and `POST /api/v1/admin/residents/offboard`). That path does not ask for her password. A resident who is outside or still has a guest in the hall is refused; in a bulk call the others still leave. An already-offboarded id is ok again and does not write another audit row.
- Every time a person sees is India time, on a 12-hour clock. Every date a person sees is the day, the month name, and the year.

## Still for the hall to decide

These are stored as settings so the hall can set them later without reshaping the records.

| What the hall sets | Until the hall decides | Why it is open |
|---|---|---|
| How long a second scan is ignored | 45 seconds | A second scan in this gap must not undo the movement. A later scan of a resident who is outside records the return. |
| How early a permission may be used | 30 minutes before the stated departure | How early a resident may scan out on an approved permission. |

Sign-in uses the enrolment number (resident) or a hall-issued username (staff), and a password. Residents may self-onboard; the selected block and room are kept and the account is active for sign-in immediately. Staff accounts are office-created only. There is no parent or guardian login.

## How a value is kept and how it is shown

Each field below names what is kept, whether it is required, and where the value comes from. "Required" means the record is not valid without it. Some fields become required at a later step. They are empty only because that step has not happened yet.

People always see India time and a 12-hour clock. A stored instant of `2026-09-18T13:30:00Z` is shown as 18 September 2026, 7:00 PM. A single-digit hour is not padded. Minutes are always two digits. Midnight is 12:00 AM. Noon is 12:00 PM.

| What is kept | Kept as | Shown to people as |
|---|---|---|
| Identifier | A system-chosen id. People do not invent ids. | The name of the record, not the id. |
| Text | The words the person typed, unchanged. | Those words. |
| Choice | One of a fixed set named in the field. | That choice, in the words this document uses. |
| Whole number | A whole number inside the range named in the field. | That number. |
| Yes or no | Yes or no. | Yes or no. |
| Date | `YYYY-MM-DD`. A hall calendar date, not a clock time. 18 September 2026 is kept as `2026-09-18`. | Day, full month name, year. `2026-09-18` is shown as 18 September 2026. The day is two digits, so the 5th is 05 September 2026. |
| Instant | Universal time, `YYYY-MM-DDTHH:MM:SSZ`. If someone sends a time with an offset, it is converted to this form before it is kept, and this form is what comes back. | India time, 12-hour clock, with the date when the date matters. |
| Time of day | `HH:MM` from 00:00 through 23:59, hall local, with no date. A time such as 24:30 is refused. This form is unambiguous in storage. | 12-hour clock with AM or PM. `06:30` is shown as 6:30 AM. `18:30` is shown as 6:30 PM. The hall enters the 12-hour form. |
| Month and day | `MM-DD`, with no year. 1 April is `04-01`. 1 October is `10-01`. | Day and month name, such as 01 April. |
| Phone | Country code included, `+` then digits, no spaces. India is `+91`, for example `+919876543210`. A number without a country code is refused. | The same value. |
| Protected value | A one-way protection of a secret. The secret itself is never kept and never written to the audit log. | Nothing. The secret is never shown back. |

A password chosen on self-onboard, changed by the account, or set by the provost is at least 10 characters and includes an uppercase letter, a lowercase letter, a number, and a symbol. It is kept as an Argon2id protected value. Argon2id is the password form OWASP recommends for a new system. It is built so that guessing many passwords is slow and needs a large amount of memory, which makes a stolen file of passwords harder to attack than older forms. bcrypt and scrypt remain acceptable. They are not stronger than Argon2id. The password the person typed is never stored.

Other writing rules:

- A record that points at another record may point only at one that exists. A room belongs to a real block. A resident belongs to a real room. A permission belongs to a real resident.
- Outings, permissions, guest stays, guardian messages, and the audit log are never deleted. They change state, or, for the audit log, they are only added. A block, room, or destination that the hall retires is marked inactive, so older records can still show its name.
- The time a record was last changed is set whenever it changes.
- Usernames and enrolment numbers ignore capitals. `24-gllb-118` and `24-GLLB-118` are the same person. The spelling the hall typed is the spelling that is shown.
- The hall pass text is `bsj:v1:` followed by a long random code. That code is not the enrolment number and not a web address. It is long enough that it cannot be guessed.
- Anything a person types is saved as the value of a field. It is never used to change the shape of the records.
- A resident's presence is inside or outside the hall. It is not whether she is signed in to the app. It is remembered on the resident so the register can count who is inside without opening every outing. It changes at the same moment as the outing. She is outside exactly when she has an outing that is currently outside. Otherwise she is inside. A new resident is inside.

## How the records connect

- A person has one role. A resident has a resident profile and no staff profile. A staff account has a staff profile and no resident profile.
- A block contains rooms. A resident is assigned to one room. The room's block is that resident's block.
- A resident requests permissions. A permission can authorise one outing when the resident actually leaves.
- An ordinary outing may name a destination from the hall's list.
- A resident hosts guest stays. A guest stay keeps decision rows for a roommate and for the hall office. The hall-office row uses `role` `provost` as the slot.
- An outing can produce at most one late notice and one return notice.
- A signed-in phone keeps one session record for that sign-in.
- Actions people take are written to the audit log.

## Hall settings

There is one settings record for the hall.

Ordinary outing hours are the window in which an ordinary outing may start and in which its expected return must fall. The window has a start and an end, and both clocks are included. Summer and winter each have their own settings columns so the hall can split them later. For now both seasons use the same posted notice window: **6:00 AM to 6:30 PM**. There is no separate limit on how many hours an ordinary outing may last. If the resident needs to be out after the end of the window, she asks for late-night permission. If she needs to stay away overnight, she asks for home going. The printed “night stay a day in advance” rule is the guest-stay lead (`guest_min_lead_days`), not home going.

The season is a date. Summer starts on 1 April and winter starts on 1 October. AMU University Health Services uses that split for its own seasonal hours. The hall's outing SOP names summer and winter and does not name the dates, so this record uses the university's published split. A hall date from 1 April through 30 September uses the summer window. A hall date from 1 October through 31 March uses the winter window. Until the hall publishes a different split, both windows are 6:00 AM to 6:30 PM. The provost can correct a clock time or a start date. The correction does not rewrite an outing that is already open.

| Detail | Kept as | Required | Where it comes from | Rule |
|---|---|---|---|---|
| id | Identifier | Yes | System | Always `hall`. There is only one. |
| hall_name | Text | Yes | Set with the record | Begum Sultan Jahan Hall. |
| university_name | Text | Yes | Set with the record | Aligarh Muslim University. |
| timezone | Text | Yes | Set with the record | `Asia/Kolkata`. |
| grace_minutes | Whole number | Yes | The hall confirmed 30. The provost can change it later. | Minutes after the expected return before a guardian can be told. Taken when the outing is created. A later change does not rewrite an outing already open. Whole minutes from 0 to 180. |
| summer_outing_start | Time of day | Yes | Posted hall rules (one window for now) | Shown as 6:00 AM. Kept as `06:00`. |
| summer_outing_end | Time of day | Yes | Posted hall rules (one window for now) | Shown as 6:30 PM. Kept as `18:30`. The end is after the start. |
| winter_outing_start | Time of day | Yes | Same as summer until the hall splits seasons again | Shown as 6:00 AM. Kept as `06:00`. |
| winter_outing_end | Time of day | Yes | Same as summer until the hall splits seasons again | Shown as 6:30 PM. Kept as `18:30`. The end is after the start. |
| summer_season_start | Month and day | Yes | AMU University Health Services | 1 April. Kept as `04-01`. Summer runs from this day through the day before winter starts. |
| winter_season_start | Month and day | Yes | AMU University Health Services | 1 October. Kept as `10-01`. Winter runs from this day through the day before summer starts, across the new year. |
| permission_lead_minutes | Whole number | Yes | Still open. Default 30. | Minutes before a permission's start when a resident may leave. Whole minutes from 0 to 180. |
| guest_max_inclusive_days | Whole number | Yes | The hall confirmed 7. | Longest guest stay, counting the first and last day. Whole days from 1 to 30. |
| guest_min_lead_days | Whole number | Yes | The hall confirmed 1. | How many hall days must pass before a guest stay may start. Whole days from 0 to 14. Today cannot be the start date. |
| scan_duplicate_window_seconds | Whole number | Yes | Still open. Default 45. | How long a second scan of the same resident is ignored. Whole seconds from 0 to 600. |
| late_sms_template | Text | Yes | The message below | Late guardian SMS template. Stored on this settings row; read and updated only through GET/PATCH `/api/v1/admin/notifications` (not hall settings). |
| return_sms_template | Text | Yes | The message below | Return guardian SMS template. Stored on this settings row; read and updated only through GET/PATCH `/api/v1/admin/notifications` (not hall settings). |
| academic_year_start | Month and day | Yes | Default 1 July (`07-01`) | Opens the academic year on the hall calendar. The year runs from the latest such day through the day before the next one. 29 February is refused, because the day has to exist every year. Read and updated only through GET/PATCH `/api/v1/admin/notifications`. |
| third_late_sms_template | Text | Yes | The message below | Guardian SMS when a resident's late notices in the academic year first reach three. Same notifications route. |
| permission_approved_sms_template | Text | Yes | The message below | Guardian SMS when a late-night or home-going permission is approved. Same notifications route. |
| guest_digest_sms_template | Text | Yes | The message below | Office SMS listing guest stays that became approved. Same notifications route. |
| office_sms_phones | Text | Yes | Empty until the provost sets them | One E.164 number per line, at most eight. Empty means the guest digest sends nothing. The notifications response is a list. |
| guest_digest_hour | Whole number | Yes | Default 20 | Hall-local hour, 0 through 23, when a later job should call the digest. The digest route itself does not check the hour. |
| updated_at | Instant | Yes | System, whenever these settings change | Shown in the 12-hour form. Updated when either hall settings or notification templates change. |

Late message:

> {resident_name} ({room}) was expected to return to {hall_name} by {expected_return_local} and has not yet returned. Please contact the Hall Office if you need to speak to the duty warden.

Return message:

> {resident_name} ({room}) has returned to {hall_name} at {returned_at_local}. Thank you.

The time blanks are filled in the 12-hour form, for example 7:00 PM. A date in those blanks is the day, the month name, and the year, for example 18 September 2026, 7:00 PM. `{room}` is the room label, such as `B-204`.

Third-late message:

> {resident_name} ({room}) has been late returning to {hall_name} {late_count} times since {academic_year}. Please contact the Hall Office.

`{late_count}` is how many late notices she has in this academic year, including the one just recorded. `{academic_year}` is the day that year opened, such as 1 July 2026.

Permission message:

> {resident_name} ({room}) has an approved {permission_type} from {hall_name}. Leave {leave_local}. Return {return_local}.

`{permission_type}` is `late night` or `home going`. Leave and return use the same 12-hour form as the other messages.

Guest digest:

> {hall_name} guest approvals {hall_date} ({count}): {lines}

`{count}` is how many stays are in the digest. `{lines}` is one line per stay: guest name, host name, room, and the stay dates. The filled digest is at most 480 characters. When the lines do not fit, the text keeps the earliest lines and ends with `+N more in app`.

## Places

### Blocks

The hall page names five places and how many rooms each has. The records start as this inventory. The page gives Block-A, Block-B, Block-C, and Block-D a letter. It gives Utility no letter, so the code is the published name. A, B, C, and D have four floors. The page does not say how many floors Utility has.

| Code | Name | Floors | Rooms | Beds in each room |
|---|---|---|---|---|
| A | Block-A | 4 | 50 | 2 |
| B | Block-B | 4 | 58 | 2 |
| C | Block-C | 4 | 42 | 2 |
| D | Block-D | 4 | 40 | 2 |
| Utility | Utility | Not on the page | 16 | 2 |

That is 206 rooms and 412 beds. The session 2025–26 roll of 506 resident students is a separate figure on the same page. This inventory does not grow to 506 rooms.

| Detail | Kept as | Required | Where it comes from | Rule |
|---|---|---|---|---|
| id | Identifier | Yes | System | Identifies this block. |
| code | Text | Yes | The hall page, then the provost if the hall renames it | Short code used in room labels. No two blocks share a code. |
| name | Text | Yes | The hall page, then the provost if the hall renames it | Such as `Block-A` or `Utility`. |
| floors | Whole number | Yes for A, B, C, and D. Empty for Utility until the hall publishes it. | The hall page | A, B, C, and D start at 4. |
| room_count | Whole number | Yes | The hall page, then the provost if the published inventory changes | How many rooms this block has. Starts at the counts in the table above. The rooms on file for this block must match this number once the inventory is entered. |
| rooms_on_file | Whole number (API only) | Yes on `GET/POST/PATCH` block responses | Count of `rooms` rows for this block | Not stored. Utility starts at 0 while `room_count` is 16. Resident blocks A–D are seeded so this equals `room_count`. The office list shows doors on file, not only the published count. |
| beds_per_room | Whole number | Yes | The hall page, "Capacity of Room: 02" | Starts at 2. |
| is_active | Yes or no | Yes | Provost | Yes while the hall uses this block. No when it is retired. HTTP `status` is `active` or `inactive`. |

### Rooms

The hall page publishes how many rooms each block has, but not the painted door numbers. For resident blocks A, B, C, and D the service seeds door numbers `1` through that block's published room count (labels such as `A-1` and `B-58`) so self-onboard can offer real room rows. Utility keeps no rooms until the provost enters them. The provost may still add, rename, or retire rooms; a door number is kept as written, so a leading zero is not lost.

| Detail | Kept as | Required | Where it comes from | Rule |
|---|---|---|---|---|
| id | Identifier | Yes | System | Identifies this room. |
| block_id | Identifier | Yes | The block the provost is adding the room to | The block this room belongs to. |
| number | Text | Yes | Seeded as `1` through the published count for A–D; otherwise the provost, from the door | Such as `1`, `58`, `204`, or `087`. |
| label | Text | Yes | System, from the block code, a hyphen, and the number | Such as `B-204` or `Utility-12`. No two rooms share a label. |
| bed_count | Whole number | Yes | Copied from the block's beds per room when the room is created | How many residents this room can hold. Starts at 2. |
| is_active | Yes or no | Yes | Provost | Yes while the room can be assigned. No when it is retired. HTTP `status` is `active` or `inactive`. |

A block cannot contain the same room number twice. Every active resident points at an active room; the room's block is the resident's block. The number of active residents assigned to a room, including a suspended resident who has not been moved, cannot be more than that room's bed count. Changing rooms updates the resident and writes an audit log entry. Past outings keep the place and the resident. They do not keep a copy of the old room. The register shows the room the resident has now.

### Destinations

The list behind the ordinary-outing choices. The screen shows the active named places in alphabetical order, ignoring capitals, and always shows the free-text choice last. Nothing is stored to force a custom order.

| Detail | Kept as | Required | Where it comes from | Rule |
|---|---|---|---|---|
| id | Identifier | Yes | System | Identifies this destination. |
| name | Text | Yes | Provost. The first list is below. | Unique. Named places are compared in alphabetical order for display, ignoring capitals. The free-text choice is shown last. |
| is_other | Yes or no | Yes | Provost | Yes for the single free-text choice. No for a named place. HTTP `source` is `custom` or `preset`. |
| is_active | Yes or no | Yes | Provost | Yes while it can be chosen. No when it is retired. HTTP `status` is `active` or `inactive`. |

The first list is created with the records. The provost can add, rename, or retire entries afterwards. Shown A to Z, with the free-text choice last, the first list reads:

| Name | Free text |
|---|---|
| J.N. Medical College | No |
| Maulana Azad Library | No |
| Shamshad Market | No |
| Women's College | No |
| Other | Yes |

At most one active destination is the free-text choice.

## Accounts

### People

| Detail | Kept as | Required | Where it comes from | Rule |
|---|---|---|---|---|
| id | Identifier | Yes | System | Identifies this person. |
| role | Choice | Yes | Provost for staff. System sets resident on self-onboard. | One of resident, gate, warden, provost. What the person may do comes from this role. The table is under Who can do what. |
| username | Text | Yes | Provost for staff. Self-onboard uses the enrolment number. | Unique, ignoring capitals. |
| full_name | Text | Yes | Provost for staff, or the resident on self-onboard | The name people see. Fixed after create; the office cannot change it. |
| password_hash | Protected value | Yes | System, from the password she chooses on self-onboard, or the temporary password the provost sets for a staff account, using Argon2id | Never the password itself. |
| password_changed_at | Instant | Yes | System, when the account is created and when the password changes or is reset | When the password last changed. Not used to judge access tokens. |
| token_version | Integer | Yes | System. Starts at 0. Increases by one when the password changes or is reset, and when the account is suspended | An access token whose `ver` claim does not match this value is refused. |
| status | Choice | Yes | Self-onboarded residents and staff start **active**. The provost may suspend or reinstate. | Active or suspended. |
| created_at | Instant | Yes | System | When the account was created. |
| updated_at | Instant | Yes | System | When the account last changed. |
| last_login_at | Instant | Empty until the first sign-in | System, at each successful sign-in | When this person last signed in. |

A suspended person cannot sign in and cannot start a new exit. Suspension changes account access, not physical presence: it does not close an open outing, fabricate a return, or mark her inside. If she is already outside, she stays on the register's outside and late lists and counts, and gate staff may record her return. The account stays suspended until reinstatement.

### Residents

A resident profile exists only for a person whose role is resident. It uses that person's id. The enrolment number is the same as the username. Enrolment uniqueness is hall-wide (ignoring capitals).

The guardian is the parent or other guardian the hall can reach. Both the name and the phone are required. On self-onboard the resident types them. The provost can correct them later.

The resident's own phone is separate from the guardian phone. Self-onboard requires it. The resident supplies it on self-onboard. It uses the same country-code form as the guardian phone. Late and return messages still go only to the guardian phone.

| Detail | Kept as | Required | Where it comes from | Rule |
|---|---|---|---|---|
| user_id | Identifier | Yes | The person's id | One profile for that person. |
| enrolment_number | Text | Yes | Self-onboard, or provost on create. Same value as the username. | Unique, ignoring capitals. Shown on the warden record, for example `24-GLLB-118`. Fixed after create; the office cannot change it. |
| course | Text | Empty if not entered | Self-onboard (optional) or provost on create | For example `B.A. LL.B. (Hons.)`. Fixed after create; the office cannot change it. |
| room_id | Identifier | Yes for an active resident. | Resident on self-onboard, or provost | The room the resident lives in. It must be active; its block is the resident's block. The provost may move her later. |
| phone | Phone | Yes on self-onboard. | Self-onboard | The resident's own number. Country code required. Not used for guardian late or return messages. The provost may correct or clear it later. |
| guardian_name | Text | Yes | Self-onboard | The person the hall contacts about this resident. The provost may correct it later. |
| guardian_phone | Phone | Yes | Self-onboard | Country code required. Late and return messages go to this number. The provost may correct it later. |
| qr_token | Text | Yes when active. | System, when the account is created active on self-onboard, and again when a warden or the provost issues a new hall pass | The hall-pass code. Unique. |
| presence | Choice | Yes | System. Starts as inside. Changes when a gate scan records an exit or a return. | Inside or outside. This is presence in the hall, not sign-in. |
| identity_document_kind | Choice | Empty until a document is stored | The resident on signup, or a warden or the provost for a resident who has none on file | `aadhaar`, `student_id`, or `passport`. Empty means no document. |
| identity_document_note | Text | Empty if she writes nothing | The same upload | At most 200 characters. A blank note is stored as empty. |
| identity_document_original_name | Text | Empty until a document is stored | The file name she sent, with any path removed | Display only. At most 255 characters. |
| identity_document_content_type | Choice | Empty until a document is stored | The file header, not the client's content type | `image/jpeg`, `image/png`, or `application/pdf`. |
| identity_document_uploaded_at | Instant | Empty until a document is stored | System, at the upload | When this file was stored. A replacement overwrites it. |
| identity_document_uploaded_by | Identifier | Empty until a document is stored | The resident, or the warden or provost who uploaded for her | The user id. |
| created_at | Instant | Yes | System | When the profile was created. |
| updated_at | Instant | Yes | System | When it last changed. |

The hall pass code stays the same from outing to outing. It changes only when a warden or the provost issues a new one. The resident phone returns that code on her hall pass only while the window of an outing she can use is open. A warden or the provost does that on the resident's record, for example after a lost phone or because someone else has seen the code. They do not type the new code. The system makes a new random code, puts it in place of the old one at that moment, and writes an audit log entry. The old code stops working immediately. The resident's phone shows the new code the next time it loads the pass.

An identity document is required before a resident uses the hall phone, including a resident who was already on file when the column arrived and a resident with no document until one is uploaded for her. The metadata on the resident row is what lists read. The bytes live in their own table and are not joined into a list. A replacement writes the metadata and the bytes again. Deleting her account removes both.

### Resident identity documents

One row per resident, and only while a file is stored.

| Detail | Kept as | Required | Where it comes from | Rule |
|---|---|---|---|---|
| resident_user_id | Identifier | Yes | The resident | The resident's user id. One file. |
| content | File bytes | Yes | The upload | JPEG, PNG, or PDF. From 1 byte through 2 MiB (2097152). |
| size_bytes | Whole number | Yes | System, the length of `content` | Must equal that length. |

### Staff

A staff profile exists only for gate, warden, or provost. The role on the person is what limits the account. Gate staff scan. A warden or the provost approves or rejects late-night, home going, and guest stays, and keeps the hall's records. Hall settings and notification templates stay with the provost. The job title is the name of the post, such as Gatekeeper, Resident warden, Non-resident warden, or Provost. It does not grant extra actions.

| Detail | Kept as | Required | Where it comes from | Rule |
|---|---|---|---|---|
| user_id | Identifier | Yes | The person's id | One profile for that person. |
| job_title | Text | Yes | Provost | The name of the post. |
| notifications_read_at | Instant | No | System | Her mark-all instant: every event at or before it is read for her. Empty until her first mark-all, and then her account's created_at stands in, so a new staff member does not inherit the hall's past as unread. Staff who had never marked their inbox were set to the moment the change reached the hall. It only moves forward. |

A warden's or the provost's inbox is not stored as rows. It is read from the records that already exist: a permission or guest stay being requested (its created_at) and an outing passing grace while she was still out (its grace_ends_at). Each event carries what has happened since: a request's outcome (approved, declined, or cancelled), when, and by whom; a late outing's return and the gate staff who recorded it. An event is unread for a staff member when it is after her mark-all instant and she has not marked it read on its own. Marking all read moves notifications_read_at to now, or to the instant she names, and changes nothing else. The inbox lists the last 90 days. It is a view, never the history: the permissions, guest stays, outings, and audit log are the permanent record.

### Staff notification reads

One row when a warden or the provost marks one inbox event read on its own.

| Detail | Kept as | Required | Where it comes from | Rule |
|---|---|---|---|---|
| user_id | Identifier | Yes | The staff member | Whose read this is. |
| notification_id | Text | Yes | The event | `<kind>:<record_id>`, such as `permission_requested:<permission id>`. One row per staff member and event. |
| read_at | Instant | Yes | System | When she marked it read. |

### Push tokens

One row per phone that asked for push. Any signed-in account may register its phone.

| Detail | Kept as | Required | Where it comes from | Rule |
|---|---|---|---|---|
| token | Text | Yes | The phone (Expo) | An Expo push token, `ExponentPushToken[...]` or `ExpoPushToken[...]`, at most 200 characters. Unique. When another account registers the same token, the row moves to that account. |
| user_id | Identifier | Yes | The signed-in account | Who the phone belongs to now. |
| platform | Choice | Yes | The phone | ios or android. |
| created_at | Instant | Yes | System | First registration. |
| updated_at | Instant | Yes | System | Last registration. |

The row is deleted when she signs out on that phone, or when Expo reports the token `DeviceNotRegistered`. Push is sent to wardens on a new permission request, and to wardens and the provost on a new guest-stay request and a resident becoming late; and to a resident when her permission or guest stay is decided and when she becomes late. A late push goes once per outing, with no quiet hours or batching. The badge is the recipient's unread count. Push is best effort: it is sent after the record is saved, and a failure is logged, never shown to the caller. The server sends no "outing window ending" reminder; the phone schedules that locally from the outing's expected_return_at and grace_ends_at.

### Signed-in session

This record is what lets a phone stay signed in. The person signs in with a username and password. The password is not kept on the phone. The phone is given a short pass that lasts 15 minutes, and that short pass is not stored. The short pass carries the account's `token_version`; a reset, password change, or suspension raises that version so an older pass is refused even while it has not expired. This record keeps a protected form of a longer session secret so the phone can get a new short pass without asking for the password again. The session lasts 30 days. It stops being usable when the person signs out, when a password is changed or reset, or when the account is suspended. Those two durations are part of the agreement in the API document.

| Detail | Kept as | Required | Where it comes from | Rule |
|---|---|---|---|---|
| id | Identifier | Yes | System | Identifies this sign-in. |
| user_id | Identifier | Yes | The person who signed in | The person. |
| token_hash | Protected value | Yes | System, from the session secret | The secret itself is not stored. No two rows share this value. |
| expires_at | Instant | Yes | System, 30 days after sign-in | When this sign-in stops being usable. |
| revoked_at | Instant | Empty while the sign-in is still usable | System, when the person signs out, a password changes, a password is reset, or the account is suspended | Set at that moment. |
| created_at | Instant | Yes | System | When it was created. |

## Permissions

A permission is a decision by a warden or the provost. It is not itself the moment of leaving. The leaving is an outing.

| Detail | Kept as | Required | Where it comes from | Rule |
|---|---|---|---|---|
| id | Identifier | Yes | System | Identifies this permission. |
| resident_id | Identifier | Yes | The signed-in resident | The resident who asked. |
| type | Choice | Yes | The form the resident chose | Late-night, or home going. HTTP name is `permission_type`. |
| status | Choice | Yes | System, as the lifecycle moves | See the lifecycle below. |
| short_place | Text | Yes | The resident types it on the permission form | The short place the warden's card shows, such as Women's College or Lucknow. It is not chosen from the ordinary destination list. |
| destination_detail | Text | Empty for home going. For late-night it may be empty. | The resident types it on the late-night form | A further detail, such as Seminar Hall. |
| address | Text | Yes for home going. Empty for late-night. | The resident types it on the home-going form | The home address. It must not be blank for home going. |
| reason | Text | Yes | The resident types it | Both forms require it. |
| departure_at | Instant | Yes | The resident sets it | When she plans to leave. Must not be in the past when she submits (a few minutes of clock skew are allowed). There is no maximum how far ahead it may be. Late-night is a clock. Home going is a hall date, stored as the start of that day, or the current time when that day is today. |
| expected_return_at | Instant | Yes | The resident sets it | Must be later than the departure. Late-night is a clock. Home going is a hall date, stored as the end of that day. |
| decided_by | Identifier | Empty while waiting, empty when a waiting permission expires unused, and empty if the resident cancels before a decision | The warden or provost who approves or rejects | Required once that decision is recorded, including when an approved permission later expires unused. |
| decided_at | Instant | Empty in the same cases as decided_by | System, at the decision | Required once the decision is recorded. |
| decision_note | Text | Empty if they write nothing | The warden or provost may type it when deciding | Optional. |
| created_at | Instant | Yes | System, when the resident asks | When the request was made. |
| updated_at | Instant | Yes | System | When it last changed. |

The short place lets the warden's card read "Home going · Lucknow" without opening the street address. The home-going form asks for the city, the home address, the reason, the leave date, and the return date. She does not set a clock. The late-night form asks for the short place, the reason, the departure, and the return. A late-night return is the same hall day as the departure. The only later instant is 12:00 AM on the next hall day. While a permission is pending, she may replace those details. It stays pending. Once it is approved, she can no longer change it.

### Permission lifecycle

- Waiting: a warden or the provost has not decided.
- Approved: the resident may leave during the use window. No outing has been opened from it yet.
- In use: an outing was opened from this permission and the resident has not returned.
- Completed: that outing was returned.
- Rejected, cancelled, and expired: finished. They do not start again.

From waiting, a warden or the provost can reject it, or the resident can cancel it. From approved, the resident can cancel it before leaving. An approved permission whose expected return has passed, and which the resident never used, becomes expired. A waiting late-night permission, or a waiting home-going that spans more than one hall day, expires when its departure is past the same few minutes of clock skew allowed on submit, with no decider. A waiting same-day home-going expires at the end of that hall day (its expected return), so staff can still decide it during the day. That check runs on write paths (plan, submit, cancel, decision, gate scan), on the staff permission queue list (`GET /api/v1/permissions`), and on the explicit expire-passed posts (`POST /api/v1/me/expire-passed` for the resident's own plans and permissions; `POST /api/v1/permissions/expire-passed` for staff across the hall). Other GET routes do not write expiry. When a decision finds the row already expired, the expiry is committed before the 409 so the queue no longer shows it. Guardian-message sends also consider expiry. Once expired it no longer counts as waiting or approved, and the gate cannot open an outing from it.

The use window runs from the departure minus the early-leave setting, through the expected return. The gate can open an outing from the permission only inside that window.

A resident may hold more than one permission. She may also plan several future ordinary outings, including more than one return on the same hall day. She cannot plan another while one ordinary outing is inside its show window (30 minutes before its start until that outing ends, including while she is outside on it). She may not be outside on two outings, and she may not have two planned or outside outings that end at the same instant. Planning or scanning resolves that, under Outings.

## Resident notifications

A row is written when the provost approves or rejects her permission or guest stay, when each current roommate is asked to decide a guest stay, when that roommate decides (one row for the host and one lasting row for her), and once per outing when it passes grace while she is out (written by the read-time late check, the same one that records the guardian late notice). The late row is also the marker that the late push went out. The resident reads her own rows from the last 90 days, newest first, a page at a time. Each row shows the outcome: the decision and who made it, or for a late row, her return and the gate staff who recorded it. A roommate request stays until she decides or the stay is no longer pending. Opening the list does not mark anything read. She marks one row read, or every unread row up to an instant.

| Detail | Kept as | Required | Where it comes from | Rule |
|---|---|---|---|---|
| id | Identifier | Yes | System | Identifies this notice. |
| resident_id | Identifier | Yes | The person the notice is for | The resident who reads this row. |
| kind | Choice | Yes | System | permission_decided, guest_stay_decided, resident_late, guest_stay_roommate_requested, guest_stay_roommate_decided, or guest_stay_roommate_recorded. |
| record_id | Identifier | Yes | The permission, guest stay, or outing | The record the notice is about. |
| actor_user_id | Identifier | Empty except on guest_stay_roommate_decided | The roommate who decided | Empty on every other kind. With resident_id, this lets two roommates each be asked about one stay, and lets the host hear from each of them. |
| decision | Choice | For a decision | The person who decided | Approved or rejected. Empty on a late row and on a roommate request. |
| created_at | Instant | Yes | System | When the notice was written, or the outing's grace_ends_at for a late row. |
| read_at | Instant | Empty until she reads it | System | Set when she marks that row, or all rows up to an instant, read. |

## Outings

Ordinary, late-night, and home going are kept as one outing record. The outing type says which it is. The gate, the register, lateness, and the message to the guardian all follow that one record. A resident may have several planned ordinary outings, including a morning return and an afternoon return on the same hall day. She has at most one outing that is outside, and at most one planned or outside outing for a given expected return.

An exit is not a finished fact until it has a time and the staff member who recorded it. A return is not a finished fact until it has a time and the staff member who recorded it. Those fields are empty only before that step. A planned ordinary outing is the only outing that exists before an exit.

| Detail | Kept as | Required | Where it comes from | Rule |
|---|---|---|---|---|
| id | Identifier | Yes | System | Identifies this outing. |
| resident_id | Identifier | Yes | The resident | The resident. |
| permission_id | Identifier | Empty for an ordinary outing. Yes for late-night and home going. | The approved permission the scan uses | The permission's stored `type` must match the outing's stored `type`. HTTP names are `permission_type` and `outing_type`. |
| type | Choice | Yes | Ordinary, from the resident's plan. Late-night or home going, from the permission. | Ordinary, late-night, or home going. HTTP name is `outing_type`. |
| status | Choice | Yes | System | Planned, outside, returned, or cancelled. |
| destination_id | Identifier | Empty when the place is not from the list | The list entry the resident chose | For an ordinary outing chosen from the list. Empty for Other, and empty for a permission outing. |
| place | Text | Yes | The list name, the words the resident typed for Other, or the permission's short place | The place as it should be remembered. Renaming the list later does not change this. |
| starts_at | Instant | Empty for a permission outing and for an ordinary outing saved before this column. Yes for a new ordinary plan. | The resident, before she leaves | When she said she would leave. Same hall day as the expected return, inside that day's ordinary hours. |
| expected_return_at | Instant | Yes | The resident, before she leaves | When she said she would be back. |
| hall_date | Date | Yes | System, from the expected return | The hall day of that return, in Asia/Kolkata. Several planned outings may share this day. The gate uses it so a later day's plan is not taken today. |
| grace_ends_at | Instant | Yes | System, from the expected return plus the grace minutes in force when the outing was created | A later change to grace does not rewrite this. |
| exited_at | Instant | Yes from the moment she has left. Empty only while an ordinary outing is still planned. | The gate scan that records the exit | A permission outing is created already outside, so this is set at creation. |
| exit_recorded_by | Identifier | Yes whenever exited_at is set. Empty only while exited_at is empty. | The signed-in gate, warden, or provost who scanned | The staff member who recorded the exit. |
| returned_at | Instant | Yes from the moment she has returned. Empty before that. | The gate scan that records the return | At or after the exit. |
| return_recorded_by | Identifier | Yes whenever returned_at is set. Empty only while returned_at is empty. | The signed-in gate, warden, or provost who scanned | The staff member who recorded the return. |
| created_at | Instant | Yes | System | When the outing was created. |
| updated_at | Instant | Yes | System | When it last changed. |
| cancelled_at | Instant | Yes when the status is cancelled. Empty otherwise. | System, when the resident cancels a plan, or when a planned ordinary outing passes its expected return unused | A cancelled outing has no exit and no return. |

The status and the times agree:

- Planned: no exit, no return, and not cancelled. Only an ordinary outing can be planned.
- Outside: exit time and exit staff member recorded, no return, and not cancelled.
- Returned: exit and return each have a time and a staff member, the return is at or after the exit, and the outing is not cancelled.
- Cancelled: cancelled time set, and no exit or return.

A resident has at most one outing that is outside, and at most one planned or outside outing for one expected return.

### Ordinary outing

Created when the resident confirms a destination, a start, and an expected return. Other future plans may already exist, including another return on that same hall day, as long as none of them is inside its show window. Planning does not change whether she is inside or outside. This is the step before the gate. The scan cannot invent the destination, the start, or the expected return. No warden approval.

The start and the expected return must both be in the future at the moment she confirms them, the return after the start, and both on the same hall day. Each must fall after that day's ordinary-hours start and at or before that day's ordinary-hours end. The season is the one that contains that hall date. If either time would be outside that window, the plan is refused and she asks for late-night permission or home going instead. If one ordinary outing is already inside its show window, the plan is refused. The show window opens 30 minutes before `starts_at`. A plan made inside that lead is open as soon as it exists. A planned outing's window ends at the expected return. An outside ordinary outing's window stays open until the return scan. If she already has a planned or outside outing ending at that same instant, the plan is refused. After that outing is cancelled or returned, she may plan that instant again.

The outing stays planned until the gate scans the hall pass. She may change or cancel one planned outing by choosing it, until that outing's show window opens. Once the window is open, or she is outside on it, she cannot change or cancel it here. Her other plans stay planned, and she can still change one whose window is shut. Changing a plan stores the new destination, start, and expected return, and recalculates grace from that return. If the expected return passes and she has not been scanned out, the system cancels that plan only, and writes an audit log entry with no staff member.

### Leaving on a permission

Approving a permission does not create an outing. A home-going permission for next week must not block an ordinary outing today.

One rule, "the outing she can use now", decides both the gate scan and the hall pass on her phone. It looks at three kinds of outing:

| Kind | Window |
|---|---|
| Ordinary plan | 30 minutes before `starts_at`, until `expected_return_at`. A plan stored without `starts_at` (older rows) is open for its hall day. |
| Late-night or home-going permission (approved) | `permission_lead_minutes` before `departure_at`, until `expected_return_at`. |
| An outing she is already outside on, of any type | From the exit scan until the return scan, even after the permission window ended. |

When the resident is inside and the gate scans the pass:

1. If this resident was just scanned inside the ignore window, refuse. Do not undo the last movement.
2. Find the outing she can use now. If several are open, a permission wins over an ordinary plan, then the earlier window wins. The policy is one ranking in `backend/app/residents/outings/usable.py`. The losing ordinary plan stays planned, and she sees the permission on her hall pass.
3. An ordinary plan is used only inside today's ordinary-hours window. Record the exit on that outing, with the time and the staff member.
4. A permission opens an outing already outside: link the permission, copy its short place onto the outing, record the exit time and the staff member, mark the permission in use, and mark the resident outside.
5. If none is open, refuse. `outing_not_yet_open` (an ordinary plan, too early) and `permission_not_yet_valid` (a permission, too early) say one is coming. `outside_ordinary_hours` says only an ordinary plan is open and the hall is outside ordinary hours. `no_outing_planned` says she has none.

One permission covers the whole trip. A resident who leaves in ordinary hours and comes back late asks for a permission for the whole trip, and leaves on it. The late rule is the same for every type: after the grace that follows the expected return, she is late, the guardian is messaged, and the return scan notes it.

Approving a permission is refused when it overlaps another approved or in-use permission of the same resident (`permission_overlap`). A permission that starts when another ends is allowed. A planned ordinary outing in the same hours is not touched: it stays planned, and the permission wins.

If she meant a later trip today, or a different outing, she cancels the plan the gate would use and shows the hall pass again. A scan while she is outside records the return on the outing she is already on. It does not start the next plan.

### Return

When the resident is outside, the ignore window has passed, and the gate scans the pass: mark the open outing returned, record the return time and the staff member who scanned, mark the resident inside, and if a permission is linked mark it completed.

The gate fills in nothing else.

### Late

A resident is late when her outing is outside and the current time is after grace. Late is worked out when someone looks. It is not stored as its own state.

The late list is that set. A row on the register reads inside, outside, or late.

## Guest stays

Guests are not accounts and have no hall pass.

| Detail | Kept as | Required | Where it comes from | Rule |
|---|---|---|---|---|
| id | Identifier | Yes | System | Identifies this stay. |
| host_resident_id | Identifier | Yes | The signed-in resident | The resident who applied. |
| guest_name | Text | Yes | The resident types it | The guest's name. |
| relation | Text | Yes | The resident types it | Such as Cousin. |
| guest_start_date | Date | Yes | The resident sets it | First day, included. Shown as 18 September 2026. |
| guest_end_date | Date | Yes | The resident sets it | Last day, included. On or after the start date. |
| reason | Text | Yes | The resident types it | Why the guest is coming. |
| status | Choice | Yes | System | Waiting, approved, rejected, cancelled, or departed. |
| payment_status | Choice | Yes | System starts it as unpaid. A warden or the provost marks it paid. | Unpaid or paid. |
| payment_marked_by | Identifier | Yes when paid. Empty when unpaid. | The warden or provost who marked it | Required together with the time when the stay is paid. |
| payment_marked_at | Instant | Yes when paid. Empty when unpaid. | System, when payment is marked | |
| payment_note | Text | Yes when paid. Empty when unpaid. | The warden or provost types it when marking paid | Off-system payment proof (transaction reference, who collected cash, screenshot mention, and similar). At most 500 characters. Cleared when marked unpaid. |
| payment_evidence_path | Text | Empty. | Left empty | The column remains. New evidence does not store a file path. |
| payment_evidence_original_name | Text | Empty when no file. | The original client filename, with path characters removed, at most 255 characters | Display only. Not the download name. |
| payment_evidence_content_type | Text | Empty when no file. | System, from the file header | `image/jpeg`, `image/png`, or `application/pdf`. |
| payment_evidence_uploaded_at | Instant | Empty when no file. | System, when the bytes are stored | |
| payment_evidence_uploaded_by | Identifier | Empty when no file. | The warden or provost who uploaded it | |
| guest_identity_kind | Choice | Empty until a document is stored | The host, on upload | `aadhaar`, `student_id`, or `passport`. Empty means no document. |
| guest_identity_note | Text | Empty if she writes nothing | The same upload | At most 200 characters. A blank note is stored as empty. |
| guest_identity_original_name | Text | Empty until a document is stored | The file name she sent, with any path removed | Display only. At most 255 characters. |
| guest_identity_content_type | Choice | Empty until a document is stored | The file header, not the client's content type | `image/jpeg`, `image/png`, or `application/pdf`. |
| guest_identity_uploaded_at | Instant | Empty until a document is stored | System, at the upload | When this file was stored. A replacement overwrites it. |
| guest_identity_uploaded_by | Identifier | Empty until a document is stored | The host | The user id. |
| decided_by | Identifier | Empty while waiting, empty if the resident cancels, and empty when a roommate rejects. Yes when a warden or the provost rejects, and yes when the stay becomes approved. | The warden or the provost who rejected, or whose yes completed approval | A waiting stay has no staff decision yet, even if a warden or the provost has already said yes and a roommate is still required. A resident edit is allowed only while waiting and before arrival, and it leaves this field empty. It does not remove decision rows. |
| decided_at | Instant | Empty in the same cases as decided_by. Yes when the provost rejects, and yes when the stay becomes approved. | System, at that moment | When a roommate's yes is the one that completes approval, this is that moment, and decided_by is still the provost. |
| decision_note | Text | Empty if the provost writes nothing, empty while waiting, and empty when a roommate rejects | The provost may type it | Stored on the stay when her no rejects it, or when approval completes. A roommate's note stays on her decision row. |
| arrived_at | Instant | Yes once arrival is recorded. Empty before that. | The gate scan, or the gate, warden, or provost recording the arrival | |
| arrived_recorded_by | Identifier | Yes whenever arrived_at is set | The staff member who recorded the arrival | |
| departed_at | Instant | Yes once departure is recorded. Empty before that. | The staff member's record of departure | At or after arrival. |
| departed_recorded_by | Identifier | Yes whenever departed_at is set | The staff member who recorded the departure | |
| created_at | Instant | Yes | System | When the resident applied. |
| updated_at | Instant | Yes | System | When it last changed. |

The length of the stay counts the start date and the end date. It must be at least 1 day and at most the hall's maximum. Before arrival, the start date must be at least the lead time after today's hall date. With the confirmed defaults, a new stay starts tomorrow or later, and the stay is at most 7 days. A resident edit uses the same lead time, because an edit is allowed only before arrival.

Applying creates a waiting stay before the guest identity document is stored. Roommates and staff are not told until that file is stored. A roommate decision, a hall-office decision, and gate arrival are refused until the blob exists. The host may replace the file while the stay is pending or approved and the guest has not arrived. A second upload does not tell anyone again. The host, a warden, or the provost can read the metadata and the file. A roommate and gate staff cannot.

The state and the times agree:

- Waiting: no staff decision and no departure. Arrival is usually empty. The resident may edit only when arrival is also empty. Decision rows may already exist.
- Rejected and cancelled: no arrival and no departure. Rejected by the provost names that provost. Rejected by a roommate leaves the staff decision empty. Cancelled by the resident has neither.
- Approved: a warden or the provost is recorded on the staff decision, and the guest has not departed. Arrival may still be empty, or already recorded.
- Departed: arrival and departure are both recorded, each with a staff member, and departure is at or after arrival. An approved stay keeps the warden or provost who approved it. An arrived stay that was still waiting may also depart (`pending` → `departed`) without a staff approval on the decision.

### Guest lifecycle

- From waiting, before arrival, the resident may edit name, relation, dates, and reason. The stay stays waiting and the staff decision stays empty. Decision rows already recorded stay.
- A roommate, a warden, or the provost may reject a waiting stay. That rejects it at once. A roommate's no leaves the staff decision empty. The hall office's no records the warden or provost who decided.
- The stay becomes approved only when every roommate required at that moment has approved and the hall office has approved, in either order. Until then it stays waiting, and the staff decision stays empty. When it becomes approved, decided_by is that warden or provost. A roommate who already decided still has her row after she moves; the roommates still required are whoever shares the room now. When no roommate is required, the hall-office yes approves the stay. When a required roommate leaves the room (offboard or a room move), or the host moves into a room where no roommate remains to ask, and the hall office has already said yes, the stay is re-checked and becomes approved. That auto-approval writes the same `guest_stay.approved` audit and host inbox notice as a staff approve.
- The resident may cancel while waiting. An approved stay cannot be edited. Before arrival the resident may still cancel it.
- After arrival the resident cannot edit the stay, whether it is waiting or approved, and cannot cancel it.
- Approved is the stay that can be in the hall. Arrival is a time on that stay, not a new state.
- Departure moves an arrived stay to departed when it is approved, or when it is still waiting but the guest has already arrived. Arrival itself stays approved-only.

Payment is a separate act by a warden or the provost. It can be marked before or after approval, and not after departure. Marking it unpaid again is allowed only before arrival. Marking it paid requires a payment note (off-system proof) and does not require a file. Marking it unpaid clears the payment staff member, the payment time, the payment note, and any optional payment evidence. Optional payment evidence (a JPEG, PNG, or PDF of at most 2 MiB) may be uploaded before or after marking paid, while the stay is still pending or approved and the guest has not arrived. The type is read from the file header. The bytes are stored as given in `guest_stay_payment_evidence`. Lists use the metadata columns on this stay and do not read the blob. Uploading evidence never marks the stay paid and is never required to mark paid. Clearing evidence leaves payment_status unchanged. Guest identity blobs and payment evidence blobs are deleted `GUEST_EVIDENCE_RETENTION_DAYS` days after a stay ends (`departed`, `rejected`, or `cancelled`), and when the host is offboarded or deletes her account. Stay metadata columns and audit rows stay. The internal late-notices schedule runs that purge.

### Guest stay decisions

One row for each roommate who approves or rejects a stay, and one hall-office row. The hall-office row stores `role` `provost`. That value is the slot, not the account role of the warden or provost who decided. The stay's own status stays on the guest stay. These rows are the lasting record of who said what. They are not edited and not deleted. A host edit does not clear them.

The stay becomes approved only when the rows show a yes from every roommate required at that moment and a yes in the hall-office slot. A no rejects the stay at once. Who is required is worked out then, not stored on the row.

| Detail | Kept as | Required | Where it comes from | Rule |
|---|---|---|---|---|
| id | Identifier | Yes | System | Identifies this decision. |
| guest_stay_id | Identifier | Yes | The stay | The guest stay this decision is about. |
| actor_user_id | Identifier | Yes | The roommate, or the warden or provost on the hall-office slot | The person who decided. |
| role | Choice | Yes | System, from the part she is playing | `roommate`, or `provost` for the hall-office slot. A warden's hall decision is stored as `provost`. |
| decision | Choice | Yes | That person | Approved or rejected. |
| note | Text | Empty if she writes nothing | The roommate, or the warden or provost, may type it | Optional. |
| decided_at | Instant | Yes | System, at the decision | When she decided. |

One person has at most one decision for one role on one stay. A second row for the same stay, person, and role is refused.

The required roommates are worked out when someone looks. They are the other residents assigned to the host's room now whose accounts are active. The host is not her own roommate. A suspended resident who has not been moved still occupies a bed, and she is left out of the roommate list. A room with no other active resident has no roommate to ask.

### Guest stay payment evidence

One row per stay. The blob is the receipt. The metadata columns on `guest_stays` say whether evidence is present, who uploaded it, and what type it is. A list does not join this table.

| Detail | Kept as | Required | Where it comes from | Rule |
|---|---|---|---|---|
| guest_stay_id | Identifier | Yes | The stay | Primary key. References that stay. |
| content | Blob | Yes | The uploaded file | Between 1 byte and 2 MiB. Not converted. |
| size_bytes | Number | Yes | System | Equal to the length of `content`. |

### Guest stay identity document

One row per stay. The blob is the guest's identity document. The metadata columns on `guest_stays` say whether it is present, what kind it is, who uploaded it, and what type it is. A list does not join this table.

| Detail | Kept as | Required | Where it comes from | Rule |
|---|---|---|---|---|
| guest_stay_id | Identifier | Yes | The stay | Primary key. References that stay. |
| content | Blob | Yes | The uploaded file | Between 1 byte and 2 MiB. Not converted. |
| size_bytes | Number | Yes | System | Equal to the length of `content`. |

Arrival is allowed only when the stay is approved, payment is paid, the guest identity document is stored, arrival is still empty, and today's hall date falls on the start date, the end date, or a day between them.

Departure is allowed when the guest has arrived, departure is still empty, and the stay is approved or still waiting. The stay then becomes departed. Arrival stays approved-only: a waiting stay without arrival is refused with `guest_not_expected`.

### Guest lists

These are worked out when someone looks. They are not stored.

| List | Who is on it |
|---|---|
| Waiting | The stay is waiting, and the guest identity document is stored. A stay with no document is not on this list. |
| Upcoming | Approved, not yet arrived, and today's hall date is before the start date. |
| Expected today | Approved, paid, not yet arrived, and today's hall date is within the stay. |
| Not expected | Approved, not yet arrived, and not Upcoming and not Expected today. |
| In the hall | Approved, arrived, not departed, and today's hall date is on or before the end date. |
| Should have left | Approved, arrived, not departed, and today's hall date is after the end date. |
| Departed | The stay is departed. |
| Rejected or cancelled | That stored outcome. |

The dining count, guests in hall, is every stay that has arrived and has not departed. That includes guests who should have left, and a waiting stay that has already arrived. The guest stays on the dining count until the gate records departure. `GET /api/v1/gate/occupancy` returns that dining count and the should-have-left subset (arrived, not departed, and today's hall date is after the end date).

The gate's expected list is every approved stay that has not arrived and whose dates include today's hall date, whether paid or unpaid. A `payment_status` filter on that list keeps only paid or only unpaid. Arrival still requires paid, so an unpaid guest on that list cannot be recorded in until payment is marked. The gate's departure list is In the hall plus Should have left. The derived bucket Expected today, used on the staff guest-stay queue, still requires paid.

## Messages to the parent or guardian

One record per attempt. The same table holds late notices, return notices, the academic-year third-late notice, the permission-approval notice, and the guest digest. `outing_id` is set only for a late or return notice. `resident_id` is empty on a digest, which goes to the office phones rather than one guardian. The phone number is copied onto the attempt so the record still shows the number that was used if it is corrected later.

`dedupe_key` is unique. A second insert of the same key does nothing.

| Notice | dedupe_key |
|---|---|
| Late notice | `late:` plus the outing id |
| Return notice | `return:` plus the outing id |
| Third late | `third_late:` plus the resident id, plus the hall date the academic year opened (`YYYY-MM-DD`) |
| Permission approved | `permission:` plus the permission id |
| Guest digest | `digest:` plus the hall date, plus the office phone |

| Detail | Kept as | Required | Where it comes from | Rule |
|---|---|---|---|---|
| id | Identifier | Yes | System | Identifies this attempt. |
| outing_id | Identifier | Only for a late or return notice | The outing | Empty for the other notices. |
| resident_id | Identifier | Except on a guest digest | The resident | Empty when the message goes to an office phone. |
| permission_id | Identifier | Only for a permission-approval notice | The permission | Empty otherwise. |
| year_key | Date | Only for a third-late notice | The academic-year opening, hall calendar | `YYYY-MM-DD`. Empty otherwise. |
| digest_hall_date | Date | Only for a guest digest | The hall date of that digest | `YYYY-MM-DD`. Empty otherwise. |
| notice_type | Choice | Yes | System | Late notice, return notice, third late, permission approved, or guest digest. |
| dedupe_key | Text | Yes | System, from the table above | One attempt per key. |
| recipient_phone | Phone | Yes | Guardian phone, or an office phone for a digest | Country code included. |
| body | Text | Yes | System, from the hall's message | The message as it was filled in. Times in the 12-hour form. Dates as day, month name, year. A digest body is at most 480 characters. |
| driver | Choice | Yes | System, from how the hall is running | `mock` when the message is only recorded, or `dlt` when the live provider is used. The live provider is still a stub: it records a failure and does not call a phone network. |
| status | Choice | Yes | System, from the send result | Sent, or failed. |
| provider_reference | Text | Empty when the provider gives none | The provider, when the send is accepted | |
| error | Text | Empty unless the send failed | The provider or the system | Why it failed. |
| created_at | Instant | Yes | System | When the attempt was recorded. |

The check runs inside the hall's service. There is no separate queue. It runs when the register is read and when a return is scanned.

- Look at outings that are still outside, whose grace has ended. Count this resident's late outings since the academic year opened: still outside past grace, or returned after grace. Outings whose grace ended before that day do not count. When the count reaches three, send the third-late message once. The first and second late outings send no message, and a later late outing in the same year sends no further message. A resident who was already at three or more before this rule existed gets it on her next late outing, not on the day the rule arrives.
- When the sender is the local stand-in, do not contact a phone network. Write the record, and write the audit log entry.
- Any environment that is not the live hall refuses to start unless the sender is the local stand-in.

When a return is scanned, no return message is sent: the guardian is only told on the third late, and that message is the only text for it. The return notice still exists for an outing that got a late notice before this rule arrived: if a late notice was sent and no return notice exists yet, send the return message. If the late notice failed, do not send a return message that pretends the guardian was told. An on-time return writes no message.

When a late-night or home-going permission is approved, send the permission message to the guardian. A rejection sends nothing. Approving the same permission again does not send a second message.

`POST /api/v1/admin/sms/guest-digest` builds the office digest. The caller is the provost, or a bearer equal to `SMS_DIGEST_TOKEN` when that secret is set. Stays are those whose status is approved or departed and whose decision time is after the last digest that was **sent**, or since the start of the earliest failed digest's hall day when none have been sent, or since the start of today when there is no digest row at all. A failed digest does not move that mark. If this hall date already has a **sent** digest, the call sends nothing. A failed digest for this hall date may be tried again and replaces that failed row. The row keeps its id, and the audit entry names that id. No office phones, or no stays in the window, sends nothing and writes no row. One row is written per office phone. Fly does not call this route on a schedule yet. The hour is stored so that schedule can be turned on later. See `docs/engineering/guest-digest-cron.md`.

The warden's resident record shows the guardian name and one of: message sent, message failed, or nothing due yet.

## Audit log

This is the audit log: the record of who did what. Each entry is one action that already happened. Entries are added and then left as they are. They are not edited and not deleted. When the system does the action, such as an expiry or cancelling an unused plan, the staff member is empty.

| Detail | Kept as | Required | Where it comes from | Rule |
|---|---|---|---|---|
| id | Identifier | Yes | System | Identifies this entry. |
| occurred_at | Instant | Yes | System | When it happened. |
| actor_user_id | Identifier | Empty when the system did it | The signed-in person, when a person did it | Who did it. |
| action | Choice | Yes | System, one of the names below | A new name is added to this list in the same change that uses it. |
| entity_type | Choice | Yes | System | What the entry is about: a person, a resident, a staff profile, a room, a block, a destination, the settings, an outing, a permission, a guest stay, a guardian message, or a hall pass. |
| entity_id | Identifier | Yes | System | Which record. |
| summary | Text | Yes | System | One sentence a person can read. |
| detail | Text | Empty when nothing further is needed | System | What changed, before and after. Never a password, a sign-in secret, or a hall-pass code. |

| What happened | Recorded as |
|---|---|
| Signed in | auth.login |
| Signed out | auth.logout |
| Resident self-onboarded | auth.onboard |
| Resident deleted her account | resident.deleted |
| Provost offboarded a resident | resident.offboarded |
| Resident created | resident.created |
| Resident updated | resident.updated |
| Resident suspended | resident.suspended |
| Resident reinstated | resident.reinstated |
| Hall pass reissued | hall_pass.reissued |
| Staff account created | staff.created |
| Staff account updated | staff.updated |
| Password reset by the office | user.password_reset |

| Room created | room.created |
| Room updated | room.updated |
| Block created | block.created |
| Block updated | block.updated |
| Destination created | destination.created |
| Destination updated | destination.updated |
| Settings updated | settings.updated |
| Outing planned | outing.planned |
| Outing changed | outing.updated |
| Outing cancelled | outing.cancelled |
| Exit recorded | outing.exit |
| Return recorded | outing.return |
| Permission submitted | permission.submitted |
| Permission changed | permission.updated |
| Permission cancelled | permission.cancelled |
| Permission approved | permission.approved |
| Permission rejected | permission.rejected |
| Permission expired | permission.expired |
| Guest stay submitted | guest_stay.submitted |
| Guest stay cancelled | guest_stay.cancelled |
| Guest stay edited | guest_stay.edited |
| Guest stay approved | guest_stay.approved |
| Guest stay rejected | guest_stay.rejected |
| Guest payment marked | guest_stay.payment_marked |
| Guest payment evidence uploaded | guest_stay.payment_evidence_uploaded |
| Guest payment evidence cleared | guest_stay.payment_evidence_cleared |
| Guest arrived | guest_stay.arrived |
| Guest departed | guest_stay.departed |
| Late guardian message | sms.late_notice |
| Return guardian message | sms.return_notice |
| Third-late guardian message | sms.third_late |
| Permission approval message | sms.permission_approved |
| Guest approval digest | sms.guest_digest |

## Who can do what

What a person may do comes from her or his role.

Gate staff scan a hall pass and record a guest's arrival and departure. They do not approve a permission, they do not approve a guest stay, and they do not change residents, rooms, or settings. Their screens are the scan result, recent gate activity, and the guest lists.

A warden or the provost sees the register and the late list, views waiting permission and guest-stay queues, and marks a guest paid. A warden or the provost approves or rejects a permission, and records the hall's yes or no on a guest stay. A resident who currently shares the host's room may also record a yes or no on that stay. A warden or the provost also creates and edits residents, stores and downloads a resident's identity document, creates gate and warden staff, rooms, blocks, and destinations, issues a new hall pass, exports the register, and reads guardian messages and the audit log. Gate staff do not read that document. Only the provost can suspend or reinstate an account, offboard one or many residents (freeing beds for year-end), create a provost, reset a resident, gate, or warden password, and change hall settings and notification templates. A warden changes only her own password via change-password; she cannot office-reset anyone or edit a provost. A resident can delete her own account. A deleted account is left off the office resident list and off the register counts.

| Action | Resident | Gate | Warden | Provost |
|---|---|---|---|---|
| Self-onboard (active account) | Yes | | | |
| Own identity document, required before other resident routes | Yes | | | |
| Guest identity document on a stay she hosts, required before a decision or arrival | Yes | | | |
| View or download a guest identity document | | | Yes | Yes |
| Store or download a resident's identity document | | | Yes | Yes |
| Own outing, own permission, own guest application, own hall pass, own permission-decision inbox, and a yes or no on a guest stay while she is a required roommate | Yes (active only) | | | |
| Scan a hall pass, record a guest's arrival and departure | | Yes | Yes | Yes |
| Register, late list, view waiting queues, mark a guest paid, upload or clear optional payment evidence | | | Yes | Yes |
| Approve or reject late-night, home going, or the hall decision on a guest stay | | | Yes | Yes |
| Export the register | | | Yes | Yes |
| Create and edit residents, create gate or warden staff, rooms, blocks, and destinations | | | Yes | Yes |
| Create a provost, or edit a provost account | | | | Yes |
| Suspend or reinstate any account | | | | Yes |
| Hall settings and notification templates | | | | Yes |
| Run the guest-approval SMS digest | | | | Yes |
| Issue a new hall pass | | | Yes | Yes |
| Reset a resident, gate, or warden password | | | | Yes |
| Read guardian messages and the audit log | | | Yes | Yes |

## What the register counts

The same counts are kept for the whole hall and, separately, for each block. A resident counts in the block of the room she is assigned to now. A guest counts in the block of the host's room. A permission waiting counts in the resident's block.

| Count | Who is included |
|---|---|
| Currently inside | Active residents whose presence is inside. |
| Currently outside | Presence outside, and the open outing is not past grace. Includes a suspended resident who is still outside. |
| Late, not yet returned | Presence outside, and grace has ended. Includes a suspended resident who is still outside past grace. |
| Permissions waiting | Permissions still waiting for a decision. Active residents only. |
| Guests in hall | Guest stays that have arrived and have not departed. |
| Should have left | The guest list of that name. |
| Guest stays waiting | Guest stays still waiting that already have a guest identity document. |

The whole-hall figure is the sum of the blocks. Suspended residents stay in the account list. A suspended resident who is inside is left out of the inside count and register lists. A suspended resident who is outside remains in the outside or late count and list until she returns.

## History that is not its own list

Recent activity at the gate is not a separate record. It is the latest exits and returns, plus guest arrivals and departures, newest first.

The home screen's recent lines are still those exits and returns for that resident, newest first. Each exit and each return is its own line, and the line names the staff member who recorded that movement.

`GET /api/v1/me/history` is a different list. It is one row per ordinary outing, late-night permission, home-going permission, or guest stay that is finished or unused, plus one row for each guest-stay decision notice she holds (`guest_stay_decided`, `guest_stay_roommate_decided`, `guest_stay_roommate_recorded`). A decision line is kept from the moment it is recorded, including while the stay is still pending. Its dates are the stay's dates, `who` is the guest name, `guest_stay_id` is the stay the line opens, and the notice kind, host name, actor name, and decision say which sentence the phone shows. An ordinary outing is included when there is no gate exit and the planned return has passed (planned leave and planned return, unused), when she cancelled it, or when the gate recorded both the exit and the return (those gate times). An exit with no return is left off, even when the planned return has passed. A future plan she has not cancelled is left off. A permission is included when she cancelled it, when it was rejected, when the window ended without use (status `approved`, or `expired` after approval or after a waiting request passed its departure), or when it was approved and then completed (status `completed`). An expired waiting permission stays off this list until its expected return has passed. A guest stay is included when it was rejected or cancelled, when it was approved and the stay dates ended without an arrival, or when it departed (status `departed`). Pending permissions and the guest stay's own row, a permission she is still approved to use or is out on, a plan she has not cancelled, and a guest who is still due or still in the hall, are left off. A decision line for a stay that is still pending is kept. `exit_recorded_by` and `return_recorded_by` on a history row are the staff display names from the gate exit and return when those exist on a finished ordinary outing or on a completed permission's outing; otherwise they are empty. Guest stays do not copy arrival or departure staff into those fields.

## What this version does not keep

- Emergency alerts, duty phone numbers, or a second emergency contact besides the guardian.
- Whether a push reached the phone. Expo push receipts are not stored; a send is logged only.
- Archived or cold-stored history. Every record stays in the hall database; at this hall's size (tens of MB a year) archiving is not needed.
- A payment amount or card collection. The office marks a guest stay paid or unpaid, may type a free-text payment note, and may optionally keep a JPEG, PNG, or PDF receipt, at most 2 MiB, as payment evidence in the hall database. Amounts and card rails are not kept.
- Parent or guardian accounts.
- More than one outside outing, or two planned or outside outings with the same expected return.
- A second role on one person.
- A separate history of room changes. A room change is an audit log entry.
- The layout of computers. This document says what is kept, not which machine holds it.

## Indexes

Besides the unique indexes that enforce one username, one open outside outing, and one SMS attempt per `dedupe_key`, the hall keeps these non-unique indexes so common lists stay cheap:

| Index | On | Why |
|---|---|---|
| permissions_status_created | permissions (status, created_at) | Staff permission queue filtered by status and sorted by created_at. |
| permissions_resident_created | permissions (resident_id, created_at) | A resident's own permission list. |
| guest_stay_decisions_stay | guest_stay_decisions (guest_stay_id, decided_at) | A stay's decisions in time order. |
| guest_stays_status_arrived | guest_stays (status, arrived_at) | Staff and gate guest lists by status and arrival. |
| guest_stays_host_created | guest_stays (host_resident_id, created_at) | A resident's own guest stays. |
| audit_log_occurred_at | audit_log (occurred_at) | Provost audit log newest first. |
| sessions_user_id | sessions (user_id) | Sign-out and password change revoke every live session for that person. |
| guardian_messages_outing_id | guardian_messages (outing_id) | Register resident record looks up the late notice for the open outing. |
| guardian_messages_resident_notice_year | guardian_messages (resident_id, notice_type, year_key) | Register resident record looks up the third-late notice for the resident this year. |
| resident_notifications_resident_created | resident_notifications (resident_id, created_at) | A resident's inbox, newest first, and her unread count. |
| permissions_created_at | permissions (created_at) | Date-range reads across every resident: the staff inbox window and the permission queue's created_at range. |
| guest_stays_created_at | guest_stays (created_at) | The staff inbox window and date-range guest-stay reads. |
| outings_grace_ends_at | outings (grace_ends_at) | The staff inbox late events and the late-returns list by date. |
| outings_resident_expected | outings (resident_id, expected_return_at) | A resident's own outings by date, for her history. |
| push_tokens_user_id | push_tokens (user_id) | The phones of the people a push goes to. |
| audit_log_entity_occurred | audit_log (entity_type, entity_id, occurred_at DESC, id DESC) | Entity-filtered audit log newest first without scanning the table. |
| audit_log_occurred_id | audit_log (occurred_at DESC, id DESC) | Provost audit log sorted by timestamp and id without a temp B-tree. |
| guardian_messages_created_at | guardian_messages (created_at DESC, id DESC) | Guardian SMS log newest first without scanning or sorting. |
| guardian_messages_digest | guardian_messages (notice_type, status, digest_hall_date, created_at) WHERE notice_type = 'guest_digest' | Guest digest sent check and watermark lookup without scanning all SMS rows. |
| guest_stays_arrived_at | guest_stays (arrived_at DESC, id DESC) WHERE arrived_at IS NOT NULL | Gate activity guest arrival branch sorted newest first. |
| guest_stays_departed_at | guest_stays (departed_at DESC, id DESC) WHERE departed_at IS NOT NULL | Gate activity guest departure branch sorted newest first. |
| guest_stays_host_end_date | guest_stays (host_resident_id, guest_end_date DESC, id DESC) | A resident's guest history sorted by end date. |
| guest_stays_open_in_hall | guest_stays (guest_end_date) WHERE arrived_at IS NOT NULL AND departed_at IS NULL | Gate dining occupancy counts without scanning departed stays. |
| guest_stays_pending_uploaded | guest_stays (created_at DESC, id DESC) WHERE status = 'pending' AND guest_identity_uploaded_at IS NOT NULL | Waiting guest stay queue and staff inbox reads. |
| guest_stays_status_decided | guest_stays (status, decided_at, id) WHERE status IN ('approved', 'departed') AND decided_at IS NOT NULL | Guest approval digest range scan by decision timestamp. |
| outings_exited_at | outings (exited_at DESC, id DESC) WHERE exited_at IS NOT NULL | Gate activity exit branch sorted newest first. |
| outings_grace_ends_at_outside | outings (grace_ends_at, expected_return_at, id) WHERE status = 'outside' | Currently-late outside outings for register, late check, and late-returns without scanning returned rows. |
| outings_late_past_expected | outings (expected_return_at DESC, id DESC) WHERE status = 'returned' AND returned_at > grace_ends_at | Past late-returns list sorted newest due first. |
| outings_late_past_grace | outings (grace_ends_at, id) WHERE status = 'returned' AND returned_at > grace_ends_at | Staff inbox past-late events by grace timestamp. |
| outings_permission_id | outings (permission_id) WHERE permission_id IS NOT NULL | Resident history join from completed permissions to their outing. |
| outings_resident_exited | outings (resident_id, exited_at DESC, id DESC) WHERE exited_at IS NOT NULL | Resident recent exits and last movement timestamp. |
| outings_resident_returned | outings (resident_id, returned_at DESC, id DESC) WHERE returned_at IS NOT NULL | Resident recent returns and last movement timestamp. |
| outings_resident_status_expected | outings (resident_id, status, expected_return_at, id) | Resident open/planned outing lookups and plan expiry. |
| outings_returned_at | outings (returned_at DESC, id DESC) WHERE returned_at IS NOT NULL | Gate activity return branch sorted newest first. |
| permissions_active_expiry | permissions (status, type, departure_at, expected_return_at) WHERE status IN ('pending', 'approved') | Expiring passed permissions without scanning completed rows. |
| permissions_resident_status_created | permissions (resident_id, status, created_at DESC, id DESC) | Resident active/approved/rejected permission lookups. |
| resident_notifications_resident_kind | resident_notifications (resident_id, kind, record_id) | Resident guest-stay decision history lines. |
| resident_notifications_resident_unread | resident_notifications (resident_id, created_at) WHERE read_at IS NULL | Resident unread count and unread inbox page. |
| residents_presence_outside | residents (presence, user_id) WHERE presence = 'outside' | Register outside/late filters without scanning inside residents. |
| residents_room_id | residents (room_id, user_id) | Roommate lookups, room capacity checks, and block filters without scanning all residents. |
| sessions_user_live | sessions (user_id) WHERE revoked_at IS NULL | Revoking live sessions on logout, suspension, or password reset. |
| users_role_status_name | users (role, status, full_name COLLATE NOCASE, id) | Sorted resident/staff directory lists and register CSV export. |
