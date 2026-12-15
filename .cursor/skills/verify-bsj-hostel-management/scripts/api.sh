#!/usr/bin/env bash
# Drive the BSJ hall API as a seeded dev account. Never prints passwords or tokens.
# Usage: api.sh <username> <METHOD> <path> [json-body]
#   e.g. api.sh 24-GLLB-118 GET /api/v1/me/home
#        api.sh warden.sara GET /api/v1/permissions
# Env: BSJ_API (default http://127.0.0.1:8010), BSJ_PASS_FILE (default ${TMPDIR:-/tmp}/bsj-verify/seed-accounts.txt),
#      BSJ_OUT (evidence dir, default /tmp/verify-evidence/bsj-api). Prints "<status> <path>" then the body.
set -euo pipefail
user=$1 method=$2 path=$3 body=${4:-}
API=${BSJ_API:-http://127.0.0.1:8010}
PASS_FILE=${BSJ_PASS_FILE:-${TMPDIR:-/tmp}/bsj-verify/seed-accounts.txt}
OUT=${BSJ_OUT:-/tmp/verify-evidence/bsj-api}; mkdir -p "$OUT"
tokdir=${TMPDIR:-/tmp}/bsj-verify/tokens; mkdir -p "$tokdir"; chmod 700 "$tokdir"
tok="$tokdir/$user"
if [ ! -s "$tok" ]; then
  pw=$(awk -v u="$user" '$1==u{print $2}' "$PASS_FILE")
  [ -n "$pw" ] || { echo "no seeded password for $user in $PASS_FILE" >&2; exit 2; }
  python3 -c 'import json,sys;print(json.dumps({"username":sys.argv[1],"password":sys.argv[2]}))' "$user" "$pw" |
    curl -sf -X POST "$API/api/v1/auth/login" -H 'content-type: application/json' --data-binary @- |
    python3 -c 'import json,sys;print(json.load(sys.stdin)["access_token"])' > "$tok" || { rm -f "$tok"; echo "login failed for $user" >&2; exit 3; }
  chmod 600 "$tok"
fi
safe=$(echo "$user-$method-$path" | tr '/{}?&= ' '_______')
args=(-s -o "$OUT/$safe.json" -w '%{http_code}' -X "$method" "$API$path" -H "authorization: Bearer $(cat "$tok")")
[ -n "$body" ] && args+=(-H 'content-type: application/json' -d "$body")
code=$(curl "${args[@]}")
echo "$code $method $path"; cat "$OUT/$safe.json"; echo
