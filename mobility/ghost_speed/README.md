# Ghost Speed writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | mob, 157점 |
| 플래그 | `LISATHON{ghost_speed_b8b55ee385d366a95f696771}` |
| 플랫폼 제출 결과 | 오답 처리 없음 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 풀이 당시 확인: 해시형이라 로컬 확인 수단 없음, 제출은 팀 |
| 풀이 기록 원본 | `work/ghost_speed/` (notes.md, scripts/solve.py, cap/01_solve.txt, evidence.txt) |

## 핵심 원리
체크섬이 맞는 프레임이라도 수신 상태(롤링 카운터)와 맞지 않으면 재전송(replay)이다. 수신 ECU의 상태 기계를 protocol.md 그대로 구현해 "체크섬은 유효하지만 기대 카운터가 아닌" 0x180 프레임을 골라낸다. "이전에 본 payload와 같으면 재전송"으로 풀면 틀린다(카운터가 한 바퀴 돈 뒤의 정상 반복이 많다).

## 주어진 것
`ghost_speed.zip`: `can_capture.log` (651줄), `protocol.md`, `README_ko.md`, `README_zh.md`.

## protocol.md의 규칙 (구현한 그대로)
- 프레임: `(초.6자리) can0 ID#16hex`. 0x100, 0x321은 배경이라 제외.
- 0x180 payload: B0-1 속도(LE, /100), B2 페달, B3 브레이크, B4 카운터(0~15), B5 A0, B6 SUM, B7 XOR.
- SUM = (B0+…+B5)&0xFF, XOR = B0^…^B6^0x80^0x01. 둘 다 맞아야 유효.
- 수신 규칙: 첫 줄 수락(last=14). 체크섬이 틀리면 손상(무시, last 유지). 맞으면 expected=(last+1)%16, 같으면 수락하고 last 갱신, 다르면 재전송 증거에 추가하고 last 유지.
- 정규화: `timestamp|180|PAYLOAD` + LF, 파일 순서, 마지막 줄에도 LF. SHA-256 hex 앞 24글자가 플래그 본문.

## 풀이 단계
```
python3 -I scripts/solve.py can_capture.log evidence.txt
```
- 651줄 = 배경 210(0x100 105개, 0x321 105개) + 0x180 441개. 0x180 중 수락 420, 손상 12, **재전송 9**.
- 재전송 9개(줄 59, 127, 214, 316, 403, 468, 570, 604, 633): 모두 카운터가 기대값과 8 차이이고, 모두 앞서 수락된 프레임과 8바이트가 같다.
- 증거 파일(정규화 결과, 351바이트 = 39 × 9):

**출력 원본: `work/ghost_speed/evidence.txt`**

```text
1710000000.372654|180|260C32000CA01025
1710000000.835630|180|4A101E0008A0204D
1710000001.415445|180|020C160000A0C4FD
1710000002.070749|180|140D180002A0DBF9
1710000002.649698|180|140B30000AA0F9FD
1710000003.095349|180|260E1A0004A0F2E5
1710000003.783837|180|380F1C0006A00905
1710000004.030270|180|260C32000CA01025
1710000004.215067|180|140C24000EA0F2E1
```

## 검증
- 손상 12개는 SUM과 XOR이 둘 다 틀려서 "하나라도 틀리면"의 해석이 결과에 영향을 주지 않는다.
- 수락된 420개 중 388개는 이전에 나온 8바이트와 같다(정상 반복). payload 중복만으로 고르면 틀리는 함정임을 확인.
- 첫 줄 가정(카운터 14, 체크섬 유효), ASCII/LF/시각 엄격 증가를 assert로 확인.
- `sha256sum evidence.txt`와 스크립트의 해시가 일치.
- 한국어와 중국어 README는 같은 규칙이다.

## 풀이 스크립트와 출력 (원본 그대로)

**스크립트: `work/ghost_speed/scripts/solve.py`**

