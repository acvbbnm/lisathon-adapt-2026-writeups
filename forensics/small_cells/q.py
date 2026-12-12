"""Gateway client: one request at a time, waits for the session's next round.
Usage: py -3.13 q.py count '<json any_of list>' [label]
       py -3.13 q.py status
       py -3.13 q.py claim a.b.c.d:port
Every request/response is appended to rounds.jsonl.
"""
import json, sys, time, urllib.request, datetime

BASE = "http://54.180.3.100:32508"
SESSION = open("session.txt").read().strip()


def http(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def status():
    return json.loads(http("GET", f"/api/status?session={SESSION}")[1])


def wait_round():
    st = status()
    w = st.get("next_round_in_s", 0)
    if w and w > 0:
        time.sleep(w + 0.5)
    return st


def log(kind, req, code, resp, label=""):
    with open("rounds.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"t": datetime.datetime.now(datetime.UTC).isoformat(), "kind": kind,
                            "label": label, "req": req, "code": code, "resp": resp},
                           ensure_ascii=False) + "\n")


def count(any_of, label=""):
    st = wait_round()
    body = {"session": SESSION, "any_of": any_of}
    code, resp = http("POST", "/api/count", body)
    log("count", any_of, code, resp, label)
    return code, resp, st


def claim(src):
    wait_round()
    body = {"session": SESSION, "src": src}
    code, resp = http("POST", "/api/claim", body)
    log("claim", src, code, resp)
    return code, resp


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cmd = sys.argv[1]
    if cmd == "status":
        print(status())
    elif cmd == "count":
        lab = sys.argv[3] if len(sys.argv) > 3 else ""
        code, resp, st = count(json.loads(sys.argv[2]), lab)
        print(st.get("round"), code, resp)
    elif cmd == "claim":
        print(claim(sys.argv[2]))
