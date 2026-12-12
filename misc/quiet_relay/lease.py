import json, sys
sys.stdout.reconfigure(encoding="utf-8")
from rlib import call
c, s = call("/api/lease")
print(c, json.dumps(s, indent=1, ensure_ascii=False))
json.dump(s, open("lease.json", "w"), indent=1)
c, st = call("/api/status?session=" + s["session"])
print(c, json.dumps(st, indent=1, ensure_ascii=False))
