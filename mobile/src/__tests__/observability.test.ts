import { afterEach, beforeEach, describe, expect, it, jest } from "@jest/globals";
import type { ComponentType } from "react";

jest.mock("expo-updates", () => ({
  channel: null,
}));

import {
  initObservability,
  isObservabilityEnabled,
  reportException,
  wrapRoot,
} from "@/observability";
import {
  observabilityEnvironment,
  observabilityTracesSampleRate,
  scrubBreadcrumb,
  scrubEvent,
  scrubMessage,
  scrubTransaction,
} from "@/observability-scrub";
import { testPassword } from "@/testing/credentials";

describe("mobile observability scrubbing", () => {
  it("redacts key-value secret pairs in messages", () => {
    expect(scrubMessage("token=abc123 and password: hunter2")).toBe(
      "token=[redacted] and password: [redacted]",
    );
    expect(scrubMessage("passwd=xyz secret=s3cr3t api_key=k1 api-key=k2")).toBe(
      "passwd=[redacted] secret=[redacted] api_key=[redacted] api-key=[redacted]",
    );
    expect(scrubMessage("refresh_token=rt1 qr_payload=qp1 qr_token=qt1")).toBe(
      "refresh_token=[redacted] qr_payload=[redacted] qr_token=[redacted]",
    );
    expect(scrubMessage("plain text")).toBe("plain text");
  });

  it("redacts authorization scheme and token together", () => {
    expect(scrubMessage("Authorization: Bearer abc.def.ghi")).toBe(
      "Authorization: [redacted]",
    );
    expect(scrubMessage("Authorization: Basic dXNlcjpwYXNz")).toBe(
      "Authorization: [redacted]",
    );
    expect(scrubMessage("Authorization: token abc123")).toBe(
      "Authorization: [redacted]",
    );
    const eq = scrubMessage("authorization=Bearer abc.def.ghi");
    expect(eq).toBe("authorization=[redacted]");
    expect(eq).not.toContain("abc.def.ghi");
  });

  it("redacts inline hall-pass tokens", () => {
    expect(scrubMessage("pass bsj:v1:test-resident-hall-pass failed")).toBe(
      "pass [redacted] failed",
    );
    expect(scrubMessage("bsj:v2:another-token")).toBe("[redacted]");
  });

  it("strips user and request and scrubs nested messages on events", () => {
    const cleaned = scrubEvent({
      message: "Authorization=Bearer xyz token=abc",
      user: { id: "u1", email: "a@b.c", ip_address: "1.2.3.4" },
      request: {
        url: "https://example/api?token=abc",
        headers: { Authorization: "Bearer xyz" },
      },
      logentry: { message: "password: secret" },
      exception: {
        values: [{ type: "Error", value: "Failed with bsj:v1:secret-qr" }],
      },
      extra: { keep: true },
    });

    expect(cleaned).not.toBeNull();
    expect(cleaned?.user).toEqual({});
    expect(cleaned?.request).toBeUndefined();
    expect(cleaned?.message).toBe("Authorization=[redacted] token=[redacted]");
    expect(cleaned?.logentry?.message).toBe("password: [redacted]");
    expect(cleaned?.exception?.values?.[0]?.value).toBe("Failed with [redacted]");
    expect(cleaned?.extra).toEqual({ keep: true });
  });

  it("scrubs breadcrumb messages and clears data", () => {
    const cleaned = scrubBreadcrumb({
      message: "password=secret",
      data: { Authorization: "Bearer x", url: "/x?token=1" },
    });
    expect(cleaned).not.toBeNull();
    expect(cleaned?.message).toBe("password=[redacted]");
    expect(cleaned?.data).toEqual({});
  });

  it("redacts emails, phones, enrolments, JWTs, bearer tokens, and cookies in messages", () => {
    const jwt = ["eyJ" + "hbGciOiJIUzI1NiJ9", "eyJ" + "zdWIiOiIxMjM0NSJ9", "signature123"].join(".");
    const cases: Array<[string, string[]]> = [
      ["Email aisha.khan@amu.ac.in failed", ["aisha.khan@amu.ac.in"]],
      ["UK +44 7700 900123 and 07700 900123 and 02079460958", ["7700", "900123", "02079460958"]],
      ["Intl +91 98765 43210 and +1 (555) 234-5678", ["98765", "43210", "555", "234-5678"]],
      ["Enrolments 24-GLLB-118, 24-BA-002, GL1234", ["24-GLLB-118", "24-BA-002", "GL1234"]],
      [`Bearer my-secret-token-99 and ${jwt}`, ["my-secret-token-99", jwt, "eyJhbGci"]],
      ["Cookie: session=abc123; csrftoken=xyz789", ["abc123", "xyz789"]],
      ["Set-Cookie: sid=deadbeef; HttpOnly", ["deadbeef"]],
    ];
    for (const [raw, forbidden] of cases) {
      const cleaned = scrubMessage(raw);
      for (const secret of forbidden) {
        expect(cleaned).not.toContain(secret);
      }
      expect(cleaned).toContain("[redacted]");
    }
    expect(scrubMessage("Hall date 2026-09-18 ok")).toBe("Hall date 2026-09-18 ok");
  });

  it("scrubs navigation and http breadcrumbs", () => {
    const httpCrumb = scrubBreadcrumb({
      category: "http",
      message: "GET /api/v1/residents/24-GLLB-118?q=Aisha",
      data: {
        method: "GET",
        status_code: 200,
        url: "https://hall.example/api/v1/residents/42?q=Aisha&phone=%2B447700900123",
        headers: { Authorization: "Bearer topsecret", Cookie: "sid=1" },
        body: "secret-body",
      },
    });
    expect(httpCrumb.message).toBe("GET /api/v1/residents/{id}");
    expect(httpCrumb.data).toEqual({
      method: "GET",
      status_code: 200,
      url: "/api/v1/residents/{id}",
    });

    const navCrumb = scrubBreadcrumb({
      category: "navigation",
      data: {
        from: "/staff/office/resident/24-GLLB-118?tab=late",
        to: "/(resident)/profile?email=aisha@example.com",
        params: { phone: "+44 7700 900123" },
      },
    });
    expect(navCrumb.data).toEqual({
      from: "/staff/office/resident/{id}",
      to: "/(resident)/profile",
    });
  });

  it("scrubs events contexts.request and PII fields", () => {
    const jwt = ["eyJ" + "hbGciOiJIUzI1NiJ9", "eyJ" + "1c2VyIjoiYWlzaGEifQ", "sig999"].join(".");
    const cleaned = scrubEvent({
      message: `User 24-GLLB-118 email aisha@example.com phone +44 7700 900123 ${jwt}`,
      logentry: { message: "GET /api/v1/register/residents/42?q=Aisha" },
      exception: {
        values: [{ type: "Error", value: "Cookie: session=s1 Authorization: Bearer tok99" }],
      },
      contexts: {
        request: { url: "https://hall.example/api?q=Aisha" },
        app: { app_version: "1.0.0" },
      },
    });
    expect(cleaned.message).not.toContain("24-GLLB-118");
    expect(cleaned.message).not.toContain("aisha@example.com");
    expect(cleaned.message).not.toContain("900123");
    expect(cleaned.message).not.toContain(jwt);
    expect(cleaned.logentry?.message).toBe("GET /api/v1/register/residents/{id}");
    expect(cleaned.exception?.values?.[0]?.value).not.toContain("session=s1");
    expect(cleaned.exception?.values?.[0]?.value).not.toContain("tok99");
    expect((cleaned.contexts as Record<string, unknown>).request).toBeUndefined();
    expect((cleaned.contexts as Record<string, unknown>).app).toEqual({ app_version: "1.0.0" });
  });

  it("scrubs transactions, spans, queries, headers, and bodies", () => {
    const jwt = ["eyJ" + "hbGciOiJIUzI1NiJ9", "eyJ" + "yb2xlIjoicmVzaWRlbnQifQ", "sigabc"].join(".");
    const cleaned = scrubTransaction({
      transaction: "GET /api/v1/register/residents/24-GLLB-118?q=Aisha&phone=%2B919876543210",
      request: { url: "https://hall.example/api/v1/me?q=Aisha", headers: { Authorization: "Bearer s" } },
      user: { id: "u1", email: "aisha@example.com" },
      extra: { raw: "secret" },
      contexts: {
        request: { cookies: "session=abc" },
        trace: {
          op: "http.client",
          description: `GET https://hall.example/api/v1/residents/99?q=Aisha Authorization: Bearer tok123 ${jwt}`,
          data: {
            "http.url": "https://hall.example/api/v1/register/residents/123?q=Aisha",
            "http.query": "q=Aisha",
            "url.query": "phone=+447700900123",
            "http.request.header.authorization": `Bearer ${jwt}`,
            "http.method": "GET",
          },
        },
      },
      spans: [
        {
          op: "http.client",
          description: "GET https://api.example/users/24-BA-002/profile?q=Maryam&email=maryam@example.com",
          data: {
            "http.url": "https://api.example/users/550e8400-e29b-41d4-a716-446655440000?q=Maryam",
            "http.query": "q=Maryam",
            "url.query": "email=maryam@example.com",
            headers: { Authorization: "Bearer topsecret", Cookie: "c=1" },
            body: JSON.stringify({ password: testPassword() }),
            "http.status_code": 200,
          },
        },
        {
          op: "db.sql.query",
          description: "SELECT * FROM users WHERE email = 'aisha@example.com'",
          data: {
            "db.statement": "SELECT * FROM residents WHERE enrolment_number = '24-GLLB-118'",
            "db.params": ["24-GLLB-118"],
            "db.system": "sqlite",
          },
        },
      ],
      breadcrumbs: [
        {
          category: "navigation",
          data: { from: "/a?q=1", to: "/b/123", params: { secret: "x" } },
        },
      ],
    });

    expect(cleaned.request).toBeUndefined();
    expect(cleaned.user).toBeUndefined();
    expect(cleaned.extra).toBeUndefined();
    expect(cleaned.transaction).toBe("GET /api/v1/register/residents/{id}");
    const contexts = cleaned.contexts as Record<string, unknown>;
    expect(contexts.request).toBeUndefined();
    const trace = contexts.trace as { description: string; data: Record<string, unknown> };
    expect(trace.description).not.toContain("q=Aisha");
    expect(trace.description).not.toContain("tok123");
    expect(trace.description).not.toContain(jwt);
    expect(trace.data).toEqual({
      "http.url": "/api/v1/register/residents/{id}",
      "http.method": "GET",
    });

    const spans = cleaned.spans as Array<{ description: string; data: Record<string, unknown> }>;
    expect(spans[0]?.description).toBe("GET /users/{id}/profile");
    expect(spans[0]?.data).toEqual({ "http.url": "/users/{id}", "http.status_code": 200 });
    expect(spans[1]?.description).toBe("SELECT * FROM users WHERE email = ?");
    expect(spans[1]?.data).toEqual({
      "db.statement": "SELECT * FROM residents WHERE enrolment_number = ?",
      "db.system": "sqlite",
    });
    expect(cleaned.breadcrumbs?.[0]?.data).toEqual({ from: "/a", to: "/b/{id}" });
  });
});

