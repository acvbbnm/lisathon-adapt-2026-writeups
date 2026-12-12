# CAN You Keep a Secret writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | mob / Automotive, 298점 |
| 플래그 | `LISATHON{1s0tp_r34ss3mbly_uds_s33d_k3y}` |
| 플랫폼 제출 결과 | 오답 처리 없음 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 풀이 당시 확인: 파일만 있는 문제, 제출은 팀 |
| 풀이 기록 원본 | `work/can_you_keep_a_secret/` (notes.md, scripts/solve.py, cap/01_solve.txt) |

## 핵심 원리
1. E2E 보호가 CRC만 검사하고 카운터 연속성을 검사하지 않으면 캡처한 프레임을 다시 쏘는 replay가 통한다.
2. UDS SecurityAccess의 seed/key가 `key = rol32(seed ^ C, r)` 꼴의 선형 연산이면, seed/key 쌍 하나로 회전량 32가지만 남는다. 캡처에서 빠진 key 프레임 없이도 다른 레벨의 key를 계산할 수 있다.

## 주어진 것
`candump.log` (51프레임), `partial.dbc`, `E2E_profile.txt`, `ISO-TP_notes.txt`, `README.txt`. 서버 없음. 주차된 차가 02:14에 스스로 잠금 해제된 원인을 찾고, UDS ReadDataByIdentifier(DID 0xF190) 응답에 든 사건 기록을 복구한다.

## 풀이 단계
명령 하나로 Q1~Q3를 모두 처리했다: `python3 -I scripts/solve.py data/candump.log`

1. **왜 열렸나 (replay)**: 0x3A0 BCM_Unlock은 24ms 주기로 카운터 0..C까지 정상 진행한다. 그 뒤 0.812s, 1.312s, 1.812s에 500ms 간격으로 카운터 0,1,2 프레임이 다시 나온다. 바이트가 처음 세 프레임과 완전히 같고 CRC-8(poly 0x1D, init 0xFF, xorout 0xFF)도 유효하다. 첫 비정상 프레임은 `t=1760000000.812002 3A0#0100000000000057`.
2. **진단 세션 재구성 (ISO-TP)**: 10 03 → 27 01 seed `12345678` → 27 02 key `91A06110` 수락 → 22 F190 은 NRC 0x33 → 27 11 seed `9E3D71C4` → (27 12 key 프레임은 캡처에서 누락, 응답 67 12만 있음) → 22 F190 → 다중 프레임 0x62 응답(길이 42바이트, FF 1개 + CF 6개).
3. **key 복구**: 레벨 0x01 쌍으로 r=0..31 각각에 `C = ror32(key, r) ^ seed`를 구해 후보 32개. 각 후보로 레벨 0x11 key를 계산하고, 응답 데이터(62 F1 90 뒤 39바이트)를 SHA-256(key_be32 || block_be32) 스트림과 XOR해 본다. 전부 인쇄 가능한 결과는 r=3, C=0x00005A5A 하나뿐이다. key(0x11) = `F1E95CF4`.
4. **결과**: `LISATHON{1s0tp_r34ss3mbly_uds_s33d_k3y}` (39바이트 = 응답 데이터 길이와 일치).

## 검증
- 스크립트를 처음부터 한 번에 돌려 나온 값이고, 후보 32개 중 유일한 hit이다.
- 원본 파일 어디에도 평문 LISATHON 문자열이 없다(미끼 없음).
- 서버가 없어 제출 전 확인 수단은 없었다.

## 풀이 스크립트와 출력 (원본 그대로)

**스크립트: `work/can_you_keep_a_secret/scripts/solve.py`**