```python
#!/usr/bin/env python3
"""Ghost Speed solve (stdlib only): python3 -I solve.py <can_capture.log> [evidence_out]
Implements protocol.md sections 3-5 literally."""
import sys, re, hashlib, collections
LINE = re.compile(r"^\((\d{10}\.\d{6})\) can0 ([0-9A-F]{3})#([0-9A-F]{16})$")
raw = open(sys.argv[1], "rb").read()
assert raw.isascii() and b"\r" not in raw and raw.endswith(b"\n")
lines = raw.decode("ascii").split("\n")[:-1]
stats = collections.Counter(); evidence = []; last = None; prev_ts = None; seen = {}
for n, line in enumerate(lines, 1):
    m = LINE.match(line)
    assert m, (n, line)
    ts, cid, payload = m.groups()
    assert prev_ts is None or ts > prev_ts, "timestamps not strictly increasing at line %d" % n
    prev_ts = ts
    if cid != "180":
        stats["background " + cid] += 1; continue
    b = bytes.fromhex(payload)
    s = sum(b[0:6]) & 0xFF
    x = b[0] ^ b[1] ^ b[2] ^ b[3] ^ b[4] ^ b[5] ^ b[6] ^ 0x80 ^ 0x01
    ok = b[6] == s and b[7] == x
    if last is None:                      # first trusted frame
        assert n == 1 and ok and b[4] == 14, "first line is not the trusted frame"
        last = b[4]; stats["accepted"] += 1; seen[payload] = n; continue
    if not ok:
        stats["corrupted (ignored)"] += 1
        stats["  of which only SUM wrong"] += (b[6] != s and b[7] == x)
        stats["  of which only XOR wrong"] += (b[6] == s and b[7] != x)
        stats["  of which both wrong"] += (b[6] != s and b[7] != x)
        continue
    expected = (last + 1) % 16
    if b[4] == expected:
        last = b[4]; stats["accepted"] += 1
        stats["  accepted frames whose 8 bytes appeared before (normal repeat, not replay)"] += payload in seen
        seen.setdefault(payload, n)
    else:
        stats["replay evidence"] += 1
        stats["  replay payload seen earlier as accepted frame"] += payload in seen
        evidence.append("%s|%s|%s\n" % (ts, cid, payload))
        print("replay line %4d ts=%s payload=%s counter=%2d expected=%2d speed=%.2f first_seen_line=%s" % (n, ts, payload, b[4], expected, (b[0] + 256 * b[1]) / 100, seen.get(payload)))
print("lines:", len(lines))
for k, v in stats.items():
    print("%-75s %d" % (k, v))
blob = "".join(evidence).encode("ascii")
if len(sys.argv) > 2:
    open(sys.argv[2], "wb").write(blob)
d = hashlib.sha256(blob).hexdigest()
print("evidence bytes:", len(blob), "sha256:", d)
print("FLAG: LISATHON{ghost_speed_%s}" % d[:24])
```

**출력 원본: `work/ghost_speed/cap/01_solve.txt`**

```text
# 2026-12-12T00:21:30Z solve.py can_capture.log
replay line   59 ts=1710000000.372654 payload=260C32000CA01025 counter=12 expected= 4 speed=31.10 first_seen_line=47
replay line  127 ts=1710000000.835630 payload=4A101E0008A0204D counter= 8 expected= 0 speed=41.70 first_seen_line=16
replay line  214 ts=1710000001.415445 payload=020C160000A0C4FD counter= 0 expected= 8 speed=30.74 first_seen_line=4
replay line  316 ts=1710000002.070749 payload=140D180002A0DBF9 counter= 2 expected=10 speed=33.48 first_seen_line=7
replay line  403 ts=1710000002.649698 payload=140B30000AA0F9FD counter=10 expected= 2 speed=28.36 first_seen_line=44
replay line  468 ts=1710000003.095349 payload=260E1A0004A0F2E5 counter= 4 expected=12 speed=36.22 first_seen_line=10
replay line  570 ts=1710000003.783837 payload=380F1C0006A00905 counter= 6 expected=14 speed=38.96 first_seen_line=13
replay line  604 ts=1710000004.030270 payload=260C32000CA01025 counter=12 expected= 4 speed=31.10 first_seen_line=47
replay line  633 ts=1710000004.215067 payload=140C24000EA0F2E1 counter=14 expected= 6 speed=30.92 first_seen_line=25
lines: 651
accepted                                                                    420
background 100                                                              105
  accepted frames whose 8 bytes appeared before (normal repeat, not replay) 388
background 321                                                              105
corrupted (ignored)                                                         12
  of which only SUM wrong                                                   0
  of which only XOR wrong                                                   0
  of which both wrong                                                       12
replay evidence                                                             9
  replay payload seen earlier as accepted frame                             9
evidence bytes: 351 sha256: b8b55ee385d366a95f696771d0ecdff11e036c01664bce4b50c08a478fbbe9f8
FLAG: LISATHON{ghost_speed_b8b55ee385d366a95f696771}
```
