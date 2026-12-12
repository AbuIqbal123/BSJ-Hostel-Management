import { describe, expect, it } from "@jest/globals";

import { requestsNote } from "@/staff";

describe("requestsNote", () => {
  it("names permissions and guests, and hides the note when both are zero", () => {
    expect(requestsNote(2, 1)).toBe("2 permissions · 1 guest");
    expect(requestsNote(1, 0)).toBe("1 permission");
    expect(requestsNote(0, 3)).toBe("3 guests");
    expect(requestsNote(0, 0)).toBe("");
  });
});