```python
#!/usr/bin/env python3
# CAN You Keep a Secret - solve. usage: python3 -I solve.py <candump.log>
import sys, re, hashlib, struct

def crc8(data, poly=0x1D, init=0xFF, xorout=0xFF):
    c = init
    for b in data:
        c ^= b
        for _ in range(8):
            c = ((c << 1) ^ poly) & 0xFF if c & 0x80 else (c << 1) & 0xFF
    return c ^ xorout

rol = lambda x, r: ((x << r) | (x >> (32 - r))) & 0xFFFFFFFF if r else x
ror = lambda x, r: rol(x, (32 - r) % 32)

frames = []
for line in open(sys.argv[1]):
    m = re.match(r'\((\d+\.\d+)\)\s+(\S+)\s+([0-9A-Fa-f]+)#([0-9A-Fa-f]*)', line.strip())
    if m:
        frames.append((float(m.group(1)), int(m.group(3), 16), bytes.fromhex(m.group(4))))

# --- Q1: unlock frames (0x3A0): counter / CRC ---
print("== 0x3A0 BCM_Unlock frames ==")
prev = None; prev_t = None
for t, cid, d in frames:
    if cid != 0x3A0: continue
    cnt = d[0] >> 4; cmd = d[0] & 0xF
    ok = crc8(d[:7]) == d[7]
    note = ""
    if prev is not None and cnt != (prev + 1) & 0xF: note += " COUNTER-JUMP(prev=%X)" % prev
    if prev_t is not None and abs((t - prev_t) - 0.024) > 0.002: note += " PERIOD=%.3fs" % (t - prev_t)
    print("%.6f %s cnt=%X cmd=%X crc_ok=%s%s" % (t, d.hex(), cnt, cmd, ok, note))
    prev, prev_t = cnt, t
print("== 0x3A1 BCM_Status CRC check ==")
print(all(crc8(d[:7]) == d[7] for t, cid, d in frames if cid == 0x3A1))

# --- Q2/Q3: UDS ---
print("== UDS ==")
resp = bytearray(); total = None; uds = []
for t, cid, d in frames:
    if cid not in (0x7E0, 0x7E8): continue
    pci = d[0] >> 4
    who = "T>" if cid == 0x7E0 else "E>"
    if pci == 0:
        uds.append((who, d[1:1 + (d[0] & 0xF)])); print(who, d[1:1 + (d[0] & 0xF)].hex())
    elif pci == 1:
        total = ((d[0] & 0xF) << 8) | d[1]; resp = bytearray(d[2:]); seq = 1
    elif pci == 2:
        assert (d[0] & 0xF) == seq & 0xF, "sequence gap"
        seq += 1; resp += d[1:]
    elif pci == 3:
        print(who, "FC", d.hex())
resp = bytes(resp[:total])
print("E> multi (%d bytes)" % total, resp.hex())
assert resp[:3] == bytes.fromhex("62f190")
enc = resp[3:]

# level 0x01: known seed/key pair -> candidates for (C, r) of key = rol32(seed ^ C, r)
seed1 = int.from_bytes(next(p for w, p in uds if w == "E>" and p[:2] == b"\x67\x01")[2:6], "big")
key1 = int.from_bytes(next(p for w, p in uds if w == "T>" and p[:2] == b"\x27\x02")[2:6], "big")
seed11 = int.from_bytes(next(p for w, p in uds if w == "E>" and p[:2] == b"\x67\x11")[2:6], "big")
print("seed1=%08X key1=%08X seed11=%08X (27 12 key frame missing in capture)" % (seed1, key1, seed11))

def keystream(key, n):
    out = b""; blk = 0
    while len(out) < n:
        out += hashlib.sha256(struct.pack(">II", key, blk)).digest(); blk += 1
    return out[:n]

hits = []
for r in range(32):
    C = ror(key1, r) ^ seed1
    assert rol(seed1 ^ C, r) == key1
    key11 = rol(seed11 ^ C, r)
    pt = bytes(a ^ b for a, b in zip(enc, keystream(key11, len(enc))))
    printable = all(32 <= c < 127 for c in pt)
    if printable or b"LISATHON" in pt:
        hits.append((r, C, key11, pt))
    print("r=%2d C=%08X key11=%08X printable=%s" % (r, C, key11, printable))
print("== hits ==")
for r, C, k, pt in hits:
    print("r=%d C=%08X key(level 0x11)=%08X ->" % (r, C, k), pt.decode())
```

**출력 원본: `work/can_you_keep_a_secret/cap/01_solve.txt`**