describe("mobile observability config helpers", () => {
  it("picks development when __DEV__ is true, otherwise channel or production", () => {
    expect(observabilityEnvironment("preview", true)).toBe("development");
    expect(observabilityEnvironment(null, true)).toBe("development");
    expect(observabilityEnvironment("preview", false)).toBe("preview");
    expect(observabilityEnvironment(" testflight ", false)).toBe("testflight");
    expect(observabilityEnvironment("production", false)).toBe("production");
    expect(observabilityEnvironment(null, false)).toBe("production");
    expect(observabilityEnvironment("   ", false)).toBe("production");
  });

  it("parses traces sample rate with safe 0.1 fallback", () => {
    expect(observabilityTracesSampleRate(undefined)).toBe(0.1);
    expect(observabilityTracesSampleRate("")).toBe(0.1);
    expect(observabilityTracesSampleRate("   ")).toBe(0.1);
    expect(observabilityTracesSampleRate("not-a-number")).toBe(0.1);
    expect(observabilityTracesSampleRate("-0.1")).toBe(0.1);
    expect(observabilityTracesSampleRate("1.5")).toBe(0.1);
    expect(observabilityTracesSampleRate("0")).toBe(0);
    expect(observabilityTracesSampleRate("0.25")).toBe(0.25);
    expect(observabilityTracesSampleRate("1")).toBe(1);
  });
});

