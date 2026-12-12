#!/usr/bin/env python3
"""Scope Creep solver: same flow as hauscloud_client.py, but logged, browser UA, status checks.
usage: py -3.13 -I solve.py [session]   (no session -> GET /api/session first)"""
import sys, time, json
from hc import call

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)


def status(sid):
    c, j, raw = call(f"/api/status?session={sid}")
    print(f"  [status] {c} {raw.decode('utf-8','replace').strip()}")
    return j


def main():
    if len(sys.argv) > 1:
        sid = sys.argv[1]
        bits = 46
    else:
        _, s, _ = call("/api/session")
        sid, bits = s["session"], s["voucher_bits"]
    print(f"session {sid}, {bits} bits")
    status(sid)
    voucher, i = 0, 0
    while i < bits:
        c, r, raw = call("/api/probe", {"session": sid, "index": i})
        if c == 429:
            w = (r or {}).get("retry_after_s", 1) + 0.2
            time.sleep(w)
            continue
        print(f"  probe {i}: {c} {raw.decode('utf-8','replace').strip()}")
        if c != 200 or r is None or "bit" not in r:
            print("unexpected probe response, stopping"); status(sid); return
        voucher |= int(r["bit"]) << i
        i += 1
        if i % 5 == 0:
            status(sid)
    print(f"voucher = {voucher} (hex {voucher:x}, last4 dec {str(voucher)[-4:]})")
    with open("voucher.txt", "w") as f:
        f.write(f"{sid} {voucher}\n")
    status(sid)
    for _ in range(120):
        c, r, raw = call("/api/unlock", {"session": sid, "voucher": voucher})
        print(f"  unlock: {c} {raw.decode('utf-8','replace').strip()}")
        if r and r.get("paid"):
            print("PAYOUT:", r.get("payout")); break
        if r and "payouts clear only" in r.get("error", ""):
            time.sleep(max(1.0, float(r.get("retry_after_s", 1)))); continue
        break
    status(sid)


if __name__ == "__main__":
    main()
