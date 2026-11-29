import { describe, expect, it } from "@jest/globals";

import { splitOutLists, type OutRow } from "@/staff";

function row(id: string, kind: OutRow["kind"] = "ordinary"): OutRow {
  return {
    id,
    name: id,
    room: "B-204",
    place: "Library",
    backBy: "6:30 PM",
    late: false,
    sortKey: "2026-09-30T12:30:00Z",
    kind,
    block: "Block-B",
  };
}

describe("splitOutLists", () => {
  it("keeps a late resident off the ordinary and permission lists", () => {
    const late = { ...row("late-resident", "late_night"), late: true };
    const onTime = row("on-time-permission", "home_going");
    const ordinary = row("ordinary-resident");
    const lists = splitOutLists(
      [ordinary, onTime, late],
      [late],
      [onTime, late],
    );
    expect(lists.late.map((item) => item.id)).toEqual(["late-resident"]);
    expect(lists.permission.map((item) => item.id)).toEqual(["on-time-permission"]);
    expect(lists.ordinary.map((item) => item.id)).toEqual(["ordinary-resident"]);
  });
});
