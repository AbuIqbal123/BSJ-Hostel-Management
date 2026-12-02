# BSJ Hall: product workflows

**Status:** resident and staff Expo screens are in use in `mobile/`.
**Owns:** who does what, in what order, against the live contract.
**Sources:** `backend/openapi.yaml`, `docs/api/api.md`, `docs/database/database.md`, `docs/architecture/system-architecture.md`, `reference/prototype/`, `reference/demo/`.
**Visual language:** [`docs/design/design-system.md`](design-system.md).

Actors: **resident**, **gate**, **warden**, **provost**. Emergency alert flows are **out of scope for v1**.

Keep this document Fowler-simple: one workflow per section, steps a person can name, states the UI must show. Do not invent backend behavior. Prefer the smallest screen set that feels fast and smooth; elaborate multi-step wizards are not a goal.

---

## 1. Auth

| | |
|---|---|
| **Actors** | Resident (self-onboard or office-provisioned), gate, warden, provost |
| **Goal** | Resident onboarding, sign in, stay signed in, change password, sign out |
| **API** | `POST /api/v1/auth/onboard` (resident self-onboard, public). `GET /api/v1/auth/onboard/options` (public room picker: stored blocks A–D, including a block with no free room; inactive rooms and rooms with no free bed omitted; Utility omitted; 403 `onboard_closed` and no rooms when `ONBOARD_ENABLED` is false). `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`, `POST /api/v1/auth/change-password`. Provost still creates residents at `POST /api/v1/admin/residents` and staff at `POST /api/v1/admin/staff`. Password reset is `POST /api/v1/admin/users/{user_id}/password`. Do not put onboarding under the Register tag: Register is the presence board at `/api/v1/register`. |

**How a resident account starts (two paths)**

1. **Self-onboard (new).** From sign-in, open Onboard. That screen slides in from the right in 220ms. Reduced motion fades it in. The form loads `GET /api/v1/auth/onboard/options` (no token): blocks A, B, C, and D from stored rows (`id` and `name`), in that order, including a block whose `rooms` array is empty. Utility is absent. When `ONBOARD_ENABLED` is false, that call returns 403 `onboard_closed`, asks her to go to the hall office, and does not list rooms. Each room is an active stored row with a free bed (`id` and `label`). A 2-bed room with one resident stays listed. Inactive rooms and full rooms are absent. If signup says the room is full, the phone reloads this list, returns to the room step, and keeps what she typed. The steps are person (full name, enrolment, phone, password), student ID (one Upload document control that offers camera, photo library, or a JPEG/PNG/PDF file, optional note; kind is always `student_id`), guardian, then room and course. She cannot leave the identity step without a prepared file. Submit sends one multipart request to `POST /api/v1/auth/onboard` with `full_name`, `enrolment_number` (her roll number; becomes the username), `password`, `phone` (her own), `block_id`, `room_id`, `guardian_name`, and `guardian_phone`, and the prepared student ID file as `document` with `kind` `student_id` and the optional note. Optional: `course`. She sends those existing ids. The hall does not accept a room number and does not create a room. The hall creates the **active** resident and stores the document in one transaction, so a refused document means no account exists and a refused account means no document is stored, and returns no tokens. The phone signs in and opens Home at once; there is no separate upload step. A resident without a stored document yet finds `/api/v1/me` routes return 403 `identity_document_required`, and Profile and Home tell her to upload her student ID and take her to the upload screen; after the upload, Home opens.
2. **Office-provisioned (unchanged).** Provost creates the resident at the hall office with room, the resident's phone, guardian details, and a `temporary_password`. Account starts **active**. Login accepts that password and returns tokens.
3. There is **no guardian login**. Guardians do not use the app.

**Critical-engineer decisions (locked for this stack)**

