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
} from "@/observability-scrub";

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
});
