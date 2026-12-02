This is an Expo/React Native mobile application. Prioritize mobile-first patterns, performance, and cross-platform compatibility.

## Expo has changed — do not trust your training data

Expo ships breaking changes every SDK release. APIs you remember are likely renamed, moved, or removed. Before writing any code that touches an Expo, EAS, or React Native API:

1. Read the major version of the `expo` package in `package.json`.
2. Fetch the matching versioned docs: `https://docs.expo.dev/versions/v<major>.0.0/`
3. For anything else, fetch https://docs.expo.dev/llms.txt — an index of all Expo docs with corrections to common LLM misconceptions. Follow its links to the specific page you need; never answer from memory.

## Commands

This app uses npm (`package-lock.json`).

```bash
npx expo install <package>  # ALWAYS use instead of npm add — resolves SDK-compatible versions
npx expo start              # start the dev server
npx tsc --noEmit            # typecheck
npm run lint                # eslint, warnings for empty blocks, silent catches, and new Date()
npx expo-doctor             # diagnose dependency and config issues
npx expo install --fix      # fix incompatible package versions
```

Set `EXPO_PUBLIC_API_URL` when the phone should not use the default host. From `mobile/`, run `npx expo start`. Typecheck before declaring any task done.

## Navigation & Routing

- Use **Expo Router** for all navigation. Routes live in `src/app/` — every file there is a screen, `_layout.tsx` files define navigators. Keep non-route code (components, hooks, utils) outside `src/app/`.
- Import `Link`, `router`, and `useLocalSearchParams` from `expo-router`.
- Docs: https://docs.expo.dev/router/introduction.md

## Building with EAS

Use EAS to build, sign, and submit the app in the cloud (`eas build`, `eas submit`) and to ship over-the-air updates (`eas update`) — no local Xcode or Android Studio required. Run EAS CLI as `npx eas-cli@latest <command>`; substitute that for bare `eas` in docs examples.
Docs: https://docs.expo.dev/eas/index.md

### Over-the-air updates

`expo-updates` is installed. `app.json` has `updates.url` and `runtimeVersion.policy` `appVersion` (updates must match the app `version` string, currently `1.0.0`). Each EAS build profile embeds a channel: `preview`, `testflight`, or `production`.

JS, style, and asset changes can ship without a new binary:

```bash
npx eas-cli@latest update --channel testflight --message "…" --environment preview
```

Use `--channel preview` for internal APKs and `--channel production` for store builds. Native module or config changes still need a new `eas build`.

A build only receives updates if it was compiled with this Update config and that channel. Builds made before Update was configured must be replaced once. Release builds **check, fetch, and reload** on launch (same idea as ICACON), so one cold open usually applies a waiting update. Settings shows only `Version 1.0.0` (no OTA id). To confirm which update a phone has, use the EAS dashboard or `eas update:list`, not the Settings footer.

### Local Android APK

Preview APKs are built with `--profile preview` and saved under `mobile/dist/` (gitignored) for hand-off. Keep **only the latest** APK there: delete any previous `*.apk` in `dist/` before downloading a new one. Do not rely on Expo’s hosted internal-distribution page for sharing; the local file is enough.

### Crash reporting (Sentry)

`@sentry/react-native` is wrapped behind `src/observability.ts` (never import `@sentry/react-native` elsewhere), configured via the `@sentry/react-native/expo` plugin in `app.json` and `metro.config.js`. When `EXPO_PUBLIC_SENTRY_DSN` is empty, reporting is off and the native module is not loaded (keeping Jest, Expo Go, and local dev quiet).

For hosted EAS builds, configure EAS environment variables/secrets per environment (`preview`, `production`):
- `EXPO_PUBLIC_SENTRY_DSN` (plaintext/sensitive EAS env)
- `SENTRY_ORG` and `SENTRY_PROJECT` (plaintext EAS env)
- `SENTRY_AUTH_TOKEN` (EAS secret, for source-map and debug-symbol upload during `eas build`)

Because `version` stays `1.0.0` during dev (`runtimeVersion.policy` `appVersion`), cut a new `eas build` for `preview`/`testflight` before publishing any `eas update` on top of this change so existing `1.0.0` installs do not pull a JS bundle referencing a missing native module.

## Rules

- If `ios/` and `android/` directories do not exist, they are generated (Continuous Native Generation). Never create or edit them by hand — configure native behavior in `app.json` and config plugins.
- Expo Go only includes its bundled native modules. After adding a library with native code, the app needs a development build: `npx expo run:ios|android` locally, or `eas build --profile development`.
- Prefer recommended Expo modules over third-party libraries, and check your available skills before adding dependencies. Docs: https://docs.expo.dev/versions/latest/index.md
