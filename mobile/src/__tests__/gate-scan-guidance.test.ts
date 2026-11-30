import { describe, expect, it } from "@jest/globals";

import { readScan, scanGuidance, scanRefusal } from "@/staff-gate";

describe("gate scan refusal guidance", () => {
  it("tells staff what to do for each refusal code", () => {
    expect(scanGuidance("unknown_hall_pass")).toBe(
      "Ask her to show the pass on her phone again. Check it is her current pass. A reissued pass stops the old one working. If it still fails, send her to the Hall Office. Do not let her out or in.",
    );
    expect(scanGuidance("resident_suspended")).toBe("No exit. But if she is outside, scan her back in.");
    expect(scanGuidance("duplicate_scan")).toBe("Do nothing. Do not scan again. It is already recorded.");
    expect(scanGuidance("open_outing_exists")).toBe("Do not record an exit. Send her to the Hall Office.");
    expect(scanGuidance("no_outing_planned")).toBe(
      "She must plan the outing in the app first (or get a permission), then come back to the gate.",
    );
    expect(scanGuidance("outing_not_yet_open")).toBe(
      "Ask her to come back at that time. Her phone shows the exact time.",
    );
    expect(scanGuidance("permission_not_yet_valid")).toBe(
      "Ask her to come back at that time. Her phone shows the exact time.",
    );
    expect(scanGuidance("outside_ordinary_hours")).toBe(
      "She needs a late-night or home-going permission for this trip.",
    );
    expect(scanGuidance("return_already_planned")).toBe("Ask her to choose a different return time");
  });

  it("stays quiet for an unknown code or no code", () => {
    expect(scanGuidance("something_else")).toBeNull();
    expect(scanGuidance(null)).toBeNull();
  });

  it("carries the guidance on a refusal result", () => {
    const result = scanRefusal("That hall pass was not recognised.", "unknown_hall_pass", null);
    expect(result.kind).toBe("refused");
    expect(result.reason).toBe("That hall pass was not recognised");
    expect(result.guidance).toBe(
      "Ask her to show the pass on her phone again. Check it is her current pass. A reissued pass stops the old one working. If it still fails, send her to the Hall Office. Do not let her out or in.",
    );
  });

  it("carries no guidance when the refusal has no code", () => {
    const result = scanRefusal("The hall could not read that scan", null, null);
    expect(result.kind).toBe("refused");
    expect(result.guidance).toBe("");
  });

  it("says a late return is recorded and her guardian has been told", () => {
    const result = readScan({
      outcome: "return_recorded",
      full_name: "Asha",
      room_label: "A-1",
      return_record: {
        return_timeliness: "late",
        minutes_late: 45,
        expected_return_at: "2026-11-05T18:30:00+05:30",
        returned_at: "2026-11-05T19:15:00+05:30",
      },
    });
    expect(result?.kind).toBe("return");
    expect(result?.guidance).toBe("Let her in. Late is recorded automatically. Do not turn her away.");
  });

  it("says nothing extra on an on-time return", () => {
    const result = readScan({
      outcome: "return_recorded",
      full_name: "Asha",
      room_label: "A-1",
      return_record: {
        return_timeliness: "on_time",
        minutes_late: 0,
        expected_return_at: "2026-11-05T18:30:00+05:30",
        returned_at: "2026-11-05T18:00:00+05:30",
      },
    });
    expect(result?.kind).toBe("return");
    expect(result?.guidance).toBe("");
  });
});
