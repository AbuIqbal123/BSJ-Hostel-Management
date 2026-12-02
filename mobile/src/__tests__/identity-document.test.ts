import { describe, expect, it, jest } from "@jest/globals";

import {
  IDENTITY_DOCUMENT_REQUIRED_CODE,
  identityDocumentForm,
  isIdentityDocumentRequired,
} from "@/identity-document";

const file = { uri: "file:///student-id.jpg", name: "student-id.jpg", type: "image/jpeg" };

describe("isIdentityDocumentRequired", () => {
  it("names the hall's code for a resident with no identity document", () => {
    expect(IDENTITY_DOCUMENT_REQUIRED_CODE).toBe("identity_document_required");
  });

  it("matches only that code", () => {
    expect(isIdentityDocumentRequired("identity_document_required")).toBe(true);
    expect(isIdentityDocumentRequired(null)).toBe(false);
    expect(isIdentityDocumentRequired("forbidden")).toBe(false);
    expect(isIdentityDocumentRequired("")).toBe(false);
  });
});

describe("identityDocumentForm", () => {
  it("sends the document, the kind, and a trimmed note", () => {
    const form = identityDocumentForm(file, "student_id", "  Front  ");
    expect(form.has("document")).toBe(true);
    expect(form.get("kind")).toBe("student_id");
    expect(form.get("note")).toBe("Front");
  });

  it("leaves the note out when it is blank", () => {
    const form = identityDocumentForm(file, "student_id", "   ");
    expect(form.has("document")).toBe(true);
    expect(form.get("kind")).toBe("student_id");
    expect(form.has("note")).toBe(false);
  });

  it("attaches a bytes()-capable file part for Expo fetch instead of a legacy uri object", async () => {
    const sample = new Uint8Array([0xff, 0xd8, 0xff, 0xe0]);
    const readBytes = jest.fn(async () => sample);
    const appendSpy = jest.spyOn(FormData.prototype, "append");
    try {
      identityDocumentForm(file, "student_id", "Front", readBytes);
      const documentCall = appendSpy.mock.calls.find(([field]) => field === "document");
      expect(documentCall).toBeDefined();
      const part = documentCall?.[1] as unknown as {
        name?: unknown;
        type?: unknown;
        bytes?: () => Promise<Uint8Array>;
      };
      expect(typeof part).toBe("object");
      expect(part.name).toBe("student-id.jpg");
      expect(part.type).toBe("image/jpeg");
      expect(typeof part.bytes).toBe("function");
      expect("uri" in part).toBe(false);
      await expect(part.bytes?.()).resolves.toEqual(sample);
      expect(readBytes).toHaveBeenCalledWith(file.uri);
    } finally {
      appendSpy.mockRestore();
    }
  });
});
