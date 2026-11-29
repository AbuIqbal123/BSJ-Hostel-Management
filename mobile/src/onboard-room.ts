/** Where signup sends her after the hall refuses the form. */

export const ROOM_FULL_MESSAGE = "This room already has as many residents as it has beds";

const ENROLMENT_TAKEN = "That enrolment number is already an account";

/** Person → student ID → guardian → room. Derive the last index from this list. */
export const SIGNUP_STEPS = [0, 1, 2, 3] as const;
export const SIGNUP_LAST_STEP = SIGNUP_STEPS[SIGNUP_STEPS.length - 1];

export type SignupRecovery = {
  step: 0 | typeof SIGNUP_LAST_STEP;
  refetchRooms: boolean;
};

/** Whether the signup pager may move to this step. */
export function canShowSignupStep(next: number, current: number): boolean {
  return next !== current && next >= 0 && next <= SIGNUP_LAST_STEP;
}

/**
 * After the current step is valid, what Continue does.
 * Steps before the last advance; the last step submits.
 */
export function signupContinueAction(step: number): "advance" | "submit" | null {
  if (step < 0 || step > SIGNUP_LAST_STEP) {
    return null;
  }
  return step === SIGNUP_LAST_STEP ? "submit" : "advance";
}

/** Every page from person through room, ending on the submit step. */
export function walkSignupPages(): number[] {
  const pages: number[] = [];
  let step = 0;
  while (signupContinueAction(step) === "advance") {
    pages.push(step);
    const next = step + 1;
    if (!canShowSignupStep(next, step)) {
      throw new Error(`signup blocked advancing from step ${step}`);
    }
    step = next;
  }
  pages.push(step);
  return pages;
}

export function signupRecovery(message: string): SignupRecovery | null {
  if (message === ENROLMENT_TAKEN) {
    return { step: 0, refetchRooms: false };
  }
  if (message === ROOM_FULL_MESSAGE) {
    return { step: SIGNUP_LAST_STEP, refetchRooms: true };
  }
  return null;
}

/** Signup identity is always a student ID. She stays until a prepared file is here. */
export function identityStepError(hasFile: boolean, note: string): string | null {
  if (!hasFile) {
    return "Upload your student ID";
  }
  if (note.trim().length > 200) {
    return "Keep the note to 200 characters";
  }
  return null;
}
