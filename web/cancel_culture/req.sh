# usage: source req.sh; r GET /balance  |  r POST /pay '{"sku":"BUNDLE-01"}'
S=$(cat session.txt); B=https://cancelculture.ctf.schlisa.org
r(){ sleep 0.4; if [ -n "$3" ]; then curl -s -X "$1" -H "X-Session: $S" -H 'Content-Type: application/json' -d "$3" "$B$2"; else curl -s -X "$1" -H "X-Session: $S" "$B$2"; fi; echo; }
