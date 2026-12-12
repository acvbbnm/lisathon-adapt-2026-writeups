"""Reserve Price solver: binary search the hidden reserve via its sort position in /api/book.

Usage: py -3.13 solve.py <session>
Logs every raw response to log.jsonl. One request at a time, respects next_bid_in_s.
"""
import json, sys, time, urllib.request

BASE = "http://54.180.3.100:32503"
S = sys.argv[1]
LOG = open("log.jsonl", "a", encoding="utf-8")


def req(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, method=method,
                               headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=30) as resp:
        txt = resp.read().decode()
    LOG.write(json.dumps({"t": time.time(), "m": method, "p": path, "b": body, "r": txt}) + "\n")
    LOG.flush()
    return json.loads(txt)


def book():
    return req("GET", f"/api/book?session={S}")


def wait_ready():
    while True:
        b = book()
        w = float(b.get("next_bid_in_s", 0))
        if w <= 0:
            return b
        time.sleep(w + 0.7)


def bid(amount):
    wait_ready()
    r = req("POST", "/api/bid", {"session": S, "amount": amount})
    print("bid", amount, r, flush=True)
    b = book()
    print("book", json.dumps(b, ensure_ascii=False), flush=True)
    return r, b


def reserve_above(b):
    """True if RESERVE row is listed before 'you' row (direction calibrated below)."""
    names = [row["desk"] for row in b["book"]]
    return names.index("RESERVE") < names.index("you")


# Round 1 already done by hand: bid 2^51, RESERVE listed first.
# Calibration: bid 0. reserve >= 0, so RESERVE must be 'above'.
r, b = bid(0)
first_is_higher = reserve_above(b)
print("calibration: RESERVE listed first when reserve > bid:", first_is_higher, flush=True)
if b.get("cleared"):
    print("CLEARED", b); sys.exit()

def gt(b):  # reserve > our bid ?
    return reserve_above(b) == first_is_higher

lo, hi = 0, 4503599627370495
mid = 2251799813685248
round1_first = True  # observed manually in round 1
if round1_first == first_is_higher:
    lo = mid + 1
else:
    hi = mid
print("after r1:", lo, hi, flush=True)

while lo < hi:
    mid = (lo + hi) // 2
    r, b = bid(mid)
    if b.get("cleared") or r.get("cleared"):
        print("CLEARED at", mid, r, b, flush=True); break
    if gt(b):
        lo = mid + 1
    else:
        hi = mid
    print(f"round {b['round']}: lo={lo} hi={hi} width={hi-lo}", flush=True)

print("candidate reserve", lo, flush=True)
# keep bidding the candidate until round 46 clears
for _ in range(60):
    r, b = bid(lo)
    if b.get("cleared") or r.get("cleared") or "flag" in json.dumps(r).lower() or "flag" in json.dumps(b).lower():
        print("FINAL", json.dumps(r), json.dumps(b), flush=True)
        break
