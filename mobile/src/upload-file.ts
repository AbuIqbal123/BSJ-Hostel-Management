/** Kind and size of a file the hall will store. Images are converted before upload. */

export const MAX_UPLOAD_BYTES = 2 * 1024 * 1024;

export const UNSUPPORTED_FILE = "Choose a photo or a PDF";
export const PHOTO_TOO_LARGE = "That photo is still too large. Choose a smaller one";
export const EMPTY_FILE = "That file is empty";
export const PHOTO_UNREADABLE = "That photo could not be read";

export type EvidenceKind = "jpeg" | "png" | "pdf" | "convert" | "unsupported";

export function evidenceKind(contentType: string | null, filename: string): EvidenceKind {
  const type = (contentType ?? "").toLowerCase().split(";")[0]?.trim() ?? "";
  const name = filename.toLowerCase();
  if (type === "application/pdf" || name.endsWith(".pdf")) {
    return "pdf";
  }
  if (type === "image/png" || (type === "" && name.endsWith(".png"))) {
    return "png";
  }
  if (
    type === "image/jpeg" ||
    type === "image/jpg" ||
    (type === "" && (name.endsWith(".jpg") || name.endsWith(".jpeg")))
  ) {
    return "jpeg";
  }
  if (
    type === "image/heic" ||
    type === "image/heif" ||
    name.endsWith(".heic") ||
    name.endsWith(".heif") ||
    type.startsWith("image/")
  ) {
    return "convert";
  }
  return "unsupported";
}

export function displayName(filename: string, fallback: string): string {
  const base = filename.split(/[/\\]/).pop()?.replaceAll("\0", "").trim() ?? "";
  const cut = base.slice(0, 255);
  return cut.length > 0 ? cut : fallback;
}

export function contentType(kind: "jpeg" | "pdf"): "image/jpeg" | "application/pdf" {
  return kind === "jpeg" ? "image/jpeg" : "application/pdf";
}
