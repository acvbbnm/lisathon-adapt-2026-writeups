import json, sys, time
sys.stdout.reconfigure(encoding="utf-8")
from rlib import call
s = json.load(open("lease.json")); sid, bits = s["session"], s["seal_bits"]
seen = {int(k): v for k, v in json.load(open("bits.json")).items()}
assert len(seen) == bits and all(len(set(b for _, b in v)) == 1 for v in seen.values())
seal = sum(v[0][1] << i for i, v in seen.items())
print("seal =", seal, flush=True)
for _ in range(6):
    c, r = call("/api/commit", {"session": sid, "seal": seal})
    print("commit:", c, json.dumps(r, ensure_ascii=False), flush=True)
    if c == 429: time.sleep(r.get("retry_after_s", 1) + 0.5); continue
    if "commits only" in r.get("error", ""): time.sleep(1); continue
    break
