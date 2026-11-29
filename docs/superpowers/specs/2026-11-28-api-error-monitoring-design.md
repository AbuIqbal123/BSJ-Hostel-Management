# Soft-launch API error and slowness monitoring

**Date:** 2026-11-28  
**Status:** implemented (Sentry only; no uptime product). Email alerts for new/regressing issues and p95 latency are configured in Sentry. Hosted still needs `SENTRY_DSN` as a Fly secret and deploys with a `SENTRY_RELEASE` build-arg.

## Goal

Wake the operator when the hall API throws or gets unusually slow during soft launch. Not a second pager for “process / Turso down.”

## Non-goals

- External `/ready` or `/health` uptime monitors (Better Stack, UptimeRobot, Sentry Uptime, custom bots).
- Phone-app crash reporting in this change.
- Extra observability vendors (logs SaaS, APM suites, Telegram bridges).

## Approach

One vendor: **Sentry** (Developer / free plan). One new Python dependency: `sentry-sdk` with the FastAPI integration.

Hall coding rules that shape the wiring:

- **Third-party behind our seam** (`docs/engineering/coding-principles.md`): business routes never import `sentry_sdk`. One module under `app/shared/` owns init and capture.
- **Laziness:** optional `SENTRY_DSN`. Empty DSN means observability is off (laptop tests and CI stay quiet). No second “driver” enum unless we later swap vendors.
- **Boundary:** DSN and sample rates live in settings; init runs once at process start next to other shared boot work.
- **Blast radius:** only `shared` + startup docs / Fly secrets. No OpenAPI or schema change.

## Behaviour

| Signal | How |
|---|---|
| Unhandled exceptions / 500 path | FastAPI integration + existing unhandled handler still returns the hall JSON shape |
| Slow requests | Tracing on, with a modest `traces_sample_rate` (start low on soft launch; raise if quiet) |
| Environment | Tag from `ENVIRONMENT` (`development` / `production`) |
| Release | `SENTRY_RELEASE` baked at `fly deploy` as `bsj-hostel-api@<full git SHA>` |

Alerts (Sentry free plan, email to `ahmil2010@gmail.com`):

- **BSJ hall — new and regressing issues** — `first_seen` and `regression`
- **BSJ hall — slow requests (p95)** — transaction p95 above 3s over 5 minutes (excludes `/health` and `/ready`)

No Telegram / Slack in this slice (paid Team plan).

## Hosted soft launch

```bash
fly secrets set SENTRY_DSN='…' -a bsj-hostel-api-dev
fly deploy --build-arg SENTRY_RELEASE="bsj-hostel-api@$(git rev-parse HEAD)"
```

Do not put the DSN in the repo or in Expo public config.

## Verification

1. Local process with DSN set throws a deliberate one-shot error through the real app path; the issue appears in Sentry.
2. Process with empty DSN still boots; pytest suite unchanged in behaviour.
3. Architecture doc gains one arrow: Hall API → Sentry (errors / traces when DSN set).

## Out of scope follow-ups

- Suspect commits / release automation in CI.
- Mobile Sentry.
- Paying for Slack/Telegram actions.
