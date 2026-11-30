/** Receipt rules for a guest payment. File kind and size live in upload-file. */

import { record, text, type Json } from "@/json";
import { pageQuery } from "@/list-page";
import { EMPTY_FILE, MAX_UPLOAD_BYTES, displayName } from "@/upload-file";

export { EMPTY_FILE, displayName };
export {
  PHOTO_TOO_LARGE,
  PHOTO_UNREADABLE,
  UNSUPPORTED_FILE,
  contentType,
  evidenceKind,
  type EvidenceKind,
} from "@/upload-file";

export const MAX_EVIDENCE_BYTES = MAX_UPLOAD_BYTES;

export const PDF_TOO_LARGE =
  "That file is too large. Take a photo of the receipt instead or choose a smaller PDF.";
export const PAYMENT_LOCKED = "Payment cannot change after arrival";
export const CLOSED_STAY = "Payment cannot change on a closed stay";
export const NOTE_REQUIRED = "A note is required to mark this paid";

export type PaymentCard = {
  id: string;
  guestName: string;
  hostName: string;
  hostRoom: string;
  start: string;
  end: string;
  paymentStatus: "paid" | "unpaid";
  bucket: string;
};

export type PaymentStay = PaymentCard & {
  status: string;
  note: string;
  arrivedAt: string | null;
  evidenceName: string | null;
  evidenceType: string | null;
};

export function paymentLabel(status: "paid" | "unpaid"): "Paid" | "Not paid" {
  return status === "paid" ? "Paid" : "Not paid";
}

/**
 * Sheet owns the receipt image and filename. The upload control only opens the
 * picker, so it must not get previewUri or fileName or the preview appears twice.
 */
export function paymentUploadControl(hasDraft: boolean): {
  label: string;
  fileName: null;
  previewUri: null;
} {
  return {
    label: hasDraft ? "Replace receipt" : "Add receipt",
    fileName: null,
    previewUri: null,
  };
}

/**
 * Staff Guest payments list path for `GET /api/v1/guest-stays`.
 * Do not send `bucket=approved`: `approved` is a stay status, not a GuestBucket.
 * Omitting `bucket` returns every non-terminal stay (pending and approved included).
 */
export function paymentsListPath(offset: number, q: string): string {
  const search = new URLSearchParams(pageQuery(offset));
  const needle = q.trim().slice(0, 80);
  if (needle) {
    search.set("q", needle);
  }
  return `/guest-stays?${search.toString()}`;
}

export function lockCopy(stay: { status: string; arrivedAt: string | null }): string | null {
  if (stay.arrivedAt !== null) {
    return PAYMENT_LOCKED;
  }
  if (stay.status !== "pending" && stay.status !== "approved") {
    return CLOSED_STAY;
  }
  return null;
}

export function pdfDecision(bytes: number): string | null {
  if (bytes <= 0) {
    return EMPTY_FILE;
  }
  if (bytes > MAX_UPLOAD_BYTES) {
    return PDF_TOO_LARGE;
  }
  return null;
}

export type UploadPurpose = "receipt" | "identity";

/** The name sent with the file. Receipt JPEGs stay receipt.jpg; ID docs keep a readable leaf. */
export function uploadName(
  kind: "jpeg" | "pdf",
  original: string,
  purpose: UploadPurpose = "receipt",
): string {
  if (purpose === "identity") {
    if (kind === "jpeg") {
      const leaf = displayName(original, "ID document.jpg");
      const stem = leaf.replace(/\.[^.]+$/, "").trim() || "ID document";
      return `${stem}.jpg`;
    }
    const name = displayName(original, "ID document.pdf");
    return name.toLowerCase().endsWith(".pdf") ? name : "ID document.pdf";
  }
  if (kind === "jpeg") {
    return "receipt.jpg";
  }
  const name = displayName(original, "receipt.pdf");
  return name.toLowerCase().endsWith(".pdf") ? name : "receipt.pdf";
}

function card(item: Json): PaymentCard | null {
  const payment = item.payment_status;
  if (payment !== "paid" && payment !== "unpaid") {
    return null;
  }
  const id = text(item.id);
  const guestName = text(item.guest_name);
  const hostName = text(item.host_name);
  const hostRoom = text(item.host_room_label);
  const start = text(item.guest_start_date);
  const end = text(item.guest_end_date);
  const bucket = text(item.bucket);
  if (!id || !guestName || !hostName || !hostRoom || !start || !end || !bucket) {
    return null;
  }
  return { id, guestName, hostName, hostRoom, start, end, paymentStatus: payment, bucket };
}

export function readPaymentPage(value: unknown): { items: PaymentCard[]; total: number } | null {
  const body = record(value);
  if (!body || !Array.isArray(body.items)) {
    return null;
  }
  const items: PaymentCard[] = [];
  for (const item of body.items) {
    const row = record(item);
    const parsed = row ? card(row) : null;
    if (!parsed) {
      return null;
    }
    items.push(parsed);
  }
  const total = typeof body.total === "number" ? body.total : items.length;
  return { items, total };
}

export function readPaymentStay(value: unknown): PaymentStay | null {
  const body = record(value);
  const base = body ? card(body) : null;
  const status = body ? text(body.status) : null;
  if (!body || !base || !status) {
    return null;
  }
  const note = body.payment_note;
  const arrived = body.arrived_at;
  const evidenceName = body.payment_evidence_original_name;
  const evidenceType = body.payment_evidence_content_type;
  if (
    (note !== null && typeof note !== "string") ||
    (arrived !== null && typeof arrived !== "string" && arrived !== undefined) ||
    (evidenceName !== null && typeof evidenceName !== "string" && evidenceName !== undefined) ||
    (evidenceType !== null && typeof evidenceType !== "string" && evidenceType !== undefined)
  ) {
    return null;
  }
  return {
    ...base,
    status,
    note: typeof note === "string" ? note : "",
    arrivedAt: typeof arrived === "string" ? arrived : null,
    evidenceName: typeof evidenceName === "string" ? evidenceName : null,
    evidenceType: typeof evidenceType === "string" ? evidenceType : null,
  };
}