| Decision | Choice | Rationale |
|---|---|---|
| Who may self-onboard | Residents only. Gate, warden, and provost stay office-created (`POST /api/v1/admin/staff`). | Staff roles grant gate and hall records. Self-service staff accounts would bypass office control. |
| Enrolment uniqueness | Hall-wide, ignoring capitals. Same rule as username. | One person per enrolment in this hall. Matches existing unique enrolment / username. |
| Room / block at onboard | The form offers only `GET /api/v1/auth/onboard/options`: stored blocks A–D (`id`+`name`), including one with no free room, and nested active rooms that still have a free bed (`id`+`label`). Utility is omitted. She sends the chosen `block_id` and `room_id`. She does not call the provost lists, and signup does not create a room. | The picker is the onboard form only. The list uses the same bed count as signup. When signup is off, the call does not list rooms. |
| Guardian and phones | `guardian_name`, `guardian_phone`, and resident `phone` are required on both self-onboard and office create. | Hall already requires a guardian phone for late and return SMS. Both resident-entry paths collect the resident's own phone so it is on file from creation. |
| Activation | Self-onboard creates an active resident with a room and hall pass; login is allowed immediately. | Dev/testing needs a complete path. |
| First password | She chooses `password` on self-onboard (at least 10 characters). No must-change flag. Office path still uses `temporary_password`. After she can sign in, change-password from settings is optional. | Full onboarding means she owns the first password. Matches current "no must-change" for office accounts. |
| Signup identity | Self-onboard stores `student_id` only. One Upload document control; camera, library, or file. Guest stays and office uploads may still use Aadhaar or passport. | Hall residents prove enrolment with the student ID, not a national ID or passport. |
| Staff creation | Office only. No public staff onboard. | Same as today. |

**Screens / steps**

1. Sign-in: field label **Enrolment number or username** (residents use the enrolment they signed up with; staff use their office username) + password. Under Sign in, in the same gap as the fields: "Don't have an account?" in body ink and "Sign up" in forest. If the error would cover that link, the error sits under the link. The sign-in block is otherwise unchanged.
2. Onboard sits below the notch and above the home indicator. One four-part progress bar, with a gap between the parts. A part fills only after she leaves that step. Tapping an earlier part goes back and keeps what was typed. Tapping ahead does nothing. A sideways swipe moves one step: back to a step she has already reached, or forward when this step is valid. The first step shows Sign in, with a back chevron, and that returns to sign-in. On a later step it returns to the previous step and keeps what was typed. The steps slide horizontally in 220ms. Opacity stays at 1. What she types stays until signup succeeds, including if she leaves this screen and comes back. Person is full name, enrolment, phone, and password. Continuing from that step checks the enrolment number. A taken number stays on the field and says that enrolment number is already an account. Identity is her student ID only. One Upload document button opens camera, photo library, or a file (JPEG, PNG, or PDF), with an optional note. She cannot continue without a prepared file. Guardian is guardian name and guardian phone. Room is block, room, and course. Phones show the India flag, a locked +91, and exactly 10 digits on the number keypad, and are sent as +91 and those digits. Block, room, and course are dropdowns. A chevron opens one list, and search narrows it. Opening the block list shows A–D. Opening the room list shows that block's stored rooms. Course is one of these labels, with no year and no BSW: BA LLB, LLM, BSc Industrial Chemistry, MSc Industrial Chemistry, MSc Wildlife and Biodiversity, MTech Agricultural Process and Food Engineering, MBA, MBA International Business, PG Islamic Banking and Finance, BA Theology (Sunni), BA Theology (Shia), PhD Agriculture, PhD Arts, PhD Commerce, PhD Law, PhD Life Sciences, PhD Theology. Notes wait for a short pause or for Continue or Sign up. A missed field shows one short message in the error color. The block stays empty until she chooses it. Sign up sends the chosen `block_id` and `room_id`, then uploads the identity document. Success opens Home. If that sign-in or upload does not succeed, Sign up tries again without creating another account. A taken enrolment is named on the enrolment field: That enrolment number is already an account.
3. A successful signup opens Home. Signing in later routes a resident to Home and gate, warden, or provost to the staff Home, using the role from sign-in.
4. Change password from settings when she chooses. Needs current password and a new one. The shell does not block until she does this.
5. Sign out asks **Sign out?** (Cancel / Sign out). Confirming revokes the refresh session and returns to sign-in with a short **You're signed out** line under the hall name that clears after a few seconds.
6. **Biometrics (phone).** A stored session opens the shell with no Face ID / fingerprint gate — she stays signed in across opens. After a successful password sign-in, if the phone has Face ID, Touch ID, or fingerprint enrolled, the phone may ask to turn that on for **sign-in after she signs out** (not for every open). Settings shows **Sign in with Face ID** (or Touch ID / Fingerprint / Face unlock): On / Off when the phone has biometrics enrolled, or Unavailable when it does not. When it is on and credentials are saved, the sign-in screen offers **Use Face ID** (or the matching label). Sign-out clears the session only; the next visit can use that biometric or the password. Password change and account delete clear the biometric preference. The API still only accepts password or refresh tokens.

