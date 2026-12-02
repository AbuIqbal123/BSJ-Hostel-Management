/** Pure scrubbing and config helpers for mobile crash/performance reporting. */

const SECRET_PAIR =
  /\b(password|passwd|secret|token|refresh_token|qr_payload|qr_token|api[_-]?key|app_secret_key)\b\s*([=:])\s*\S+/gi;
const AUTH_PAIR = /\b(authorization)\b\s*([=:])\s*(?:[A-Za-z]+\s+)?\S+/gi;
const HALL_PASS = /\bbsj:v\d+:\S+/gi;

const DEFAULT_TRACES_SAMPLE_RATE = 0.1;

export interface ScrubbableEvent {
  message?: string;
  user?: unknown;
  request?: unknown;
  logentry?: { message?: string };
  exception?: { values?: Array<{ value?: string }> };
  extra?: unknown;
}

export interface ScrubbableBreadcrumb {
  message?: string;
  data?: unknown;
}

/** Redact secret-shaped key=value pairs, Authorization values, and hall passes. */
export function scrubMessage(message: string): string {
  const replacePair = (_match: string, key: string, sep: string) => {
    const gap = sep === ":" ? " " : "";
    return `${key}${sep}${gap}[redacted]`;
  };
  return message
    .replace(SECRET_PAIR, replacePair)
    .replace(AUTH_PAIR, replacePair)
    .replace(HALL_PASS, "[redacted]");
}

/** Drop request/user payloads and scrub messages on an outgoing event. */
export function scrubEvent<T extends ScrubbableEvent>(event: T): T {
  const cleaned = { ...event };
  if ("user" in cleaned) {
    cleaned.user = {};
  }
  delete cleaned.request;
  if (typeof cleaned.message === "string") {
    cleaned.message = scrubMessage(cleaned.message);
  }
  if (cleaned.logentry && typeof cleaned.logentry.message === "string") {
    cleaned.logentry = {
      ...cleaned.logentry,
      message: scrubMessage(cleaned.logentry.message),
    };
  }
  if (cleaned.exception && Array.isArray(cleaned.exception.values)) {
    cleaned.exception = {
      ...cleaned.exception,
      values: cleaned.exception.values.map((item) =>
        typeof item.value === "string"
          ? { ...item, value: scrubMessage(item.value) }
          : item,
      ),
    };
  }
  return cleaned;
}

/** Clear structured breadcrumb data and scrub breadcrumb message text. */
export function scrubBreadcrumb<T extends ScrubbableBreadcrumb>(crumb: T): T {
  const cleaned = { ...crumb };
  if (typeof cleaned.message === "string") {
    cleaned.message = scrubMessage(cleaned.message);
  }
  if (cleaned.data !== null && typeof cleaned.data === "object") {
    cleaned.data = {};
  }
  return cleaned;
}

/** Pick Sentry environment from __DEV__ and the EAS Updates channel. */
export function observabilityEnvironment(
  channel: string | null | undefined,
  isDev: boolean,
): string {
  if (isDev) {
    return "development";
  }
  const trimmed = channel?.trim();
  return trimmed ? trimmed : "production";
}

/** Parse traces sample rate from env string with a safe 0.1 fallback. */
export function observabilityTracesSampleRate(raw: string | undefined): number {
  const trimmed = raw?.trim();
  if (!trimmed) {
    return DEFAULT_TRACES_SAMPLE_RATE;
  }
  const parsed = Number(trimmed);
  if (!Number.isFinite(parsed) || parsed < 0 || parsed > 1) {
    return DEFAULT_TRACES_SAMPLE_RATE;
  }
  return parsed;
}
