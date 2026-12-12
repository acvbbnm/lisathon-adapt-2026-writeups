#!/usr/bin/env python3
"""Submit the voucher from voucher.txt once the round interval allows it. Honors 429 retry_after_s."""
import sys, time
from hc import call

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
sid, voucher = open("voucher.txt").read().split()
voucher = int(voucher)
for _ in range(6):
    c, r, raw = call("/api/unlock", {"session": sid, "voucher": voucher})
    print(f"unlock {voucher}: {c} {raw.decode('utf-8','replace').strip()}")
    r = r or {}
    if c == 429 or "payouts clear only" in r.get("error", ""):
        time.sleep(float(r.get("retry_after_s", 1)) + 0.5)
        continue
    break
c, r, raw = call(f"/api/status?session={sid}")
print(f"status: {c} {raw.decode('utf-8','replace').strip()}")