**Critical states:** a bad username and a wrong password are the same refusal, `Username or password is wrong.`; a taken onboard enrolment says `That enrolment number is already an account.` on the enrolment field, on purpose, so she knows her number is taken; a suspended account says `This account is suspended. Please contact the Hall Office.`; too many attempts says `Too many attempts. Try again shortly.`; an expired session returns to sign-in. Do not show a screen that says the username is missing. Biometric cancel or failure on the sign-in screen leaves a short refusal and does not open the shell.

**Success:** self-onboard returns no tokens. The phone signs in with the submitted enrolment number and password, uploads the identity document, and opens Home. A later sign-in returns the correct shell for the role. Staff stay office-created only.

---

## 2. Homepage / role home

| Role | Goal | Key screens | Critical states | Success |
|---|---|---|---|---|
| **Resident** | Know presence; plan an ordinary outing; open permissions, guest stays, hall pass, history, and settings from tabs | `GET /api/v1/me/home`: Welcome with first given name (one line), room, a bell, the plan form (always when home is loaded), posted ordinary hours for the picker, and upcoming ordinary outings. Pass, Permissions (late-night / home-going / guest stays tabs), and Settings are separate tabs | Inside idle; several future plans, including two returns on the same hall day. While one ordinary outing is inside its show window, including when she is outside on it, she may still plan a later future outing; a second plan whose window would also be open now is refused. Pending permission; approved permission usable. A suspended account never reaches this screen: sign-in and the next refresh fail, and she sees the Hall Office sentence | One glance answers "where am I?" and the next action |
| **Gate** | Ready to scan; see recent activity; open full gate history from Settings | Welcome with first given name and role (no username); primary Scan; latest eight lines from `GET /api/v1/gate/activity`; entry to guests. Settings shows full name and role only; Gate history pages/search/filters the same list | Idle; last result card | Thumb on Scan in under a second; result clears so the next pass is ready |
| **Warden** | Hall pulse | Register summary counts; a bell for the inbox; shortcuts to Late, Permissions waiting, Guest stays waiting | Quiet night vs busy late list | Counts match `GET /api/v1/register/summary` |
| **Provost** | Same as warden; office from Settings | Same home as warden (first-name Welcome, role under it, no username; recent eight at the gate); Settings shows full name and role only → Gate history and Office settings | (none special) | Office settings and full gate history live in Settings, not on Home |

The resident phone home greets her with her first given name on one line and shows her room, then the plan form when she may plan, then each upcoming ordinary outing. She opens a row in Plan only when she can still change it, and that screen pushes in over the tabs. Plan asks for the place, when she will leave, and when she will be back, and sends those as `starts_at` and `expected_return_at`. An Other place opens with Other selected and the typed where filled in. While she is outside, or while one ordinary outing is inside its show window, Plan does not show the form. The hall pass shows her name, her room, and the place. Other shows the typed where as well. Before the code is visible, the waiting line follows the outing: an approved late-night permission, an approved home-going permission, or a planned outing. The next line says when the QR code appears, and it does not name a fixed lead. When the code is up, her name and room sit above it. Below it she is told to show the pass to the gate staff, with the destination and when she is due back. Settings shows her name, enrolment, and room, then Appearance, then Profile. Profile shows her name, the hall, her room and block, her enrolment, her course, and a Stats grid. Each card shows the count, then its label on one line: permissions requested, permissions rejected, ordinary returns, late-night returns, home-going returns, and guest stays. Settings also has her history, with kind filters and a from and to date, one row per record, and opening a row shows that record, change password, the privacy policy, and sign out. Delete account asks for her password, then asks "Are you sure you want to delete?" before the account is removed. Permissions opens a guest stay request, which is only the form. After the hall accepts it, the phone shows the confirmation. On Permissions, Late-night, Home going, and Guest stays are separate tabs, and each tab lists only those requests. Staff open their own tabs: Home, Scan, Requests (warden and provost only), and Settings. Home shows the same Recent at the gate for gate, warden, and provost (latest eight). Settings includes Gate history for every leave, return, and guest movement recorded at the gate. The provost also opens Office from Settings. Out now splits the register into ordinary, permission, and late. The outing type is the one on the register row. A resident who is late on a permission is only on the late list. A search shows the latest reply and ignores an older one.

