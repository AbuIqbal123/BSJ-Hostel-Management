-- Performance indexes for register, gate, audit, guardian SMS, and resident queries.
-- Keeps all existing indexes intact.

CREATE INDEX audit_log_entity_occurred ON audit_log (entity_type, entity_id, occurred_at DESC, id DESC);
CREATE INDEX audit_log_occurred_id ON audit_log (occurred_at DESC, id DESC);
CREATE INDEX guardian_messages_created_at ON guardian_messages (created_at DESC, id DESC);
CREATE INDEX guardian_messages_digest
  ON guardian_messages (notice_type, status, digest_hall_date, created_at)
  WHERE notice_type = 'guest_digest';
CREATE INDEX guest_stays_arrived_at ON guest_stays (arrived_at DESC, id DESC) WHERE arrived_at IS NOT NULL;
CREATE INDEX guest_stays_departed_at ON guest_stays (departed_at DESC, id DESC) WHERE departed_at IS NOT NULL;
CREATE INDEX guest_stays_host_end_date ON guest_stays (host_resident_id, guest_end_date DESC, id DESC);
CREATE INDEX guest_stays_open_in_hall
  ON guest_stays (guest_end_date)
  WHERE arrived_at IS NOT NULL AND departed_at IS NULL;
CREATE INDEX guest_stays_pending_uploaded
  ON guest_stays (created_at DESC, id DESC)
  WHERE status = 'pending' AND guest_identity_uploaded_at IS NOT NULL;
CREATE INDEX guest_stays_status_decided
  ON guest_stays (status, decided_at, id)
  WHERE status IN ('approved', 'departed') AND decided_at IS NOT NULL;
CREATE INDEX outings_exited_at ON outings (exited_at DESC, id DESC) WHERE exited_at IS NOT NULL;
CREATE INDEX outings_grace_ends_at_outside
  ON outings (grace_ends_at, expected_return_at, id)
  WHERE status = 'outside';
CREATE INDEX outings_late_past_expected
  ON outings (expected_return_at DESC, id DESC)
  WHERE status = 'returned' AND returned_at > grace_ends_at;
CREATE INDEX outings_late_past_grace
  ON outings (grace_ends_at, id)
  WHERE status = 'returned' AND returned_at > grace_ends_at;
CREATE INDEX outings_permission_id ON outings (permission_id) WHERE permission_id IS NOT NULL;
CREATE INDEX outings_resident_exited ON outings (resident_id, exited_at DESC, id DESC) WHERE exited_at IS NOT NULL;
CREATE INDEX outings_resident_returned ON outings (resident_id, returned_at DESC, id DESC) WHERE returned_at IS NOT NULL;
CREATE INDEX outings_resident_status_expected ON outings (resident_id, status, expected_return_at, id);
CREATE INDEX outings_returned_at ON outings (returned_at DESC, id DESC) WHERE returned_at IS NOT NULL;
CREATE INDEX permissions_active_expiry
  ON permissions (status, type, departure_at, expected_return_at)
  WHERE status IN ('pending', 'approved');
CREATE INDEX permissions_resident_status_created
  ON permissions (resident_id, status, created_at DESC, id DESC);
CREATE INDEX resident_notifications_resident_kind
  ON resident_notifications (resident_id, kind, record_id);
CREATE INDEX resident_notifications_resident_unread
  ON resident_notifications (resident_id, created_at)
  WHERE read_at IS NULL;
CREATE INDEX residents_presence_outside ON residents (presence, user_id) WHERE presence = 'outside';
CREATE INDEX residents_room_id ON residents (room_id, user_id);
CREATE INDEX sessions_user_live ON sessions (user_id) WHERE revoked_at IS NULL;
CREATE INDEX users_role_status_name ON users (role, status, full_name COLLATE NOCASE, id);
