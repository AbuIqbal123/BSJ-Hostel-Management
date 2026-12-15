import { describe, expect, it } from "@jest/globals";

import { decidesRequests } from "@/staff";

import * as office from "@/office";
import {
  AUDIT_CSV_HEADER,
  LATE_PLACEHOLDERS,
  REGISTER_CSV_HEADER,
  REISSUE_CONFIRM,
  RESET_CONFIRM,
  RETURN_PLACEHOLDERS,
  clockLabel,
  activeFreeTextPlace,
  auditCsv,
  auditExportFileName,
  auditExportQuery,
  canAddFreeTextPlace,
  hiddenFromResidents,
  hoursFromFields,
  hoursPatch,
  noticesPatch,
  canCreateStaff,
  canEditStaff,
  canResetPassword,
  canShowOfficePasswordReset,
  canSuspendAccounts,
  editsHallSettings,
  noticeLabel,
  officeMessage,
  parseClock,
  parseSeason,
  passwordBody,
  readAudit,
  readBlocks,
  readHours,
  readNotices,
  readPage,
  readPlaces,
  readResident,
  readSms,
  readStaffAccount,
  blockRoomsDetail,
  registerCsv,
  registerExportFileName,
  residentCatalog,
  residentPatch,
  runsOffice,
  seasonLabel,
  staffCreate,
  staffPatch,
  templateProblem,
  type HallHours,
  type OfficeResident,
  type ResidentDraft,
} from "@/office";
import { testPassword } from "@/testing/credentials";

const HOURS: HallHours = {
  hallName: "Begum Sultan Jahan Hall",
  universityName: "Aligarh Muslim University",
  timezone: "Asia/Kolkata",
  graceMinutes: 30,
  summerStart: "06:30",
  summerEnd: "18:30",
  winterStart: "06:30",
  winterEnd: "17:30",
  summerSeason: "04-01",
  winterSeason: "10-01",
  permissionLeadMinutes: 30,
  guestMaxDays: 7,
  guestMinLeadDays: 1,
  scanWindowSeconds: 60,
};

const RESIDENT: OfficeResident = {
  id: "11111111-1111-4111-8111-111111111111",
  fullName: "Amina Khan",
  enrolmentNumber: "GK1234",
  course: "MBBS",
  roomId: "22222222-2222-4222-8222-222222222222",
  roomLabel: "B-204",
  phone: "+919811112222",
  guardianName: "Yusuf Khan",
  guardianPhone: "+919876543210",
  status: "active",
  presence: "inside",
};

function draft(over: Partial<ResidentDraft> = {}): ResidentDraft {
  return {
    fullName: RESIDENT.fullName,
    enrolmentNumber: RESIDENT.enrolmentNumber,
    course: RESIDENT.course ?? "",
    roomId: RESIDENT.roomId,
    phone: RESIDENT.phone ?? "",
    guardianName: RESIDENT.guardianName,
    guardianPhone: RESIDENT.guardianPhone,
    status: RESIDENT.status,
    ...over,
  };
}

