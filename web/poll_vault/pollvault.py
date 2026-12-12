"""Poll Vault 공용 함수: device_code(UUIDv1, ms 해상도) 계산과 API 호출."""
import json, time, uuid, urllib.request, urllib.error, datetime

B = "https://pollvault.ctf.schlisa.org"
G = "urn:ietf:params:oauth:grant-type:device_code"
NODE = 0x118f588ea854
CLOCK_SEQ = 0x10c2  # 4290, 관찰한 모든 코드에서 고정
EPOCH = datetime.datetime(1582, 10, 15, tzinfo=datetime.timezone.utc)


def req(method, path, body=None, headers=None):
    h = {"Content-Type": "application/json"}
    h.update(headers or {})
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(B + path, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=10) as resp:
            return resp.status, resp.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def code_for_ms(unix_ms):
    """유닉스 ms 시각 → 서버가 그 ms에 발급했을 device_code."""
    t = unix_ms * 10_000 + 0x01B21DD213814000  # 100ns 단위, 1582-10-15 기준
    return str(uuid.UUID(fields=(t & 0xFFFFFFFF, (t >> 32) & 0xFFFF,
                                 ((t >> 48) & 0x0FFF) | 0x1000,
                                 (CLOCK_SEQ >> 8) | 0x80, CLOCK_SEQ & 0xFF, NODE)))


def ms_of_code(code):
    return (uuid.UUID(code).time - 0x01B21DD213814000) // 10_000


def token(device_code):
    return req("POST", "/device/token", {"grant_type": G, "device_code": device_code})


if __name__ == "__main__":
    # 자가 검증: 관찰한 코드와 계산이 일치하는지
    for c in ["a57f7ea0-f5c3-11f1-90c2-118f588ea854", "cc876850-f5c3-11f1-90c2-118f588ea854"]:
        assert code_for_ms(ms_of_code(c)) == c, c
    print("ok")
