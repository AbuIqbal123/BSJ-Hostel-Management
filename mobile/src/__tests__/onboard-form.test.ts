import { describe, expect, it } from "@jest/globals";

import { onboardFormData } from "@/onboard-form";
import { testPassword } from "@/testing/credentials";

const BODY = {
  full_name: "Fatima Noor",
  enrolment_number: "24-GLLB-220",
  password: testPassword("resident"),
  phone: "+919811112222",
  block_id: "block-b",
  room_id: "room-b-204",
  guardian_name: "Rashid Khan",
  guardian_phone: "+919876543210",
  course: "B.A. LL.B. (Hons.)",
};
const FILE = { uri: "file:///student-id.jpg", name: "student-id.jpg", type: "image/jpeg" };

describe("onboardFormData", () => {
  it("sends the account fields with the document in one request", () => {
    const form = onboardFormData(BODY, FILE, "Front");
    expect(form.get("full_name")).toBe("Fatima Noor");
    expect(form.get("enrolment_number")).toBe("24-GLLB-220");
    expect(form.get("password")).toBe(BODY.password);
    expect(form.get("phone")).toBe("+919811112222");
    expect(form.get("block_id")).toBe("block-b");
    expect(form.get("room_id")).toBe("room-b-204");
    expect(form.get("guardian_name")).toBe("Rashid Khan");
    expect(form.get("guardian_phone")).toBe("+919876543210");
    expect(form.get("course")).toBe("B.A. LL.B. (Hons.)");
    expect(form.get("kind")).toBe("student_id");
    expect(form.get("note")).toBe("Front");
    expect(form.has("document")).toBe(true);
  });

  it("leaves the course and the note out when they are blank", () => {
    const form = onboardFormData({ ...BODY, course: "  " }, FILE, "   ");
    expect(form.has("course")).toBe(false);
    expect(form.has("note")).toBe(false);
    expect(form.has("document")).toBe(true);
  });
});
