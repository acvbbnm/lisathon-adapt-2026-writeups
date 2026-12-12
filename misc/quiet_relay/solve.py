# Same flow as handout relay_client.py, only on the leased unit/register, with logging and consistency checks.
import json, sys, time
sys.stdout.reconfigure(encoding="utf-8")
from rlib import call
s = json.load(open("lease.json"))
sid, unit, reg, bits = s["session"], s["unit_id"], s["register"], s["seal_bits"]
print(f"lease: session {sid} unit {unit} reg {reg} bits {bits}", flush=True)
seen = {}   # idx -> list of (round, bit)
polls = 0
while len(seen) < bits or any(len(set(b for _, b in v)) > 1 for v in seen.values()):
    c, r = call("/api/poll", {"session": sid, "unit": unit, "register": reg})
    if c == 429:
        time.sleep(r.get("retry_after_s", 1) + 0.2); continue
    if "bit_index" not in r:
        print("unexpected poll reply:", c, r, flush=True); break
    polls += 1
    seen.setdefault(r["bit_index"], []).append((r["round"], r["bit"]))
    extra = {k: v for k, v in r.items() if k not in ("round", "bit_index", "bit")}
    print(f"round {r['round']}: bit[{r['bit_index']}]={r['bit']}  known={len(seen)}  extra={extra}", flush=True)
    if polls % 5 == 0:
        c2, st = call("/api/status?session=" + sid)
        print("status:", c2, st, flush=True)
    if polls > 120: print("too many polls; stop"); break
conflicts = {i: v for i, v in seen.items() if len(set(b for _, b in v)) > 1}
print("conflicts:", conflicts, flush=True)
json.dump({str(k): v for k, v in seen.items()}, open("bits.json", "w"), indent=1)
if conflicts or len(seen) < bits:
    print("NOT committing"); sys.exit(1)
seal = sum(v[0][1] << i for i, v in seen.items())
print("seal =", seal, hex(seal), flush=True)
c, st = call("/api/status?session=" + sid); print("pre-commit status:", c, st, flush=True)
while True:
    c, r = call("/api/commit", {"session": sid, "seal": seal})
    print("commit:", c, r, flush=True)
    if r.get("committed") or "commits only" not in r.get("error", ""): break
    time.sleep(1)
