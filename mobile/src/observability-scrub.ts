/** Pure scrubbing and config helpers for mobile crash/performance reporting. */

const SECRET_PAIR =
  /\b(password|passwd|secret|token|refresh_token|access_token|qr_payload|qr_token|api[_-]?key|app_secret_key)\b\s*([=:])\s*\S+/gi;
const AUTH_PAIR = /\b(authorization)\b\s*([=:])\s*(?:[A-Za-z]+\s+)?\S+/gi;
const COOKIE_PAIR =
  /\b((?:set-)?cookie)\b\s*([=:])\s*[^;\s]+(?:\s*;\s*[^;\s=]+(?:=[^;\s]*)?)*/gi;
const HALL_PASS = /\bbsj:v\d+:\S+/gi;
const JWT = /\beyJ[A-Za-z0-9_-]{4,}\.[A-Za-z0-9_-]{4,}(?:\.[A-Za-z0-9_-]*)?\b/g;
const BEARER = /\bBearer\s+[A-Za-z0-9._~+/=-]{4,}/gi;
const EMAIL = /\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b/gi;
const ENROLMENT = /\b(?:\d{2}-[A-Z]{2,8}-\d{2,6}|G[A-Z]\d{4})\b/gi;
const PHONE = /(?:^|(?<=[^0-9A-Za-z-]))(?:\+?\d[\d\s().-]{8,18}\d)(?=$|[^0-9A-Za-z-])/g;
const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;

