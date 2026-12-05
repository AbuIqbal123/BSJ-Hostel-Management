-- The third-late lookup in guardian_notice_for reads by resident, notice
-- type, and academic year. Without it the register scans guardian_messages
-- for every late resident it shows.

CREATE INDEX guardian_messages_resident_notice_year
  ON guardian_messages (resident_id, notice_type, year_key);
