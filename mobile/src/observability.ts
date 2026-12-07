/**
 * Mobile observability seam.
 *
 * No other module in `mobile/src/` may import `@sentry/react-native`.
 * When `EXPO_PUBLIC_SENTRY_DSN` is empty, init is a no-op and the native SDK
 * is never loaded so Jest, Expo Go, and local dev without a DSN stay quiet.
 */
import type * as SentryTypes from "@sentry/react-native";
import * as Updates from "expo-updates";
import type { ComponentType } from "react";

import {
  observabilityEnvironment,
  observabilityTracesSampleRate,
  scrubBreadcrumb,
  scrubEvent,
  scrubTransaction,
} from "@/observability-scrub";

let active = false;

function loadSentry(): typeof SentryTypes {
  // Lazy require keeps Jest, Expo Go, and empty-DSN runs from touching native bindings.
  return require("@sentry/react-native") as typeof SentryTypes;
}

/** Whether Sentry was initialized for this process. */
export function isObservabilityEnabled(): boolean {
  return active;
}

/** Start error and trace reporting when `EXPO_PUBLIC_SENTRY_DSN` is set. */
export function initObservability(): void {
  const dsn = process.env.EXPO_PUBLIC_SENTRY_DSN?.trim() ?? "";
  if (!dsn || active) {
    return;
  }
  const Sentry = loadSentry();
  Sentry.init({
    dsn,
    environment: observabilityEnvironment(Updates.channel, __DEV__),
    tracesSampleRate: observabilityTracesSampleRate(
      process.env.EXPO_PUBLIC_SENTRY_TRACES_SAMPLE_RATE,
    ),
    sendDefaultPii: false,
    beforeSend: (event) => scrubEvent(event),
    beforeSendTransaction: (event) => scrubTransaction(event),
    beforeBreadcrumb: (crumb) => scrubBreadcrumb(crumb),
  });
  active = true;
}

/** Wrap the root component when Sentry is enabled; otherwise return it unchanged. */
export function wrapRoot<P extends Record<string, unknown>>(
  Component: ComponentType<P>,
): ComponentType<P> {
  if (!active) {
    return Component;
  }
  return loadSentry().wrap(Component);
}

/** Report a caught exception when Sentry is enabled. */
export function reportException(error: unknown): void {
  if (!active) {
    return;
  }
  loadSentry().captureException(error);
}