---

## 3. Permissions (late-night / home going)

| | |
|---|---|
| **Actors** | Resident requests; warden or provost decide |
| **Goal** | Late-night or home going approved before exit |
| **API** | Resident: `GET` and `POST /api/v1/me/permissions`, `GET` and `PATCH /api/v1/me/permissions/{permission_id}`, `POST /api/v1/me/permissions/{permission_id}/cancel`. Staff: `GET /api/v1/permissions`, `GET /api/v1/permissions/{permission_id}`, `POST /api/v1/permissions/{permission_id}/decision` |

**Resident steps**

1. List own permissions. The phone shows the soonest departure first.
2. Two forms. Late-night asks for the place, the reason, and when she leaves and returns. The return is the same hall day as the departure. The only later instant is 12:00 AM on the next hall day. Home going asks for the city, the home address, the reason, the leave date, and the return date. It does not ask for a time. A trip of several days is those two dates. Neither is chosen from the ordinary destination list. After a request is sent, the phone tells her it has been submitted, and she sees it on the Permissions tab.
3. Opening a pending request shows the same form, so she can change it before anyone decides. The form says that any change needs approval again. The same checks as a new request apply, and it stays pending. Once it is approved, she can read it but not change it. It tells her to show it to the gate staff shortly before she leaves, and until she is due back. Rejected shows the decision.
4. Cancel while **pending**, or while **approved and unused** (before leaving). Cancel is forbidden once `in_use`.

**Staff steps**

1. Queue (default pending).
2. Detail.
3. Approve or reject. The note is optional. The API does not require a reason.

**Edge cases by date / time**

- Use window: departure minus `permission_lead_minutes` through expected return. Gate may open an outing from the permission only inside that window.
- Approved unused whose expected return has passed becomes **expired**. A waiting request whose departure is past the submit clock skew also becomes **expired**, with no decider. Gate cannot use it.
- A return before that hall date's ordinary-hours start is 409 `outside_ordinary_hours`: "That return is outside ordinary hours." Do not send her to late-night or home going.
- A return after the end is 409 `permission_required`: "That return is outside ordinary hours. Please submit a permission request." For now both seasons use 6:00 AM to 6:30 PM (posted hall rules). Summer is 1 April through 30 September; winter is 1 October through 31 March. The start and the end are both included.
- She may hold more than one permission. She may not be outside on two outings at once. Two planned or outside outings cannot share an expected return (`return_already_planned`).

**Critical states:** pending; approved unused; `in_use`; expired unused; rejected; permission_required on ordinary plan.

**Success:** no exit on a permission until approved and the gate scan falls inside the use window.

---

## 4. Register / presence board

| | |
|---|---|
| **Actors** | Warden, provost |
| **Goal** | Who is inside, outside, late; drill into a resident |
| **API** | `GET /api/v1/register/summary`, `GET /api/v1/register/residents`, `GET /api/v1/register/residents/{resident_id}`, `GET /api/v1/register/late` |

**Screens**

1. Summary counts (hall + per block): Inside / Outside / Late / Waiting.
2. Filterable list (search name or room, block).
3. Late list.
4. Resident record (open outing when outside: place, exit, expected return, grace, type, guardian told).

**Critical states:** empty late; heavy late; outside within grace vs late; suspended excluded from presence counts.

Guardian texts: the guardian is texted only on the third late return in the academic year, with one third-late message. The first and second late returns send no text, and a late return sends no second text. The resident record shows the guardian as told only when that message was sent.

**Success:** duty warden can answer "is she in?" and "who is late?" without spreadsheets.

