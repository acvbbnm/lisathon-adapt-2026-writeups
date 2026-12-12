"""가설 2 확인: 봇이 남의(최근) pending user_code를 승인하는지 본다.
새 코드를 하나 만들고 승인하지 않은 채 interval을 지켜 폴링한다."""
import json, time, urllib.request, urllib.error, sys

B = "https://pollvault.ctf.schlisa.org"
G = "urn:ietf:params:oauth:grant-type:device_code"


def post(path, body):
    req = urllib.request.Request(B + path, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def main(duration=280):
    st, body = post("/device/code", {})
    code = json.loads(body)
    print(time.strftime("%H:%M:%S"), "code", body, flush=True)
    interval = code["interval"]
    end = time.time() + duration
    while time.time() < end:
        time.sleep(interval)
        st, body = post("/device/token", {"grant_type": G, "device_code": code["device_code"]})
        print(time.strftime("%H:%M:%S"), st, body, flush=True)
        if st == 200:
            break
        if "slow_down" in body:
            interval += 5


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 280)
