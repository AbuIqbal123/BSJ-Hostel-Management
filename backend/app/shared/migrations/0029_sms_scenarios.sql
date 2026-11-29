-- Academic-year third-late SMS, permission-approval SMS, and the guest digest.
-- One guardian_messages table. outing_id is only required for late and return.
-- dedupe_key is the idempotency identity. The CHECK ties it to the notice type.

PRAGMA foreign_keys=OFF;

ALTER TABLE hall_settings ADD COLUMN academic_year_start TEXT NOT NULL DEFAULT '07-01' CHECK (
  length(academic_year_start) = 5
  AND substr(academic_year_start, 3, 1) = '-'
  AND substr(academic_year_start, 1, 2) GLOB '[0-9][0-9]'
  AND substr(academic_year_start, 4, 2) GLOB '[0-9][0-9]'
  AND CAST(substr(academic_year_start, 1, 2) AS INTEGER) BETWEEN 1 AND 12
  AND CAST(substr(academic_year_start, 4, 2) AS INTEGER) BETWEEN 1 AND 31
);

ALTER TABLE hall_settings ADD COLUMN third_late_sms_template TEXT NOT NULL
  DEFAULT '{resident_name} ({room}) has been late returning to {hall_name} {late_count} times since {academic_year}. Please contact the Hall Office.'
  CHECK (length(trim(third_late_sms_template)) > 0);

ALTER TABLE hall_settings ADD COLUMN permission_approved_sms_template TEXT NOT NULL
  DEFAULT '{resident_name} ({room}) has an approved {permission_type} from {hall_name}. Leave {leave_local}. Return {return_local}.'
  CHECK (length(trim(permission_approved_sms_template)) > 0);

ALTER TABLE hall_settings ADD COLUMN guest_digest_sms_template TEXT NOT NULL
  DEFAULT '{hall_name} guest approvals {hall_date} ({count}): {lines}'
  CHECK (length(trim(guest_digest_sms_template)) > 0);

ALTER TABLE hall_settings ADD COLUMN office_sms_phones TEXT NOT NULL DEFAULT ''
  CHECK (length(office_sms_phones) <= 200);

ALTER TABLE hall_settings ADD COLUMN guest_digest_hour INTEGER NOT NULL DEFAULT 20
  CHECK (guest_digest_hour BETWEEN 0 AND 23);

DROP TRIGGER IF EXISTS guardian_messages_no_delete;

CREATE TABLE guardian_messages_new (
  id TEXT PRIMARY KEY CHECK (
    length(id) = 36
    AND id GLOB '[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]-[0-9a-f][0-9a-f][0-9a-f][0-9a-f]-[0-9a-f][0-9a-f][0-9a-f][0-9a-f]-[0-9a-f][0-9a-f][0-9a-f][0-9a-f]-[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]'
  ),
  outing_id TEXT REFERENCES outings(id),
  resident_id TEXT REFERENCES residents(user_id),
  permission_id TEXT REFERENCES permissions(id),
  year_key TEXT CHECK (
    year_key IS NULL
    OR (
      length(year_key) = 10
      AND year_key GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'
    )
  ),
  digest_hall_date TEXT CHECK (
    digest_hall_date IS NULL
    OR (
      length(digest_hall_date) = 10
      AND digest_hall_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'
    )
  ),
  notice_type TEXT NOT NULL CHECK (
    notice_type IN (
      'late_notice',
      'return_notice',
      'third_late',
      'permission_approved',
      'guest_digest'
    )
  ),
  dedupe_key TEXT NOT NULL CHECK (length(trim(dedupe_key)) > 0),
  recipient_phone TEXT NOT NULL CHECK (
    length(recipient_phone) BETWEEN 9 AND 16
    AND substr(recipient_phone, 1, 2) GLOB '+[1-9]'
    AND replace(replace(replace(replace(replace(replace(replace(replace(replace(replace(
      substr(recipient_phone, 2),
      '0', ''), '1', ''), '2', ''), '3', ''), '4', ''), '5', ''), '6', ''), '7', ''), '8', ''), '9', '') = ''
  ),
  body TEXT NOT NULL CHECK (length(trim(body)) > 0),
  driver TEXT NOT NULL CHECK (driver IN ('mock', 'dlt')),
  status TEXT NOT NULL CHECK (status IN ('sent', 'failed')),
  provider_reference TEXT CHECK (
    provider_reference IS NULL OR length(trim(provider_reference)) > 0
  ),
  error TEXT CHECK (error IS NULL OR length(trim(error)) > 0),
  created_at TEXT NOT NULL CHECK (
    length(created_at) = 20
    AND created_at GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]Z'
  ),
  CHECK (
    (status = 'sent' AND error IS NULL)
    OR (status = 'failed' AND error IS NOT NULL)
  ),
  CHECK (
    (
      notice_type = 'late_notice'
      AND outing_id IS NOT NULL
      AND resident_id IS NOT NULL
      AND permission_id IS NULL
      AND year_key IS NULL
      AND digest_hall_date IS NULL
      AND dedupe_key = 'late:' || outing_id
    )
    OR (
      notice_type = 'return_notice'
      AND outing_id IS NOT NULL
      AND resident_id IS NOT NULL
      AND permission_id IS NULL
      AND year_key IS NULL
      AND digest_hall_date IS NULL
      AND dedupe_key = 'return:' || outing_id
    )
    OR (
      notice_type = 'third_late'
      AND outing_id IS NULL
      AND resident_id IS NOT NULL
      AND permission_id IS NULL
      AND year_key IS NOT NULL
      AND digest_hall_date IS NULL
      AND dedupe_key = 'third_late:' || resident_id || ':' || year_key
    )
    OR (
      notice_type = 'permission_approved'
      AND outing_id IS NULL
      AND resident_id IS NOT NULL
      AND permission_id IS NOT NULL
      AND year_key IS NULL
      AND digest_hall_date IS NULL
      AND dedupe_key = 'permission:' || permission_id
    )
    OR (
      notice_type = 'guest_digest'
      AND outing_id IS NULL
      AND resident_id IS NULL
      AND permission_id IS NULL
      AND year_key IS NULL
      AND digest_hall_date IS NOT NULL
      AND dedupe_key = 'digest:' || digest_hall_date || ':' || recipient_phone
    )
  )
) STRICT;

