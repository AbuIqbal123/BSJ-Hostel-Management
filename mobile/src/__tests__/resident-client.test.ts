import { describe, expect, it } from "@jest/globals";

import { homePlace, readResidentHome } from "@/resident-client";

const VALID_HOURS = {
  summer_outing_start: "06:00",
  summer_outing_end: "18:30",
  winter_outing_start: "06:00",
  winter_outing_end: "18:30",
  summer_season_start: "04-01",
  winter_season_start: "10-01",
};

describe("readResidentHome wire-format contract", () => {
  it("maps snake_case resident home payloads and optional nulls", () => {
    const parsed = readResidentHome({
      ordinary_outing_active: true,
      ordinary_hours: VALID_HOURS,
      notifications_unread_count: 3,
      upcoming_outings: [],
      current_outing: null,
      resident: {
        full_name: "Aisha Khan",
        enrolment_number: "24-GLLB-118",
        course: null,
        hall_name: "Begum Sultan Jahan Hall",
        block_name: "Block B",
        room_label: "B-204",
        presence: "outside",
        permissions_requested: 2,
        permissions_rejected: 1,
        ordinary_returns: 4,
        late_night_returns: 1,
        home_going_returns: 0,
        guest_stays: 1,
      },
    });

    expect(parsed).not.toBeNull();
    expect(parsed?.fullName).toBe("Aisha Khan");
    expect(parsed?.course).toBeNull();
    expect(parsed?.out).toBe(true);
    expect(parsed?.permissionsRequested).toBe(2);
    expect(parsed?.notificationsUnread).toBe(3);
  });

  it("defaults invalid or non-integer counts to 0 and rejects malformed payloads", () => {
    const parsed = readResidentHome({
      ordinary_outing_active: false,
      ordinary_hours: VALID_HOURS,
      notifications_unread_count: -1,
      resident: {
        full_name: "Aisha Khan",
        presence: "inside",
        permissions_requested: 1.5,
      },
    });
    expect(parsed?.permissionsRequested).toBe(0);
    expect(parsed?.notificationsUnread).toBe(0);
    expect(readResidentHome({ resident: { full_name: "", presence: "inside" } })).toBeNull();
  });
});

describe("homePlace", () => {
  it("names the block and the room on Home", () => {
    expect(homePlace({ blockName: "Block A", roomLabel: "A-1" })).toBe("Block A · Room A-1");
    expect(homePlace({ blockName: null, roomLabel: "A-1" })).toBe("Room A-1");
    expect(homePlace({ blockName: "Block A", roomLabel: "" })).toBe("Block A");
    expect(homePlace({ blockName: null, roomLabel: null })).toBeNull();
  });
});