```text
# 2026-12-12 00:07:58 UTC
== 0x3A0 BCM_Unlock frames ==
1760000000.012000 0100000000000057 cnt=0 cmd=1 crc_ok=True
1760000000.036000 11000000000000ee cnt=1 cmd=1 crc_ok=True
1760000000.060000 2100000000000038 cnt=2 cmd=1 crc_ok=True
1760000000.084001 3100000000000081 cnt=3 cmd=1 crc_ok=True
1760000000.108001 4100000000000089 cnt=4 cmd=1 crc_ok=True
1760000000.132001 5100000000000030 cnt=5 cmd=1 crc_ok=True
1760000000.156001 61000000000000e6 cnt=6 cmd=1 crc_ok=True
1760000000.180001 710000000000005f cnt=7 cmd=1 crc_ok=True
1760000000.204001 81000000000000f6 cnt=8 cmd=1 crc_ok=True
1760000000.228002 910000000000004f cnt=9 cmd=1 crc_ok=True
1760000000.252002 a100000000000099 cnt=A cmd=1 crc_ok=True
1760000000.276002 b100000000000020 cnt=B cmd=1 crc_ok=True
1760000000.300002 c100000000000028 cnt=C cmd=1 crc_ok=True
1760000000.812002 0100000000000057 cnt=0 cmd=1 crc_ok=True COUNTER-JUMP(prev=C) PERIOD=0.512s
1760000001.312002 11000000000000ee cnt=1 cmd=1 crc_ok=True PERIOD=0.500s
1760000001.812002 2100000000000038 cnt=2 cmd=1 crc_ok=True PERIOD=0.500s
== 0x3A1 BCM_Status CRC check ==
True
== UDS ==
T> 1003
E> 5003003201f4
T> 2701
E> 670112345678
T> 270291a06110
E> 67020000
T> 22f190
E> 7f2233
T> 2711
E> 67119e3d71c4
E> 67120000
T> 22f190
T> FC 3000000000000000
E> multi (42 bytes) 62f1904851aad9723735d6f907b3737d3a0a6a92b69219539e1e47acf36f1188192a0debd92fa507d199
seed1=12345678 key1=91A06110 seed11=9E3D71C4 (27 12 key frame missing in capture)
r= 0 C=83943768 key11=1DA946AC printable=False
r= 1 C=5AE466F0 key11=89B22E69 printable=False
r= 2 C=365C4E3C key11=A184FFE2 printable=False
r= 3 C=00005A5A key11=F1E95CF4 printable=True
r= 4 C=1B2E5069 key11=51321AD8 printable=False
r= 5 C=96B95570 key11=10849681 printable=False
r= 6 C=5072D7FC key11=93E98E33 printable=False
r= 7 C=331716BA key11=9533BF56 printable=False
r= 8 C=02A5F619 key11=9887DD9C printable=False
r= 9 C=9A7C8648 key11=83EF1808 printable=False
r=10 C=56103E60 key11=B53E9320 printable=False
r=11 C=30266274 key11=D89D8570 printable=False
r=12 C=033D4C7E key11=03DBA9D0 printable=False
r=13 C=1AB0DB7B key11=B557F091 printable=False
r=14 C=967610F9 key11=D84F4212 printable=False
r=15 C=D0157538 key11=027E2714 printable=False
r=16 C=7324C7D8 key11=B61CED19 printable=False
r=17 C=22BC1EA8 key11=DED97902 printable=False
r=18 C=0A707210 key11=0F525134 printable=False
r=19 C=1E16444C key11=AC440159 printable=False
r=20 C=14255F62 key11=EA68A182 printable=False
r=21 C=113CD2F5 key11=6631E034 printable=False
r=22 C=93B0143E key11=7E836359 printable=False
r=23 C=52F6775B key11=4FE66583 printable=False
r=24 C=B25546E9 key11=2D2C6837 printable=False
r=25 C=C204DE30 key11=E8B8735F printable=False
r=26 C=7A2C125C key11=6390458E printable=False
r=27 C=2638746A key11=75C0282D printable=False
r=28 C=08324771 key11=5960F36B printable=False
r=29 C=9F375EFC key11=002145E7 printable=False
r=30 C=54B5D23A key11=B2A228FF printable=False
r=31 C=31749459 key11=D7A4F2CE printable=False
== hits ==
r=3 C=00005A5A key(level 0x11)=F1E95CF4 -> LISATHON{1s0tp_r34ss3mbly_uds_s33d_k3y}
```