Provost may also export CSV via `GET /api/v1/admin/register/export`.

---

## 5. Hall pass and gate scanning

| | |
|---|---|
| **Actors** | Gate (warden/provost may scan). Resident shows the pass. |
| **Goal** | Record exit or return from the permanent QR; never double-undo |
| **API** | Resident: plan `POST /api/v1/me/outings`, list `GET /api/v1/me/outings`, open outing `GET /api/v1/me/outings/current`, cancel `POST /api/v1/me/outings/{outing_id}/cancel`, show `GET /api/v1/me/hall-pass`, history `GET /api/v1/me/history`. Gate: `POST /api/v1/gate/scans`, `GET /api/v1/gate/activity` |

**Resident loop**

1. Plan an ordinary outing with a destination, a start, and an expected return. She may save several future plans, including two on the same hall day. She cannot start another while one ordinary outing is inside its show window. Planning does not change presence. No warden approval. She may also hold an approved late-night or home-going permission.
2. Open the hall pass. The code is still the permanent hall-pass token, and the gate scan still decides the movement. The phone shows the QR for one outing, the one she can use now: an ordinary plan from 30 minutes before its start, or an approved late-night or home-going permission from its lead before departure, until that outing ends. If both are open, the permission wins. Before the window, the hall pass says when it opens. While she is outside, the QR stays up until the return scan, for every type. A screenshot or screen recording keeps her name, her room, and the rest of that screen, and the QR is blank in the capture. Some Android phones refuse the whole capture instead of blanking only the code. Expo Go, and an install built before the secure view, still shows the code in the capture.
3. At an exit scan, the gate uses the same outing the phone shows. An ordinary plan can leave only from 30 minutes before its start, and only inside ordinary hours. An open permission wins over an ordinary plan, which stays planned. One permission covers a whole trip, so a resident who leaves in ordinary hours and returns late asks for a permission for the whole trip. A warden cannot approve a permission that overlaps another approved one for the same resident.
4. The scan updates home to outside, or shows the refusal.
5. A return scan adds the history line.

**Gate screens**

1. Scan CTA → camera. The hall pass QR is read anywhere in the frame; the corner guide is only a hint. No confirm button.
2. Result card (exit / return / refusal) with the leave or return line. A refusal card shows the hall's reason and, under it, what to do next for that refusal: an unknown pass is shown on her phone again and checked as current (a reissued pass stops the old one working), and if it still fails she goes to the Hall Office and is not let out or in; no planned outing means plan it in the app first (or get a permission), then come back to the gate; too early means come back at that time, and her phone shows the exact time; outside ordinary hours means a late-night or home-going permission is needed for the trip; a duplicate scan means do nothing and do not scan again; a suspended resident means no exit, but if she is outside, scan her back in; a return already planned means choose a different return time; an open outing outside means no new exit and the Hall Office. A late return card says to let her in, the late is recorded automatically, and not to turn her away. The guardian is texted only on a third late in the year, so the card does not say she has been texted. A guest arrival that is refused says what to do next too: an unpaid guest goes to the warden to pay, and the gate cannot mark payment; a guest who is not expected means check the stay is approved and today is inside the stay dates, and if it is not approved or the dates do not cover today, send them to the Hall Office; a guest who has already arrived says so. Dismiss with the top-right close control or Scan next. The card also clears on its own after 30 seconds so the next pass is ready.
3. Home shows Recent at the gate: the latest eight lines from `GET /api/v1/gate/activity`. Settings → Gate history opens on the newest page, with search and event type and no date filter. Export sits under the list and writes `gate-activity-YYYY-MM-DD.csv` for that search and event type (`GET /api/v1/gate/activity/export`, at most 10000 rows) and opens the system share sheet.

**Critical states:** exit recorded; return recorded; `duplicate_scan` inside `scan_duplicate_window_seconds` (she is already recorded as outside and should present the same pass on return); `already_outside` only when she cancels an outing that is already outside ("You are already outside."); `no_outing_planned`; `outside_ordinary_hours`; `permission_not_yet_valid`; `resident_suspended`; `unknown_hall_pass` (404).

**Copy:** prefer API `message` (for example already outside; present the same pass on return).