INSERT INTO guardian_messages_new (
  id, outing_id, resident_id, permission_id, year_key, digest_hall_date,
  notice_type, dedupe_key, recipient_phone, body, driver, status,
  provider_reference, error, created_at
)
SELECT
  id,
  outing_id,
  resident_id,
  NULL,
  NULL,
  NULL,
  notice_type,
  CASE notice_type
    WHEN 'late_notice' THEN 'late:' || outing_id
    ELSE 'return:' || outing_id
  END,
  recipient_phone,
  body,
  driver,
  status,
  provider_reference,
  error,
  created_at
FROM guardian_messages;

DROP TABLE guardian_messages;
ALTER TABLE guardian_messages_new RENAME TO guardian_messages;

CREATE UNIQUE INDEX guardian_messages_dedupe ON guardian_messages (dedupe_key);
CREATE INDEX guardian_messages_outing_id ON guardian_messages (outing_id);

CREATE TRIGGER guardian_messages_no_delete
BEFORE DELETE ON guardian_messages
BEGIN
  SELECT RAISE(ABORT, 'a guardian message is not deleted');
END;

DROP TRIGGER IF EXISTS audit_log_no_update;
DROP TRIGGER IF EXISTS audit_log_no_delete;

CREATE TABLE audit_log_new (
  id TEXT PRIMARY KEY CHECK (
    length(id) = 36
    AND id GLOB '[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]-[0-9a-f][0-9a-f][0-9a-f][0-9a-f]-[0-9a-f][0-9a-f][0-9a-f][0-9a-f]-[0-9a-f][0-9a-f][0-9a-f][0-9a-f]-[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]'
  ),
  occurred_at TEXT NOT NULL CHECK (
    length(occurred_at) = 20
    AND occurred_at GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]Z'
  ),
  actor_user_id TEXT REFERENCES users(id),
  action TEXT NOT NULL CHECK (
    action IN (
      'auth.login',
      'auth.logout',
      'auth.onboard',
      'resident.deleted',
      'resident.created',
      'resident.updated',
      'resident.suspended',
      'resident.reinstated',
      'hall_pass.reissued',
      'staff.created',
      'staff.updated',
      'user.password_reset',
      'room.created',
      'room.updated',
      'block.created',
      'block.updated',
      'destination.created',
      'destination.updated',
      'settings.updated',
      'outing.planned',
      'outing.updated',
      'outing.cancelled',
      'outing.exit',
      'outing.return',
      'permission.submitted',
      'permission.updated',
      'permission.cancelled',
      'permission.approved',
      'permission.rejected',
      'permission.expired',
      'guest_stay.submitted',
      'guest_stay.cancelled',
      'guest_stay.edited',
      'guest_stay.approved',
      'guest_stay.rejected',
      'guest_stay.payment_marked',
      'guest_stay.payment_evidence_uploaded',
      'guest_stay.payment_evidence_cleared',
      'guest_stay.arrived',
      'guest_stay.departed',
      'sms.late_notice',
      'sms.return_notice',
      'sms.third_late',
      'sms.permission_approved',
      'sms.guest_digest'
    )
  ),
  entity_type TEXT NOT NULL CHECK (
    entity_type IN (
      'person',
      'resident',
      'staff',
      'room',
      'block',
      'destination',
      'settings',
      'outing',
      'permission',
      'guest_stay',
      'guardian_message',
      'hall_pass'
    )
  ),
  entity_id TEXT NOT NULL CHECK (length(trim(entity_id)) > 0),
  summary TEXT NOT NULL CHECK (length(trim(summary)) > 0),
  detail TEXT CHECK (detail IS NULL OR length(trim(detail)) > 0)
) STRICT;

INSERT INTO audit_log_new (
  id, occurred_at, actor_user_id, action, entity_type, entity_id, summary, detail
)
SELECT id, occurred_at, actor_user_id, action, entity_type, entity_id, summary, detail
FROM audit_log;

DROP TABLE audit_log;
ALTER TABLE audit_log_new RENAME TO audit_log;

CREATE INDEX audit_log_occurred_at ON audit_log (occurred_at);

CREATE TRIGGER audit_log_no_update
BEFORE UPDATE ON audit_log
BEGIN
  SELECT RAISE(ABORT, 'an audit log entry is not edited');
END;

CREATE TRIGGER audit_log_no_delete
BEFORE DELETE ON audit_log
BEGIN
  SELECT RAISE(ABORT, 'an audit log entry is not deleted');
END;

PRAGMA foreign_keys=ON;
