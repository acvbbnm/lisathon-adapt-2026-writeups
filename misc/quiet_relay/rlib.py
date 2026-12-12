# logging wrapper around the handout's call(); same headers as handout (default urllib UA)
import json, sys, time, urllib.request, urllib.error, datetime
BASE = "http://54.180.3.100:32522"
LOG = "cap/http_log.jsonl"
def call(path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, data=data, headers={"Content-Type": "application/json"})
    t = datetime.datetime.utcnow().isoformat() + "Z"
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            code, raw = r.status, r.read()
    except urllib.error.HTTPError as e:
        code, raw = e.code, e.read()
    try: js = json.loads(raw or b"{}")
    except Exception: js = {"_raw": raw.decode("latin1")}
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"t": t, "path": path, "req": body, "code": code, "resp": js}, ensure_ascii=False) + "\n")
    return code, js
