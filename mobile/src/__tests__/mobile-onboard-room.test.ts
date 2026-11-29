import { describe, expect, it } from "@jest/globals";

import {
  ROOM_FULL_MESSAGE,
  SIGNUP_LAST_STEP,
  SIGNUP_STEPS,
  canShowSignupStep,
  identityStepError,
  signupContinueAction,
  signupRecovery,
  walkSignupPages,
} from "@/onboard-room";

describe("signupRecovery", () => {
  it("sends a full room back to the room step and asks for a fresh list", () => {
    expect(signupRecovery(ROOM_FULL_MESSAGE)).toEqual({
      step: SIGNUP_LAST_STEP,
      refetchRooms: true,
    });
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

describe("signup pages", () => {
  it("walks all four pages to the submit step", () => {
    expect(SIGNUP_STEPS).toEqual([0, 1, 2, 3]);
    expect(walkSignupPages()).toEqual([0, 1, 2, 3]);
    expect(signupContinueAction(SIGNUP_LAST_STEP)).toBe("submit");
    expect(canShowSignupStep(SIGNUP_LAST_STEP, 2)).toBe(true);
    expect(canShowSignupStep(SIGNUP_LAST_STEP + 1, SIGNUP_LAST_STEP)).toBe(false);
  });
});

describe("identityStepError", () => {
  it("asks for the student ID file and caps the note", () => {
    expect(identityStepError(false, "")).toBe("Upload your student ID");
    expect(identityStepError(true, "x".repeat(201))).toBe("Keep the note to 200 characters");
    expect(identityStepError(true, "  front  ")).toBeNull();
  });
});