const UUID_SEGMENT =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const HEX_ID_SEGMENT = /^[0-9a-f]{16,}$/i;
const NUMERIC_SEGMENT = /^\d+$/;
const FULL_URL = /https?:\/\/[^\s"'<>]+/g;
const PATH_TOKEN = /(?:^|(?<=[\s"'([=]))(\/[^\s"'<>]+)/g;
const SQL_STRING_LITERAL = /'(?:''|[^'])*'/g;
const SQL_START = /^\s*(?:SELECT|INSERT|UPDATE|DELETE|WITH|PRAGMA)\b/i;

const URL_KEYS = new Set([
  "http.url",
  "url",
  "url.full",
  "http.target",
  "url.path",
  "url.route",
  "http.route",
]);
const SQL_KEYS = new Set(["db.statement", "db.query.text"]);
const DROP_SPAN_KEYS = new Set([
  "http.query",
  "url.query",
  "http.fragment",
  "url.fragment",
  "query",
  "query_string",
  "params",
  "route.params",
  "body",
  "http.request.body",
  "http.response.body",
  "request.body",
  "response.body",
  "data",
  "db.params",
  "db.statement.params",
  "cookies",
  "cookie",
  "set-cookie",
  "authorization",
  "headers",
  "http.headers",
  "http.request.headers",
  "http.response.headers",
]);
const DROP_KEY_SUBSTRINGS = [
  "header",
  "cookie",
  "body",
  "token",
  "secret",
  "password",
  "authorization",
  "param",
];

const DEFAULT_TRACES_SAMPLE_RATE = 0.1;

export interface ScrubbableEvent {
  message?: string;
  user?: unknown;
  request?: unknown;
  logentry?: { message?: string };
  exception?: { values?: Array<{ value?: string }> };
  contexts?: object;
  extra?: unknown;
}

export interface ScrubbableBreadcrumb {
  category?: string;
  type?: string;
  message?: string;
  data?: unknown;
}

export interface ScrubbableTransaction extends ScrubbableEvent {
  transaction?: string;
  spans?: object[];
  breadcrumbs?: ScrubbableBreadcrumb[];
}

function isPlainRecord(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function countDigits(raw: string): number {
  let total = 0;
  for (let i = 0; i < raw.length; i += 1) {
    const code = raw.charCodeAt(i);
    if (code >= 48 && code <= 57) {
      total += 1;
    }
  }
  return total;
}

function redactPhone(raw: string): string {
  if (ISO_DATE.test(raw)) {
    return raw;
  }
  const digits = countDigits(raw);
  return digits >= 10 && digits <= 15 ? "[redacted]" : raw;
}

/** Redact secret pairs, auth/cookie headers, tokens, emails, phones, and enrolments. */
export function scrubMessage(message: string): string {
  const replacePair = (_match: string, key: string, sep: string) => {
    const gap = sep === ":" ? " " : "";
    return `${key}${sep}${gap}[redacted]`;
  };
  return message
    .replace(AUTH_PAIR, replacePair)
    .replace(COOKIE_PAIR, replacePair)
    .replace(SECRET_PAIR, replacePair)
    .replace(HALL_PASS, "[redacted]")
    .replace(JWT, "[redacted]")
    .replace(BEARER, "Bearer [redacted]")
    .replace(EMAIL, "[redacted]")
    .replace(ENROLMENT, "[redacted]")
    .replace(PHONE, redactPhone);
}

function safeDecode(segment: string): string {
  try {
    return decodeURIComponent(segment);
  } catch {
    return segment;
  }
}

function isSensitiveSegment(segment: string): boolean {
  const decoded = safeDecode(segment);
  if (
    NUMERIC_SEGMENT.test(decoded) ||
    UUID_SEGMENT.test(decoded) ||
    HEX_ID_SEGMENT.test(decoded) ||
    new RegExp(`^${ENROLMENT.source}$`, "i").test(decoded) ||
    new RegExp(`^${EMAIL.source}$`, "i").test(decoded) ||
    new RegExp(`^${HALL_PASS.source}$`, "i").test(decoded) ||
    new RegExp(`^${JWT.source}$`).test(decoded)
  ) {
    return true;
  }
  const digits = countDigits(decoded);
  if (digits >= 10 && digits <= 15 && /^\+?[\d\s().-]+$/.test(decoded)) {
    return true;
  }
  return false;
}

/** Strip scheme/host/query/fragment from a URL or path and mask ID segments. */
export function scrubUrlOrPath(raw: string): string {
  const trimmed = raw.trim();
  let path: string;
  if (/^https?:\/\//i.test(trimmed)) {
    try {
      path = new URL(trimmed).pathname || "/";
    } catch {
      path = trimmed.replace(/^https?:\/\/[^/?#]+/i, "").split("?")[0]?.split("#")[0] || "/";
    }
  } else {
    path = trimmed.split("?")[0]?.split("#")[0] || "/";
  }
  if (!path) {
    return "/";
  }
  const trailingSlash = path.endsWith("/") && path.length > 1;
  const parts = path.split("/").filter(Boolean);
  const masked = parts.map((part) => (isSensitiveSegment(part) ? "{id}" : part));
  let result = "/" + masked.join("/");
  if (trailingSlash && !result.endsWith("/")) {
    result += "/";
  }
  return result;
}

function scrubTextWithUrls(text: string): string {
  const cleaned = text
    .replace(FULL_URL, (match) => scrubUrlOrPath(match))
    .replace(PATH_TOKEN, (match) => scrubUrlOrPath(match));
  return scrubMessage(cleaned);
}

function scrubSql(statement: string): string {
  return scrubMessage(statement.replace(SQL_STRING_LITERAL, "?"));
}

function shouldDropKey(key: string): boolean {
  const lowered = key.trim().toLowerCase();
  if (DROP_SPAN_KEYS.has(lowered)) {
    return true;
  }
  return DROP_KEY_SUBSTRINGS.some((sub) => lowered.includes(sub));
}

function scrubNestedValue(value: unknown): unknown {
  if (typeof value === "string") {
    return scrubTextWithUrls(value);
  }
  if (Array.isArray(value)) {
    return value.map(scrubNestedValue);
  }
  if (isPlainRecord(value)) {
    return scrubSpanData(value);
  }
  return value;
}

function scrubSpanData(data: Record<string, unknown>): Record<string, unknown> {
  const cleaned: Record<string, unknown> = {};
  for (const [key, value] of Object.entries(data)) {
    if (shouldDropKey(key)) {
      continue;
    }
    const lowered = key.trim().toLowerCase();
    if (URL_KEYS.has(lowered) && typeof value === "string") {
      cleaned[key] = scrubUrlOrPath(value);
    } else if (SQL_KEYS.has(lowered) && typeof value === "string") {
      cleaned[key] = scrubSql(value);
    } else {
      cleaned[key] = scrubNestedValue(value);
    }
  }
  return cleaned;
}

function scrubSpan(span: object): object {
  if (!isPlainRecord(span)) {
    return span;
  }
  const cleaned: Record<string, unknown> = { ...span };
  const op = typeof cleaned.op === "string" ? cleaned.op.toLowerCase() : "";
  if (typeof cleaned.description === "string") {
    cleaned.description =
      op.startsWith("db") || SQL_START.test(cleaned.description)
        ? scrubSql(cleaned.description)
        : scrubTextWithUrls(cleaned.description);
  }
  if (isPlainRecord(cleaned.data)) {
    cleaned.data = scrubSpanData(cleaned.data);
  }
  return cleaned;
}

function scrubCommonTextFields<T extends ScrubbableEvent>(cleaned: T): void {
  if (typeof cleaned.message === "string") {
    cleaned.message = scrubTextWithUrls(cleaned.message);
  }
  if (cleaned.logentry && typeof cleaned.logentry.message === "string") {
    cleaned.logentry = {
      ...cleaned.logentry,
      message: scrubTextWithUrls(cleaned.logentry.message),
    };
  }
  if (cleaned.exception && Array.isArray(cleaned.exception.values)) {
    cleaned.exception = {
      ...cleaned.exception,
      values: cleaned.exception.values.map((item) =>
        typeof item.value === "string"
          ? { ...item, value: scrubTextWithUrls(item.value) }
          : item,
      ),
    };
  }
}

function scrubContexts(contexts: object): Record<string, unknown> {
  if (!isPlainRecord(contexts)) {
    return {};
  }
  const cleaned: Record<string, unknown> = { ...contexts };
  delete cleaned.request;
  if (isPlainRecord(cleaned.trace)) {
    cleaned.trace = scrubSpan(cleaned.trace);
  }
  return cleaned;
}

/** Drop request/user payloads and scrub messages on an outgoing event. */
export function scrubEvent<T extends ScrubbableEvent>(event: T): T {
  const cleaned = { ...event };
  if ("user" in cleaned) {
    cleaned.user = {};
  }
  delete cleaned.request;
  if (cleaned.contexts && isPlainRecord(cleaned.contexts)) {
    cleaned.contexts = scrubContexts(cleaned.contexts);
  }
  scrubCommonTextFields(cleaned);
  return cleaned;
}

/** Scrub breadcrumb HTTP/navigation data and redact secrets in messages. */
export function scrubBreadcrumb<T extends ScrubbableBreadcrumb>(crumb: T): T {
  const cleaned = { ...crumb };
  if (typeof cleaned.message === "string") {
    cleaned.message = scrubTextWithUrls(cleaned.message);
  }
  if (isPlainRecord(cleaned.data)) {
    const category = String(cleaned.category ?? cleaned.type ?? "").toLowerCase();
    if (category === "http" || category === "fetch" || category === "xhr") {
      const safeHttp: Record<string, unknown> = {};
      if (typeof cleaned.data.method === "string") {
        safeHttp.method = cleaned.data.method;
      }
      if (typeof cleaned.data.status_code === "number") {
        safeHttp.status_code = cleaned.data.status_code;
      }
      if (typeof cleaned.data.url === "string") {
        safeHttp.url = scrubUrlOrPath(cleaned.data.url);
      }
      cleaned.data = safeHttp;
    } else if (category === "navigation") {
      const safeNav: Record<string, unknown> = {};
      if (typeof cleaned.data.from === "string") {
        safeNav.from = scrubUrlOrPath(cleaned.data.from);
      }
      if (typeof cleaned.data.to === "string") {
        safeNav.to = scrubUrlOrPath(cleaned.data.to);
      }
      cleaned.data = safeNav;
    } else {
      cleaned.data = {};
    }
  }
  return cleaned;
}

/** Scrub transaction names, spans, contexts, breadcrumbs, and drop request/user/extra payloads. */
export function scrubTransaction<T extends ScrubbableTransaction>(event: T): T {
  const cleaned = { ...event };
  delete cleaned.request;
  delete cleaned.user;
  delete cleaned.extra;
  if (cleaned.contexts && isPlainRecord(cleaned.contexts)) {
    cleaned.contexts = scrubContexts(cleaned.contexts);
  }
  if (typeof cleaned.transaction === "string") {
    cleaned.transaction = scrubTextWithUrls(cleaned.transaction);
  }
  if (Array.isArray(cleaned.spans)) {
    cleaned.spans = cleaned.spans.map((span) => scrubSpan(span));
  }
  if (Array.isArray(cleaned.breadcrumbs)) {
    cleaned.breadcrumbs = cleaned.breadcrumbs.map((crumb) => scrubBreadcrumb(crumb));
  }
  scrubCommonTextFields(cleaned);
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
