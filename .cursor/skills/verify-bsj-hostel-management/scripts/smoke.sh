#!/usr/bin/env bash
# Role-by-role API smoke of the BSJ hall on a dev-seeded scratch DB. Prints one PASS/FAIL line per check, never bodies or secrets.
# Usage: smoke.sh   (API on $BSJ_API, default :8010; bodies land in $BSJ_OUT via api.sh). Mutates the scratch DB only.
set -uo pipefail
A="$(dirname "$0")/api.sh"; R=24-GLLB-118 G=gate.fatima W=warden.sara P=provost.halima
pass=0 fail=0
chk() { # chk <area> <want-status> <user> <METHOD> <path> [json]
  local area=$1 want=$2; shift 2
  local got; got=$("$A" "$@" 2>&1 | head -1 | cut -d' ' -f1)
  if [ "$got" = "$want" ]; then pass=$((pass+1)); echo "PASS $area $got $2 $3"; else fail=$((fail+1)); echo "FAIL $area want $want got $got $2 $3"; fi
}
last() { cat "${BSJ_OUT:-/tmp/verify-evidence/bsj-api}/$(echo "$1-$2-$3" | tr '/{}?&= ' '_______').json"; }
j() { python3 -c "import json,sys;d=json.load(sys.stdin);print(eval(sys.argv[1]))" "$1"; }
day() { date -u -d "+$1 days" +%Y-%m-%dT$2:00Z; }

# auth + role gates
chk auth 200 $R GET /api/v1/auth/me
chk auth 200 $R GET /api/v1/auth/onboard/options
chk gates 403 $R GET /api/v1/gate/occupancy
chk gates 403 $R GET /api/v1/register/summary
chk gates 403 $G GET /api/v1/register/residents
chk gates 403 $G GET /api/v1/admin/audit   # the warden is office staff and may read it
# resident
for p in me/home me/hall-pass me/outings me/outings/current me/permissions me/guest-stays me/notifications destinations "me/history?kind=outing"; do chk resident 200 $R GET /api/v1/$p; done
# gate / staff desk scan side
for p in gate/activity gate/occupancy "gate/guests?bucket=expected"; do chk gate 200 $G GET /api/v1/$p; done
# register (staff desk): summary, filters, late returns, staff inbox
for p in register/summary register/residents "register/residents?q=Aisha" "register/residents?state=out&order=name" register/late register/late-returns "register/late-returns?source=ordinary" register/notifications; do chk register 200 $W GET "/api/v1/$p"; done
chk register 200 $W POST /api/v1/register/notifications/read '{}'
# permissions queue: resident creates -> warden filters + decides -> resident sees -> audit
body=$(printf '{"permission_type":"home_going","short_place":"Home","address":"Verify Road 1","reason":"verify smoke","departure_at":"%s","expected_return_at":"%s"}' "$(day 3 09:00)" "$(day 5 18:00)")
chk permissions 201 $R POST /api/v1/me/permissions "$body"
pid=$(last $R POST /api/v1/me/permissions | j 'd["id"]' 2>/dev/null)
chk permissions 200 $W GET "/api/v1/permissions?status=pending&permission_type=home_going"
chk permissions 200 $W GET /api/v1/permissions/$pid
chk permissions 200 $W POST /api/v1/permissions/$pid/decision '{"decision":"approved","note":"ok"}'
chk permissions 200 $R GET /api/v1/me/permissions/$pid
chk guests 200 $W GET "/api/v1/guest-stays?bucket=pending"
# office: lists and audit trail. Residents sign themselves up; the office has no create call.
for p in admin/residents admin/staff admin/blocks admin/rooms admin/destinations admin/settings admin/notifications admin/sms admin/audit; do chk office 200 $P GET /api/v1/$p; done
chk office 405 $P POST /api/v1/admin/residents '{}'
chk office 200 $P GET /api/v1/admin/register/export
# notifications, devices (added 4d68cc0)
chk notifications 200 $R GET "/api/v1/me/notifications?limit=5"
chk notifications 204 $R DELETE /api/v1/devices/push-token '{"token":"ExponentPushToken[smoke]"}'
chk notifications 200 $W GET /api/v1/register/notifications
chk guests 200 $R GET "/api/v1/me/guest-stays?limit=50&offset=0"
chk guests 422 $R GET "/api/v1/me/guest-stays?limit=501"
chk guests 200 $G GET "/api/v1/gate/guests?bucket=in_hall"
chk guests 404 $W GET /api/v1/guest-stays/nope/payment/evidence
chk guests 403 $G GET /api/v1/guest-stays/nope/payment/evidence
echo "full guest/evidence/gate/logout/onboarding flows: python3 $(dirname "$0")/flows.py (run on a fresh seeded DB; it moves a guest stay's dates in the scratch DB), then onboard-flow.py"
echo "smoke: $pass pass, $fail fail"; [ $fail -eq 0 ]