describe("hall office display", () => {
  it("shows outing hours on a 12-hour clock and seasons as day and month", () => {
    expect(clockLabel("06:30")).toBe("6:30 AM");
    expect(clockLabel("18:30")).toBe("6:30 PM");
    expect(clockLabel("17:30")).toBe("5:30 PM");
    expect(clockLabel("00:00")).toBe("12:00 AM");
    expect(clockLabel("12:00")).toBe("12:00 PM");
    expect(parseClock("6:30 PM")).toBe("18:30");
    expect(parseClock("12:00 AM")).toBe("00:00");
    expect(parseClock("18:30")).toBe("18:30");
    expect(parseClock("13:30 AM")).toBeNull();
    expect(seasonLabel("04-01")).toBe("01 April");
    expect(seasonLabel("10-01")).toBe("01 October");
    expect(parseSeason("01 April")).toBe("04-01");
    expect(parseSeason("1 October")).toBe("10-01");
    expect(parseSeason("02-30")).toBeNull();
  });

  it("keeps inactive destinations in the office list and out of the resident catalog", () => {
    const places = readPlaces({
      items: [
        { id: "a", name: "Library", source: "preset", status: "active" },
        { id: "b", name: "Old market", source: "preset", status: "inactive" },
        { id: "c", name: "Other", source: "custom", status: "active" },
      ],
    });
    expect(places).toHaveLength(3);
    expect(places?.filter(hiddenFromResidents).map((place) => place.name)).toEqual(["Old market"]);
    expect(residentCatalog(places ?? []).map((place) => place.name)).toEqual(["Library", "Other"]);
  });

  it("allows at most one active free-text place on the Destinations form", () => {
    const withOther = readPlaces({
      items: [
        { id: "a", name: "Library", source: "preset", status: "active" },
        { id: "c", name: "Other", source: "custom", status: "active" },
      ],
    });
    expect(activeFreeTextPlace(withOther ?? [])?.name).toBe("Other");
    expect(canAddFreeTextPlace(withOther ?? [])).toBe(false);

    const retiredOther = readPlaces({
      items: [
        { id: "a", name: "Library", source: "preset", status: "active" },
        { id: "c", name: "Other", source: "custom", status: "inactive" },
      ],
    });
    expect(activeFreeTextPlace(retiredOther ?? [])).toBeNull();
    expect(canAddFreeTextPlace(retiredOther ?? [])).toBe(true);

    expect(canAddFreeTextPlace([])).toBe(true);
  });

  it("sends only the hall settings that changed, and never the timezone", () => {
    const next = { ...HOURS, graceMinutes: 45, summerEnd: "18:00" };
    expect(hoursPatch(HOURS, next)).toEqual({ grace_minutes: 45, summer_outing_end: "18:00" });
    const edited = hoursFromFields(HOURS, {
      hallName: HOURS.hallName,
      universityName: HOURS.universityName,
      grace: "45",
      summerStart: "6:30 AM",
      summerEnd: "6:30 PM",
      winterStart: "6:30 AM",
      winterEnd: "5:30 PM",
      summerSeason: "01 April",
      winterSeason: "01 October",
      permissionLead: "30",
      guestMax: "7",
      guestLead: "1",
      scanWindow: "60",
    });
    expect(edited).toMatchObject({ graceMinutes: 45, summerEnd: "18:30", summerSeason: "04-01" });
    expect(
      hoursFromFields(HOURS, {
        hallName: HOURS.hallName,
        universityName: HOURS.universityName,
        grace: "200",
        summerStart: "6:30 AM",
        summerEnd: "6:30 PM",
        winterStart: "6:30 AM",
        winterEnd: "5:30 PM",
        summerSeason: "01 April",
        winterSeason: "01 October",
        permissionLead: "30",
        guestMax: "7",
        guestLead: "1",
        scanWindow: "60",
      }),
    ).toBe("Grace is from 0 to 180 minutes");
    expect(hoursPatch(HOURS, HOURS)).toEqual({});
    expect(readHours({ ...snakeHours(HOURS), timezone: "Asia/Kolkata" })?.timezone).toBe("Asia/Kolkata");
  });

  it("keeps the SMS placeholders and confirms the two destructive actions", () => {
    expect(templateProblem("Hello {resident_name}", LATE_PLACEHOLDERS)).toBe(
      "Keep {room}, {expected_return_local}, {hall_name}",
    );
    expect(templateProblem("", RETURN_PLACEHOLDERS)).toBe("Write the message");
    expect(
      templateProblem(
        "{resident_name} {room} {returned_at_local} {hall_name}",
        RETURN_PLACEHOLDERS,
      ),
    ).toBeNull();
    expect(noticesPatch({ late: "a", back: "b" }, { late: "a", back: "c" })).toEqual({
      return_sms_template: "c",
    });
    expect(REISSUE_CONFIRM.message).toBe("The old QR stops working");
    expect(RESET_CONFIRM.message).toBe("Sessions end");
    expect(REISSUE_CONFIRM.message.endsWith(".")).toBe(false);
    expect(RESET_CONFIRM.message.endsWith(".")).toBe(false);
  });

  it("builds resident and staff writes without keeping a password on the account", () => {
    expect(residentPatch(RESIDENT, draft({ course: "", status: "suspended" }))).toEqual({
      status: "suspended",
    });
    expect(residentPatch(RESIDENT, draft({ fullName: "Other", enrolmentNumber: "99-XX-001", course: "Changed" }))).toEqual(
      {},
    );
    expect(residentPatch(RESIDENT, draft())).toEqual({});
    expect(residentPatch(RESIDENT, draft({ phone: "" }))).toBe("Enter her phone: +91 and 10 digits");
    expect(residentPatch(RESIDENT, draft({ phone: "+447911123456" }))).toBe("Enter her phone: +91 and 10 digits");
    expect(residentPatch(RESIDENT, draft({ guardianPhone: "+447911123456" }))).toBe(
      "Enter the guardian phone: +91 and 10 digits",
    );
    expect(residentPatch(RESIDENT, draft({ phone: " +919833334444 " }))).toEqual({ phone: "+919833334444" });
    expect(residentPatch({ ...RESIDENT, phone: null }, draft({ phone: "" }))).toEqual({});
    const account = readResident({
      id: RESIDENT.id,
      full_name: RESIDENT.fullName,
      enrolment_number: RESIDENT.enrolmentNumber,
      course: RESIDENT.course,
      room_id: RESIDENT.roomId,
      room_label: RESIDENT.roomLabel,
      phone: RESIDENT.phone,
      guardian_name: RESIDENT.guardianName,
      guardian_phone: RESIDENT.guardianPhone,
      status: "active",
      presence: "inside",
    });
    expect(account).toEqual(RESIDENT);
    expect(readResident({ ...accountBody(), qr_payload: "bsj:v1:secret" })).toBeNull();
    const member = staffCreate({
      fullName: "Imran Qureshi",
      username: "imran.qureshi",
      role: "gate",
      jobTitle: "Gatekeeper",
      status: "active",
      temporaryPassword: testPassword("gate"),
    });
    expect(member).toMatchObject({ role: "gate", temporary_password: testPassword("gate") });
    expect(member).not.toHaveProperty("password");
    expect(
      readStaffAccount({
        id: "s",
        full_name: "Imran Qureshi",
        username: "imran.qureshi",
        role: "gate",
        job_title: "Gatekeeper",
        status: "active",
        temporary_password: testPassword("gate"),
      }),
    ).toBeNull();
    expect(
      staffPatch(
        { id: "s", fullName: "Imran Qureshi", username: "imran.qureshi", role: "gate", jobTitle: "Gatekeeper", status: "active" },
        { fullName: "Imran Qureshi", username: "changed", role: "provost", jobTitle: "Senior gatekeeper", status: "suspended", temporaryPassword: "" },
      ),
    ).toEqual({ job_title: "Senior gatekeeper", status: "suspended" });
    expect(passwordBody("short")).toBe("Set a temporary password");
    expect(passwordBody(testPassword("gate"))).toEqual({ temporary_password: testPassword("gate") });
  });

  it("offers no way to create a resident: the office client has no create call", () => {
    // The office cannot create student accounts, so no screen can call a
    // create endpoint that no longer exists. Staff creation stays.
    const exports = office as unknown as Record<string, unknown>;
    expect(exports.residentCreate).toBeUndefined();
    expect(exports.readCreatedResident).toBeUndefined();
    expect(typeof exports.staffCreate).toBe("function");
  });

  it("reads blocks, texts, and the audit log, and checks the register CSV header", () => {
    expect(
      readBlocks([
        {
          id: "b",
          code: "B",
          name: "Block B",
          floors: 4,
          room_count: 58,
          rooms_on_file: 58,
          beds_per_room: 2,
          status: "active",
        },
      ])?.[0],
    ).toMatchObject({ code: "B", floors: 4, roomsOnFile: 58 });
    expect(
      blockRoomsDetail({
        id: "u",
        code: "Utility",
        name: "Utility",
        floors: null,
        roomCount: 16,
        roomsOnFile: 0,
        bedsPerRoom: 2,
        status: "active",
      }),
    ).toBe("Utility · 0 of 16 on file");
    expect(
      blockRoomsDetail({
        id: "a",
        code: "A",
        name: "Block-A",
        floors: 4,
        roomCount: 50,
        roomsOnFile: 50,
        bedsPerRoom: 2,
        status: "active",
      }),
    ).toBe("A · 50 rooms");
    expect(readNotices({ late_sms_template: "late", return_sms_template: "back" })).toEqual({
      late: "late",
      back: "back",
    });
    const texts = readPage(
      {
        total: 1,
        limit: 50,
        offset: 0,
        items: [
          {
            id: "m",
            outing_id: "o",
            resident_id: "r",
            resident_name: "Amina Khan",
            notice_type: "late_notice",
            recipient_phone: "+919876543210",
            body: "Late",
            status: "sent",
            created_at: "2026-10-05T13:30:00Z",
          },
        ],
      },
      readSms,
    );
    expect(texts?.items[0]).toMatchObject({ notice: "late_notice", residentName: "Amina Khan" });
    expect(noticeLabel("third_late")).toBe("Third late");
    expect(noticeLabel("guest_digest")).toBe("Guest digest");
    const digest = readSms({
      id: "d",
      outing_id: null,
      resident_id: null,
      resident_name: null,
      notice_type: "guest_digest",
      recipient_phone: "+919800000001",
      body: "Guest approvals",
      status: "sent",
      created_at: "2026-10-05T13:30:00Z",
    });
    expect(digest).toMatchObject({ notice: "guest_digest", residentName: null });
    expect(
      readPage(
        {
          total: 1,
          limit: 50,
          offset: 0,
          items: [
            {
              id: "d",
              outing_id: null,
              resident_id: null,
              resident_name: null,
              notice_type: "guest_digest",
              recipient_phone: "+919800000001",
              body: "Guest approvals",
              status: "sent",
              created_at: "2026-10-05T13:30:00Z",
            },
          ],
        },
        readSms,
      )?.items,
    ).toHaveLength(1);
    expect(
      readAudit({
        id: "e",
        occurred_at: "2026-10-05T13:30:00Z",
        actor_name: "Provost",
        action: "resident.updated",
        entity_type: "resident",
        entity_id: "r",
        summary: "Suspended Amina Khan",
        qr_payload: "bsj:v1:secret",
      }),
    ).toBeNull();
    expect(registerCsv(`${REGISTER_CSV_HEADER}\nresident,Amina`)).toContain("Amina");
    expect(registerCsv("name\nAmina")).toBeNull();
    expect(registerExportFileName("2026-11-04")).toBe("register-2026-11-04.csv");
    expect(auditCsv(`${AUDIT_CSV_HEADER}\n2026-11-04T12:00:00Z,Halima,,,settings.updated,settings,hall,Updated`)).toContain(
      "Halima",
    );
    expect(auditCsv("name\nHalima")).toBeNull();
    expect(auditExportFileName("2026-11-04")).toBe("audit-2026-11-04.csv");
    expect(
      auditExportQuery({
        entityType: "settings",
        q: " hours ",
        range: { from: "2026-11-01", to: "2026-11-04" },
      }),
    ).toBe("?entity_type=settings&q=hours&from=2026-11-01&to=2026-11-04");
    expect(auditExportQuery({ entityType: null, q: "", range: { from: null, to: null } })).toBe("");
    expect(officeMessage("That room is not in use.")).toBe("That room is not in use");
    expect(officeMessage("Check the fields", { phone: ["Enter a phone with the country code."] })).toBe(
      "Enter a phone with the country code",
    );
    expect(runsOffice("provost")).toBe(true);
    expect(runsOffice("warden")).toBe(true);
    expect(runsOffice("gate")).toBe(false);
    expect(decidesRequests("provost")).toBe(true);
    expect(decidesRequests("warden")).toBe(true);
    expect(decidesRequests("gate")).toBe(false);
    expect(decidesRequests("resident")).toBe(false);
    expect(editsHallSettings("provost")).toBe(true);
    expect(editsHallSettings("warden")).toBe(false);
    expect(editsHallSettings("gate")).toBe(false);
    expect(canSuspendAccounts("provost")).toBe(true);
    expect(canSuspendAccounts("warden")).toBe(false);
    expect(canSuspendAccounts("gate")).toBe(false);
    expect(canCreateStaff("provost")).toBe(true);
    expect(canCreateStaff("warden")).toBe(false);
    expect(canCreateStaff("gate")).toBe(false);
    expect(canResetPassword("provost", "provost")).toBe(false);
    expect(canResetPassword("provost", "warden")).toBe(true);
    expect(canResetPassword("provost", "resident")).toBe(true);
    expect(canResetPassword("provost", "gate")).toBe(true);
    expect(canResetPassword("warden", "provost")).toBe(false);
    expect(canResetPassword("warden", "warden")).toBe(false);
    expect(canResetPassword("warden", "resident")).toBe(false);
    expect(canResetPassword("warden", "gate")).toBe(false);
    expect(canShowOfficePasswordReset("provost", "warden", "provost-1", "warden-1")).toBe(true);
    expect(canShowOfficePasswordReset("provost", "warden", "provost-1", "provost-1")).toBe(false);
    expect(canEditStaff("provost", "provost")).toBe(true);
    expect(canEditStaff("warden", "provost")).toBe(false);
    expect(canEditStaff("warden", "warden")).toBe(true);
    expect(canEditStaff("warden", "gate")).toBe(true);
  });
});

function snakeHours(hours: HallHours) {
  return {
    hall_name: hours.hallName,
    university_name: hours.universityName,
    timezone: hours.timezone,
    grace_minutes: hours.graceMinutes,
    summer_outing_start: hours.summerStart,
    summer_outing_end: hours.summerEnd,
    winter_outing_start: hours.winterStart,
    winter_outing_end: hours.winterEnd,
    summer_season_start: hours.summerSeason,
    winter_season_start: hours.winterSeason,
    permission_lead_minutes: hours.permissionLeadMinutes,
    guest_max_inclusive_days: hours.guestMaxDays,
    guest_min_lead_days: hours.guestMinLeadDays,
    scan_duplicate_window_seconds: hours.scanWindowSeconds,
  };
}

function accountBody() {
  return {
    id: RESIDENT.id,
    full_name: RESIDENT.fullName,
    enrolment_number: RESIDENT.enrolmentNumber,
    course: RESIDENT.course,
    room_id: RESIDENT.roomId,
    room_label: RESIDENT.roomLabel,
    phone: RESIDENT.phone,
    guardian_name: RESIDENT.guardianName,
    guardian_phone: RESIDENT.guardianPhone,
    status: "active",
    presence: "inside",
  };
}
