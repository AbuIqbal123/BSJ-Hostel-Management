import { errorMessage, hallFetch } from "@/hall-http";
import { transportMessage } from "@/network-state";

export type IdentityKind = "aadhaar" | "student_id" | "passport";

/** The hall's error code when a resident has no identity document stored. */
export const IDENTITY_DOCUMENT_REQUIRED_CODE = "identity_document_required";

/** The prompt shown when a resident with no document reaches Home or Profile. */
export const IDENTITY_DOCUMENT_REQUIRED_MESSAGE = "Upload your student ID to use the hall.";

export function isIdentityDocumentRequired(code: string | null): boolean {
  return code === IDENTITY_DOCUMENT_REQUIRED_CODE;
}

export const IDENTITY_KINDS: { id: IdentityKind; label: string }[] = [
  { id: "aadhaar", label: "Aadhaar" },
  { id: "student_id", label: "Student ID" },
  { id: "passport", label: "Passport" },
];

export function identityKindLabel(kind: string): string {
  return IDENTITY_KINDS.find((item) => item.id === kind)?.label ?? kind;
}

export type IdentityFile = {
  uri: string;
  name: string;
  type: string;
};

/** The multipart body for resident identity document requests. */
export function identityDocumentForm(file: IdentityFile, kind: IdentityKind, note: string): FormData {
  const form = new FormData();
  form.append("document", { uri: file.uri, name: file.name, type: file.type } as unknown as Blob);
  form.append("kind", kind);
  const trimmed = note.trim();
  if (trimmed.length > 0) {
    form.append("note", trimmed);
  }
  return form;
}

/** Upload before the session is stored, so Home does not open without the file. */
export async function uploadOwnIdentityDocument(
  accessToken: string,
  file: IdentityFile,
  kind: IdentityKind,
  note: string,
): Promise<string | null> {
  try {
    const response = await hallFetch("/api/v1/me/identity-document", {
      method: "POST",
      headers: { Authorization: `Bearer ${accessToken}` },
      body: identityDocumentForm(file, kind, note),
    });
    if (response.ok) {
      return null;
    }
    return await errorMessage(response);
  } catch (error) {
    return transportMessage(error);
  }
}