describe("mobile observability empty-DSN no-op", () => {
  const originalDsn = process.env.EXPO_PUBLIC_SENTRY_DSN;

  beforeEach(() => {
    process.env.EXPO_PUBLIC_SENTRY_DSN = "";
  });

  afterEach(() => {
    if (originalDsn === undefined) {
      delete process.env.EXPO_PUBLIC_SENTRY_DSN;
    } else {
      process.env.EXPO_PUBLIC_SENTRY_DSN = originalDsn;
    }
  });

  it("stays disabled and quiet without a DSN", () => {
    const Dummy: ComponentType<Record<string, unknown>> = () => null;
    initObservability();
    expect(isObservabilityEnabled()).toBe(false);
    expect(() => reportException(new Error("boom"))).not.toThrow();
    expect(wrapRoot(Dummy)).toBe(Dummy);
  });

  it("wires beforeSendTransaction and sendDefaultPii=false when DSN is set", () => {
    const initMock = jest.fn();
    jest.isolateModules(() => {
      jest.doMock("@sentry/react-native", () => ({
        init: initMock,
        wrap: (c: unknown) => c,
        captureException: jest.fn(),
      }));
      process.env.EXPO_PUBLIC_SENTRY_DSN = "https://public@example.invalid/1";
      const mod = require("@/observability") as typeof import("@/observability");
      mod.initObservability();
      expect(mod.isObservabilityEnabled()).toBe(true);
    });
    expect(initMock).toHaveBeenCalledTimes(1);
    const config = initMock.mock.calls[0]?.[0] as Record<string, unknown>;
    expect(config.sendDefaultPii).toBe(false);
    expect(typeof config.beforeSend).toBe("function");
    expect(typeof config.beforeSendTransaction).toBe("function");
    expect(typeof config.beforeBreadcrumb).toBe("function");
  });
});