**Success:** correct presence flip; second scan inside `scan_duplicate_window_seconds` refused; resident uses the same QR both ways.

---

## 6. Guest stays

| | |
|---|---|
| **Actors** | Resident hosts; current roommates; warden/provost review + payment mark; gate arrival/departure |
| **Goal** | Paid guest in hall for dining/register without a hall pass |
| **API** | Resident `GET` and `POST /api/v1/me/guest-stays`, `POST` and `GET /api/v1/me/guest-stays/{guest_stay_id}/identity-document`, `GET /api/v1/me/guest-stays/{guest_stay_id}/identity-document/file`, `GET /api/v1/me/guest-stays/awaiting-my-approval`, `GET` and `PATCH /api/v1/me/guest-stays/{guest_stay_id}`, `POST /api/v1/me/guest-stays/{guest_stay_id}/cancel`, `POST /api/v1/me/guest-stays/{guest_stay_id}/roommate-decision`. Staff `GET /api/v1/guest-stays`, `GET /api/v1/guest-stays/{guest_stay_id}`, `GET /api/v1/guest-stays/{guest_stay_id}/identity-document`, `GET /api/v1/guest-stays/{guest_stay_id}/identity-document/file`, `POST /api/v1/guest-stays/{guest_stay_id}/decision`, `POST /api/v1/guest-stays/{guest_stay_id}/payment`, and optional `POST`, `GET`, and `DELETE /api/v1/guest-stays/{guest_stay_id}/payment/evidence`. Gate `GET /api/v1/gate/guests`, `POST /api/v1/gate/guests/{guest_stay_id}/arrival`, `POST /api/v1/gate/guests/{guest_stay_id}/departure` |

**Resident steps:** apply with the guest's identity document (document type Aadhaar, student ID, or passport; one Upload document control for camera, photo library, or a JPEG/PNG/PDF file; optional note) → the stay is pending, and roommates and staff are told only after that file is stored. The dates must be ≥ `guest_min_lead_days` and ≤ `guest_max_inclusive_days`. While it is pending and the guest has not arrived, she can change the name, relation, dates, and reason, and it stays pending. An approved stay cannot be changed. She can cancel before arrival, whether the stay is pending or approved. The stay detail shows Paid or Not paid, and she cannot change it. The Guest stays tab lists only her upcoming stays (pending or approved, not yet ended, soonest first) using `when=upcoming`. A Show older button loads her past stays (`when=past`, latest end first), a page at a time, like Show older in History. With none upcoming the tab says No upcoming guests and still offers Show older. A current roommate opens Waiting for you, above her own requests, from `GET /api/v1/me/guest-stays/awaiting-my-approval`. She approves or declines with `POST /api/v1/me/guest-stays/{guest_stay_id}/roommate-decision`. The stay stays pending until every current roommate and the provost have approved, in either order. A stay with no current roommate is approved by the provost alone. Either no rejects it at once. Once she no longer shares the host's room, the stay is no longer hers to decide. Each guest stay row shows a StatusPill whose word is the stay line: Pending, Approved, Rejected, Cancelled, Departed, In the hall, Should have left, or Approved, not yet paid. On the stay, each recorded roommate or provost decision has its own StatusPill, Approved or Rejected, and a person who still must decide shows a Pending StatusPill with no name. The roommate's decide screen shows a Pending StatusPill beside the guest's name. Editing the stay does not clear decisions already recorded.

**Staff steps:** queue → Decide → Payment. The review sheet shows the guest identity label and note and can open the file. A stay with no document is not in the pending queue. The review sheet lists each recorded roommate or provost decision as her name, approved or declined, and the hall time, and waiting while that party has not yet approved. A stay with no roommate has no roommate line. The hall-office yes approves the stay only when every current roommate has also approved. While that yes leaves the stay pending, the request stays in the queue and the sheet shows the recorded decisions and who is still waiting. Her no still rejects it at once. An approved or rejected stay leaves the queue. A warden or the provost decides. A warden or the provost opens Guest payments from Home, or Payment on a guest request. They mark the stay paid (a note is required) or unpaid. Payment cannot change after arrival. A receipt is optional: one Add receipt control offers camera, photo library, or a file. The phone turns HEIC, HEIF, and PNG photos into a JPEG, keeps the long side at 2000 pixels or less, and compresses from quality 0.8 down to 0.4 until the file is under 1.5 MiB. A PDF is sent unchanged, and a PDF over 2 MiB is refused. While a photo is prepared the screen says Preparing photo, and a failed prepare shows the message with Retry. Gate staff do not see this screen.

