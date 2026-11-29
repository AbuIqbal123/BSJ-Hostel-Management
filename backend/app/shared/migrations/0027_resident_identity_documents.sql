-- Resident identity document. Metadata stays on residents so a list never
-- joins the blob. Existing rows have no document; the gate treats that as missing.

ALTER TABLE residents ADD COLUMN identity_document_kind TEXT CHECK (
  identity_document_kind IS NULL
  OR identity_document_kind IN ('aadhaar', 'student_id', 'passport')
);

ALTER TABLE residents ADD COLUMN identity_document_note TEXT CHECK (
  identity_document_note IS NULL
  OR (
    length(identity_document_note) BETWEEN 1 AND 200
    AND length(trim(identity_document_note)) > 0
  )
);

ALTER TABLE residents ADD COLUMN identity_document_original_name TEXT CHECK (
  identity_document_original_name IS NULL
  OR length(identity_document_original_name) BETWEEN 1 AND 255
);

ALTER TABLE residents ADD COLUMN identity_document_content_type TEXT CHECK (
  identity_document_content_type IS NULL
  OR identity_document_content_type IN ('image/jpeg', 'image/png', 'application/pdf')
);

ALTER TABLE residents ADD COLUMN identity_document_uploaded_at TEXT CHECK (
  identity_document_uploaded_at IS NULL
  OR (
    length(identity_document_uploaded_at) = 20
    AND identity_document_uploaded_at GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]T[0-9][0-9]:[0-9][0-9]:[0-9][0-9]Z'
  )
);

ALTER TABLE residents ADD COLUMN identity_document_uploaded_by TEXT CHECK (
  identity_document_uploaded_by IS NULL
  OR length(trim(identity_document_uploaded_by)) > 0
);

CREATE TABLE resident_identity_documents (
  resident_user_id TEXT PRIMARY KEY REFERENCES residents(user_id),
  content BLOB NOT NULL CHECK (length(content) BETWEEN 1 AND 2097152),
  size_bytes INTEGER NOT NULL CHECK (size_bytes = length(content))
) STRICT;
