#!/usr/bin/env python3
"""Logged, in-scope HTTP helper for Scope Creep. Every request/response is appended to http_log.jsonl."""
import json, sys, time, urllib.request, urllib.error

BASE = "http://54.180.3.100:32521"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
LOG = "http_log.jsonl"


def call(path, body=None, method=None):
    data = None if body is None else json.dumps(body).encode()
    headers = {"User-Agent": UA}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            code, raw, hdrs = r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        code, raw, hdrs = e.code, e.read(), dict(e.headers)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"t": t, "utc": time.strftime("%H:%M:%S", time.gmtime(t)), "method": req.get_method(),
                            "path": path, "body": body, "status": code, "headers": hdrs,
                            "resp": raw.decode("utf-8", "replace")}) + "\n")
    try:
        return code, json.loads(raw or b"{}"), raw
    except ValueError:
        return code, None, raw


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    path = sys.argv[1]
    body = json.loads(sys.argv[2]) if len(sys.argv) > 2 else None
    c, j, raw = call(path, body)
    print(c)
    print(raw.decode("utf-8", "replace"))
