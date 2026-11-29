import { describe, expect, it } from "@jest/globals";

import { ROOM_FULL_MESSAGE, identityStepError, signupRecovery } from "@/onboard-room";

describe("signupRecovery", () => {
  it("sends a full room back to the room step and asks for a fresh list", () => {
    expect(signupRecovery(ROOM_FULL_MESSAGE)).toEqual({ step: 3, refetchRooms: true });
  });

  it("sends a taken enrolment back to the first step without reloading rooms", () => {
    expect(signupRecovery("That enrolment number is already an account")).toEqual({
      step: 0,
      refetchRooms: false,
    });
  });

  it("leaves any other refusal on the step she submitted", () => {
    expect(signupRecovery("The hall could not be reached")).toBeNull();
  });
});

describe("identityStepError", () => {
  it("asks for a label, then a file, and caps the note", () => {
    expect(identityStepError(null, false, "")).toBe("Choose Aadhaar, a student ID, or a passport");
    expect(identityStepError("aadhaar", false, "")).toBe("Add a photo or a PDF");
    expect(identityStepError("aadhaar", true, "x".repeat(201))).toBe("Keep the note to 200 characters");
    expect(identityStepError("student_id", true, "  front  ")).toBeNull();
  });
});
