/** Relation choices for the guest stay form. */

export const OTHER_RELATION = "Other";

export const GUEST_RELATIONS = [
  "Mother",
  "Father",
  "Sister",
  "Brother",
  "Guardian",
  "Aunt",
  "Uncle",
  "Cousin",
  "Grandmother",
  "Grandfather",
  OTHER_RELATION,
] as const;

export function guestRelationFields(relation: string): { id: string; other: string } {
  if (relation !== OTHER_RELATION && (GUEST_RELATIONS as readonly string[]).includes(relation)) {
    return { id: relation, other: "" };
  }
  return { id: OTHER_RELATION, other: relation };
}

/** What is still missing before a guest stay can be submitted with an identity document. */
export function guestIdentityMissing(kind: string | null, hasFile: boolean): string | null {
  if (!kind) {
    return "Choose Aadhaar, a student ID, or a passport";
  }
  if (!hasFile) {
    return "Choose the guest's identity document";
  }
  return null;
}