**Gate steps:** expected list → Record arrival → In-hall list → Record departure. The lists page and can be searched. The screen shows how many guests are in the hall and how many should have left. The first open of Expected or In the hall may show a short skeleton; switching back to a list already opened keeps that list on screen and refreshes it quietly. The same quiet restore applies to other staff and resident lists that switch tabs or filters (Requests, Out now, Guest payments, Notifications All/Unread/Needs action, resident History). If arrival is refused because the guest identity document is missing, the gate is told to have the host upload it. If arrival is refused because payment is still due, the gate is told to send the guest to the warden to pay. A guest who is not expected, or who has already arrived, is named as such. Departure is for a guest already in the hall (arrived, not departed), including a waiting stay that has arrived; arrival itself stays approved-only. Departure does not check payment. Gate, warden, and provost can open this screen. Gate accounts are still not asked to turn on push.

**Critical states:** waiting without an identity document (not offered for decision); waiting; approved unpaid (gate must not admit: approved, paid, and the identity document stored); in hall; should-have-left; departed.

**Success:** dining/register guest counts move only on gate arrival/departure. Guests never get a QR.

---

## 7. Hall office (warden or provost)

| | |
|---|---|
| **Actors** | Warden or provost. Hall settings and notification templates stay with the provost. |
| **Goal** | Keep people, places, and settings accurate |
| **API** | `/api/v1/admin/settings`, `/api/v1/admin/blocks`, `/api/v1/admin/rooms`, `/api/v1/admin/destinations`, `/api/v1/admin/residents`, `/api/v1/admin/staff`, `POST /api/v1/admin/users/{user_id}/password`, `POST /api/v1/admin/residents/{resident_id}/hall-pass/reissue`, `GET /api/v1/admin/register/export`, `GET /api/v1/admin/sms`, `POST /api/v1/admin/sms/guest-digest`, `GET /api/v1/admin/audit`, `GET /api/v1/admin/audit/export`. Phone office SMS UI (late and return templates + Text messages log) is off while `hallFeatures.guardianSmsUi` is false; API routes stay. The notifications API also keeps the academic-year start, the third-late and permission and digest templates, office phones, and the digest hour. The phone settings form still edits the late and return texts. The log can show the newer notice types. Fly does not call the digest. |

**Entry:** Settings → Office settings (not on Home).

**Screens:** settings (hours, grace, seasons, guest rules; SMS templates when `hallFeatures.guardianSmsUi` is on; show 12-hour + day-month as contract) → blocks/rooms → destinations → residents (create; edit contact/room/status — name, enrolment, and course stay as set; suspend; reissue pass) → staff → password reset → (SMS log when that flag is on) → audit → CSV export. Register export writes a temporary `register-YYYY-MM-DD.csv` and opens the system share sheet as a **file** (WhatsApp, Files, Mail), not as pasted CSV text. Audit shows the newest page only (50 rows); Export audit writes `audit-YYYY-MM-DD.csv` with the same filters (at most 10000 rows).

**Critical states:** destructive confirms (reissue pass invalidates old QR; reset revokes sessions); inactive destinations hidden from resident catalog but visible in admin; Destinations offers at most one active free-text (Other) place — when one is already active the form does not offer adding another; the API refuses a second with `other_exists`.

**Success:** a warden or the provost can run the hall without database tools. Hall settings stay with the provost.

---

## 8. Explicitly not designing for v1

- Emergency alert flows (prototype / proposal only).
- Parent or guardian app.
- Payment gateway or amounts (mark paid/unpaid only).
- Multi-role users.

---

## 9. Cross-cutting rules (UI must honor)

Same as [`docs/design/design-system.md`](design-system.md) §9 (clock, dates, presence is not login, ordinary outing vs permission, grace copy, actions that can be true together). Do not invent SMS timing beyond hall settings.

*End of workflows document.*
