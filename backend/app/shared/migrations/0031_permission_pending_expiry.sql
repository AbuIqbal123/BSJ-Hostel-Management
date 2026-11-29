-- A waiting permission can expire when its departure has passed.
-- That row has no decider. An approved permission that expires still names one.

PRAGMA foreign_keys=OFF;

CREATE TABLE permissions_new (
  id TEXT PRIMARY KEY CHECK (
    length(id) = 36
    AND id GLOB '[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]-[0-9a-f][0-9a-f][0-9a-f][0-9a-f]-[0-9a-f][0-9a-f][0-9a-f][0-9a-f]-[0-9a-f][0-9a-f][0-9a-f][0-9a-f]-[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f]'
  ),
  resident_id TEXT NOT NULL REFERENCES residents(user_id),
  type TEXT NOT NULL CHECK (type IN ('late_night', 'home_going')),
  status TEXT NOT NULL DEFAULT 'pending' CHECK (
    status IN ('pending', 'approved', 'rejected', 'cancelled', 'in_use', 'completed', 'expired')
  ),
  short_place TEXT NOT NULL CHECK (length(trim(short_place)) > 0),
  destination_detail TEXT CHECK (destination_detail IS NULL OR length(trim(destination_detail)) > 0),
  address TEXT CHECK (address IS NULL OR length(trim(address)) > 0),
  reason TEXT NOT NULL CHECK (length(trim(reason)) > 0),
  departure_at TEXT NOT NULL CHECK (
    length(departure_at) = 20
    AND departure_at GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]Z'
  ),
  expected_return_at TEXT NOT NULL CHECK (
    length(expected_return_at) = 20
    AND expected_return_at GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]Z'
  ),
  decided_by TEXT REFERENCES users(id),
  decided_at TEXT CHECK (
    decided_at IS NULL
    OR (
      length(decided_at) = 20
      AND decided_at GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]Z'
    )
  ),
  decision_note TEXT CHECK (decision_note IS NULL OR length(trim(decision_note)) > 0),
  created_at TEXT NOT NULL CHECK (
    length(created_at) = 20
    AND created_at GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]Z'
  ),
  updated_at TEXT NOT NULL CHECK (
    length(updated_at) = 20
    AND updated_at GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]Z'
  ),
  CHECK (expected_return_at > departure_at),
  CHECK (
    (type = 'home_going' AND address IS NOT NULL AND destination_detail IS NULL)
    OR (type = 'late_night' AND address IS NULL)
  ),
  CHECK ((decided_by IS NULL) = (decided_at IS NULL)),
  CHECK (
    (status = 'pending' AND decided_by IS NULL)
    OR status = 'cancelled'
    OR (status = 'expired' AND decided_by IS NULL)
    OR (
      status IN ('approved', 'rejected', 'in_use', 'completed', 'expired')
      AND decided_by IS NOT NULL
    )
  )
) STRICT;

INSERT INTO permissions_new (
  id, resident_id, type, status, short_place, destination_detail, address, reason,
  departure_at, expected_return_at, decided_by, decided_at, decision_note,
  created_at, updated_at
)
SELECT
  id, resident_id, type, status, short_place, destination_detail, address, reason,
  departure_at, expected_return_at, decided_by, decided_at, decision_note,
  created_at, updated_at
FROM permissions;

DROP TRIGGER IF EXISTS outings_permission_type_insert;
DROP TRIGGER IF EXISTS outings_permission_type_update;

DROP TABLE permissions;
ALTER TABLE permissions_new RENAME TO permissions;

CREATE TRIGGER outings_permission_type_insert
BEFORE INSERT ON outings
FOR EACH ROW
WHEN NEW.permission_id IS NOT NULL
AND (
  SELECT type FROM permissions WHERE id = NEW.permission_id
) IS NOT NEW.type
BEGIN
  SELECT RAISE(ABORT, 'the permission type matches the outing type');
END;

CREATE TRIGGER outings_permission_type_update
BEFORE UPDATE OF permission_id, type ON outings
FOR EACH ROW
WHEN NEW.permission_id IS NOT NULL
AND (
  SELECT type FROM permissions WHERE id = NEW.permission_id
) IS NOT NEW.type
BEGIN
  SELECT RAISE(ABORT, 'the permission type matches the outing type');
END;

CREATE INDEX permissions_status_created
  ON permissions (status, created_at);

CREATE INDEX permissions_resident_created
  ON permissions (resident_id, created_at);

CREATE INDEX permissions_created_at ON permissions (created_at);

CREATE TRIGGER permissions_no_delete
BEFORE DELETE ON permissions
BEGIN
  SELECT RAISE(ABORT, 'a permission is not deleted');
END;

CREATE TRIGGER permissions_decider_insert
BEFORE INSERT ON permissions
FOR EACH ROW
WHEN NEW.decided_by IS NOT NULL
AND (
  SELECT role FROM users WHERE id = NEW.decided_by
) NOT IN ('warden', 'provost')
BEGIN
  SELECT RAISE(ABORT, 'a warden or the provost decides a permission');
END;

CREATE TRIGGER permissions_decider_update
BEFORE UPDATE OF decided_by ON permissions
FOR EACH ROW
WHEN NEW.decided_by IS NOT NULL
AND (
  SELECT role FROM users WHERE id = NEW.decided_by
) NOT IN ('warden', 'provost')
BEGIN
  SELECT RAISE(ABORT, 'a warden or the provost decides a permission');
END;
