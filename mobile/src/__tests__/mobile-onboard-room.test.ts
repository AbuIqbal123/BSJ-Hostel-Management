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
  it("asks for the student ID file and caps the note", () => {
    expect(identityStepError(false, "")).toBe("Upload your student ID");
    expect(identityStepError(true, "x".repeat(201))).toBe("Keep the note to 200 characters");
    expect(identityStepError(true, "  front  ")).toBeNull();
  });
});
