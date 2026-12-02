import { describe, expect, it } from "@jest/globals";

import { identityDocumentForm } from "@/identity-document";

const FILE = { uri: "file:///student-id.jpg", name: "student-id.jpg", type: "image/jpeg" };

describe("identityDocumentForm", () => {
  it("sends the document, the kind, and the trimmed note", () => {
    const form = identityDocumentForm(FILE, "student_id", "  Front  ");
    expect(form.get("kind")).toBe("student_id");
    expect(form.get("note")).toBe("Front");
    expect(form.has("document")).toBe(true);
  });

  it("leaves a blank note out", () => {
    const form = identityDocumentForm(FILE, "student_id", "   ");
    expect(form.has("note")).toBe(false);
    expect(form.has("document")).toBe(true);
  });
});
