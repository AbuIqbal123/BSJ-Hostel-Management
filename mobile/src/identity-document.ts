import { errorMessage, hallFetch } from "@/hall-http";
import { transportMessage } from "@/network-state";

export type IdentityKind = "aadhaar" | "student_id" | "passport";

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

/** The document part of a multipart request: the file, its kind, and the note. */
export function identityDocumentForm(
  file: IdentityFile,
  kind: IdentityKind,
  note: string,
): FormData {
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
  const form = identityDocumentForm(file, kind, note);
  try {
    const response = await hallFetch("/api/v1/me/identity-document", {
      method: "POST",
      headers: { Authorization: `Bearer ${accessToken}` },
      body: form,
    });
    if (response.ok) {
      return null;
    }
    return await errorMessage(response);
  } catch (error) {
    return transportMessage(error);
  }
}
