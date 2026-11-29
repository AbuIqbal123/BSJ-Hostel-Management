# Guest digest cron

The hall can text the office once a day with guest stays that were approved. The route is `POST /api/v1/admin/sms/guest-digest`. It is implemented. Nothing in Fly calls it.

`guest_digest_hour` on the notification settings is the hall-local hour that job should use. The default is 20, which is 8:00 PM in `Asia/Kolkata` (14:30 UTC). The route does not look at the clock. A person or a job may call it at any time. A second call on the same hall date does not send again after a **successful** send. A failed digest for that day may be tried again.

## Not enabled

`backend/fly.toml` has no schedule and no second process. Do not add one until the checklist below is done on purpose. Live DLT is still a stub: `SMS_DRIVER=dlt` records a failure and does not contact a phone network.

## Who may call it

- A provost access token, or
- `Authorization: Bearer` set to the `SMS_DIGEST_TOKEN` secret, when that secret is non-empty.

An empty secret means only a provost session works. The token is not a user account.

## Enable later

1. Set the live SMS driver and DLT credentials the way the hall's SMS policy requires. Until then the driver must stay `mock` outside production, and production refuses `mock`.
2. Set `office_sms_phones` and confirm `guest_digest_hour` with `PATCH /api/v1/admin/notifications`.
3. Set `SMS_DIGEST_TOKEN` as a Fly secret. Do not put it in `fly.toml`.
4. Add a scheduler that POSTs the route once per hall day at that hour. 20:00 Asia/Kolkata is 14:30 UTC, not 20:00 UTC. A scheduler that only fires on a whole UTC hour will miss 14:30. Pick a caller that can hit 14:30 UTC, or accept a different hall hour on purpose.
5. Smoke one digest with the driver still recording, then turn the live driver on only when the hall says so.

Leave the schedule out of this repository until that list is checked.
