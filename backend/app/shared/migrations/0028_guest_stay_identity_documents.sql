-- Guest identity document. Metadata stays on guest_stays so a list never
-- joins the blob. A stay can exist before the file; decisions and arrival wait.

ALTER TABLE guest_stays ADD COLUMN guest_identity_kind TEXT CHECK (
  guest_identity_kind IS NULL
  OR guest_identity_kind IN ('aadhaar', 'student_id', 'passport')
);

ALTER TABLE guest_stays ADD COLUMN guest_identity_note TEXT CHECK (
  guest_identity_note IS NULL
  OR (
    length(guest_identity_note) BETWEEN 1 AND 200
    AND length(trim(guest_identity_note)) > 0
  )
);

ALTER TABLE guest_stays ADD COLUMN guest_identity_original_name TEXT CHECK (
  guest_identity_original_name IS NULL
  OR length(guest_identity_original_name) BETWEEN 1 AND 255
);

ALTER TABLE guest_stays ADD COLUMN guest_identity_content_type TEXT CHECK (
  guest_identity_content_type IS NULL
  OR guest_identity_content_type IN ('image/jpeg', 'image/png', 'application/pdf')
);

ALTER TABLE guest_stays ADD COLUMN guest_identity_uploaded_at TEXT CHECK (
  guest_identity_uploaded_at IS NULL
  OR (
    length(guest_identity_uploaded_at) = 20
    AND guest_identity_uploaded_at GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]Z'
  )
);

ALTER TABLE guest_stays ADD COLUMN guest_identity_uploaded_by TEXT CHECK (
  guest_identity_uploaded_by IS NULL
  OR length(trim(guest_identity_uploaded_by)) > 0
);

CREATE TABLE guest_stay_identity_documents (
  guest_stay_id TEXT PRIMARY KEY REFERENCES guest_stays(id),
  content BLOB NOT NULL CHECK (length(content) BETWEEN 1 AND 2097152),
  size_bytes INTEGER NOT NULL CHECK (size_bytes = length(content))
) STRICT;
