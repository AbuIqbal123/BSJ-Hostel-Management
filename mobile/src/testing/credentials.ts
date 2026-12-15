/**
 * Runtime password for a test account, the same for one label within a run.
 * Meets the hall character rules. Mirrors backend role_credential(): tests
 * never write a password out.
 */
const credentials = new Map<string, string>();

export function testPassword(label = "fixture"): string {
  let value = credentials.get(label);
  if (value === undefined) {
    value = `Fx-${label}-${globalThis.crypto.randomUUID().slice(0, 8)}!9`;
    credentials.set(label, value);
  }
  return value;
}
