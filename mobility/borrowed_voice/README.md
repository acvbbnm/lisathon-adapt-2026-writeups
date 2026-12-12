# Borrowed Voice writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | domain:ai (내용은 CAN 타이밍 포렌식), 499점 |
| 플래그 | `LISATHON{n0_tw0_cryst4ls_t1ck_th3_s4m3}` |
| 플랫폼 제출 결과 | 오답 처리 없음 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 풀이 당시 확인: 로컬 unseal.py의 HMAC 검증은 통과 |
| 풀이 기록 원본 | `work/borrowed_voice/` (notes.md, scripts/, cap/, out/answer.txt) |

## 핵심 원리
ECU마다 수정 발진자의 오차가 달라서 주기 메시지의 도착 시각이 고유한 기울기로 흐른다(클록 스큐 지문). 텔레매틱스 장치가 다른 ECU의 ID로 프레임을 보내면서 카운터와 체크 바이트를 완벽히 맞춰도, 보낸 장치의 클록은 숨길 수 없다. 한 카운터 주기(16프레임) 안에서는 밀림이 지터보다 작아 게이트웨이의 주기 단위 검사를 통과하지만, 여러 주기를 이어 보면 직선으로 드러난다.

## 주어진 것
`drive.tlg` (861,179바이트, 3분 캡처), `LOGGER_FORMAT.md`, `flag.sealed`, `unseal.py`. 서버 없음. 답은 "ID의 주인이 보내지 않은 프레임" 전부를 `ID#DATA` 줄로 적은 텍스트의 SHA-256이고, unseal.py가 PBKDF2 + HMAC으로 로컬 검증한다.

## 풀이 단계
1. **포맷 파싱** (`scripts/stats.py`): 헤더 tick_ns=50000, bitrate=500000. 66,243프레임, 전부 dlc 8, 체크 바이트 오류 0, ID 12개 모두 주기 메시지. 여분 프레임은 없어서 "주입 프레임은 격자 밖의 여분 프레임"이라는 첫 가설은 버렸다.
2. **클록 스큐 추정** (`scripts/tlg.py`, `scripts/skew.py`): 로거 스탬프가 프레임 끝 시각이라, CRC15와 스터프 비트까지 계산한 프레임 길이를 빼서 시작 시각으로 바꾼 뒤 ID별로 슬롯 번호에 직선을 맞췄다.
   - 묶음 A(0B6,1A4,2B4) -63.0ppm / B(0C4,1D0,2F2) -48.0ppm / C(35A,4F0) -22.0ppm / D(33C,3E1,412) +17.0ppm / **텔레매틱스 7A1 +158.0ppm**
   - 1D0, 2B4, 33C만 잔차가 크게 튄다(최대 1.5ms).
3. **잔차를 카운터 주기별로 보기** (`scripts/cycles.py`, `series.py`): 1D0의 잔차가 0에서 시작해 주기당 약 66us씩 선형으로 늘다가(= 206ppm = 158-(-48)) 카운터 F 다음 프레임에서 0으로 돌아온다. 그 구간은 텔레매틱스 클록으로 전송된 것이다. 구간은 항상 카운터 0에서 시작해 F에서 끝난다.
4. **전체 ID 구간 탐지** (`scripts/episodes2.py`): 깨끗한 ID에서 구한 묶음 스큐를 고정하고 구간을 찾았다. (처음 버전은 ID별 자유 맞춤이 주입 구간에 끌려가 틀린 스큐를 냈다.)
   - 1D0: 7개 구간, 2,256프레임
   - 2B4: 6개 구간, 400프레임
   - 33C: 5개 구간, 296프레임 (첫 구간은 캡처 시작 전에 이미 진행 중)
   - 나머지 9개 ID는 구간 없음.
5. **프레임 단위 교차 검증** (`scripts/classify.py`): 각 프레임이 주인 격자의 예정 시각으로 설명되는지(버스가 바빴던 구간 고려, 허용 ±80us) 검사. 구간 밖 프레임 중 주인 격자와 안 맞는 것 0개, 구간 안 프레임 중 텔레매틱스 격자와 안 맞는 것 0개.
6. **답 만들기** (`scripts/answer.py`): 2,952줄, sha256 `8ca77818cde7f23c710f204b90bf9a2f8f4a63ed2c517d6240a2c2aef4d62805`. 원본 unseal.py에 넣으니 HMAC 통과, 플래그 출력. 첫 후보에서 열렸다(시도 1회).

## 재현
```
sh scripts/solve.sh <문제 데이터 폴더> <출력 폴더>     # 표준 라이브러리만 사용
```

## 검증
- unseal.py의 HMAC 태그 검증 통과(원본 스크립트와, 수식을 옮긴 함수 둘 다).
- 5단계의 프레임 단위 검사에서 양쪽 불일치 0개.

## 풀이 스크립트 (원본 그대로)

**스크립트: `work/borrowed_voice/scripts/solve.sh`**

```bash
#!/bin/sh
# Borrowed Voice - reproduction (standard library only). Usage: sh solve.sh <challenge data dir> <out dir>
D=$(cd "$(dirname "$0")" && pwd)
python3 -I "$D/episodes2.py" "$1/drive.tlg" "$D"          # episode detection per ID (owner grid vs telematics clock)
python3 -I "$D/classify.py"  "$1/drive.tlg" "$D"          # every frame checked against owner / attacker grid
python3 -I "$D/answer.py"    "$1/drive.tlg" "$D" "$1/flag.sealed" "$2/answer.txt"   # answer text, sha256, unseal
```

**스크립트: `work/borrowed_voice/scripts/tlg.py`**

```python
# TLG1 parser + exact CAN frame length (with stuff bits). Library used by the other scripts.
import struct
def crc15(bits):
    crc = 0
    for b in bits:
        nxt = b ^ ((crc >> 14) & 1)
        crc = (crc << 1) & 0x7FFF
        if nxt: crc ^= 0x4599
    return crc
def frame_bits(can_id, data):
    """bit times on the wire for a classical 11-bit data frame: SOF..EOF (44+8n + stuff). Stuffing covers SOF..CRC."""
    dlc = len(data)
    bits = [0] + [(can_id >> i) & 1 for i in range(10, -1, -1)] + [0, 0, 0] + [(dlc >> i) & 1 for i in range(3, -1, -1)]
    for by in data: bits += [(by >> i) & 1 for i in range(7, -1, -1)]
    c = crc15(bits); bits += [(c >> i) & 1 for i in range(14, -1, -1)]
    stuff = 0; run = 1; last = bits[0]
    for b in bits[1:]:
        if b == last:
            run += 1
            if run == 5:
                stuff += 1; last = 1 - b; run = 1   # stuffed bit of opposite polarity starts a new run
        else:
            last = b; run = 1
    return len(bits) + stuff + 1 + 1 + 1 + 7      # + CRC delim, ACK, ACK delim, EOF(7)  -> 44+8n+stuff
def load(path):
    b = open(path, 'rb').read()
    assert b[:4] == b'TLG1'
    tick_ns, bitrate, start = struct.unpack_from('<IIQ', b, 4)
    off = 20; recs = []
    while off < len(b):
        tick, cid, dlc = struct.unpack_from('<HHB', b, off); off += 5
        recs.append((tick, cid, bytes(b[off:off + dlc]))); off += dlc
    assert off == len(b)
    return tick_ns, bitrate, start, recs
```

**스크립트: `work/borrowed_voice/scripts/common.py`**

```python
import sys, collections
import tlg
def prep(path):
    tick_ns, bitrate, start, recs = tlg.load(path)
    bit_us = 1e6 / bitrate; tick_us = tick_ns / 1e3
    t_end = []; wraps = 0; prev = None
    for tick, cid, d in recs:
        if prev is not None and tick < prev: wraps += 1
        prev = tick; t_end.append((wraps * 65536 + tick) * tick_us)
    dur = [tlg.frame_bits(c, d) * bit_us for _, c, d in recs]
    t_start = [t_end[i] - dur[i] for i in range(len(recs))]
    by = collections.defaultdict(list)
    for i, r in enumerate(recs): by[r[1]].append(i)
    return recs, t_start, t_end, by
def slots(ts):
    n = len(ts); dts = sorted(ts[k + 1] - ts[k] for k in range(n - 1)); per = round(dts[n // 2] / 1000) * 1000.0
    k = [0]
    for j in range(1, n): k.append(k[-1] + round((ts[j] - ts[j - 1]) / per))
    return per, k
```

**스크립트: `work/borrowed_voice/scripts/frames.py`**

```python
# per-frame view for one ID: residual vs owner grid, busy-window start, slack
import sys
sys.path.insert(0, sys.argv[2])
import episodes2 as E
recs, t_start, t_end = E.recs, E.t_start, E.t_end
def busy_start(i):
    """start time of the continuous busy period that ends where record i starts (== its own start if bus was idle)"""
    b = t_start[i]; p = i - 1
    while p >= 0 and b - t_end[p] < 150: b = t_start[p]; p -= 1
    return b, i - 1 - p
if __name__ == '__main__':
    cid = int(sys.argv[3], 16); j0 = int(sys.argv[4]); j1 = int(sys.argv[5])
    A = E.analyse(cid)
    for S in A['segs']:
        for j in S['seg']:
            if j0 <= j < j1:
                i = A['idx'][j]; b, nb = busy_start(i)
                ro = t_start[i] - S['res'][j]
                print('%5d rec=%6d t=%9.4f c=%X res=%6.0f blockers=%d slack=%6.0f prev=%s %s' % (j, i, A['ts'][j] / 1e6, A['ctr'][j], S['res'][j], nb, b - ro, ','.join('%03X' % recs[p][1] for p in range(i - nb, i)), recs[i][2].hex().upper()))
```

**스크립트: `work/borrowed_voice/scripts/skew.py`**

```python
# per-ID: frame START time (end stamp - exact frame length), linear fit over frame index, residual profile
import sys, collections
sys.path.insert(0, sys.argv[2])
import tlg
tick_ns, bitrate, start, recs = tlg.load(sys.argv[1])
bit_us = 1e6 / bitrate; tick_us = tick_ns / 1e3
t_end = []; wraps = 0; prev = None
for tick, cid, d in recs:
    if prev is not None and tick < prev: wraps += 1
    prev = tick; t_end.append((wraps * 65536 + tick) * tick_us)
t_start = [t_end[i] - tlg.frame_bits(recs[i][1], recs[i][2]) * bit_us for i in range(len(recs))]
by = collections.defaultdict(list)
for i, (tick, cid, d) in enumerate(recs): by[cid].append(i)
nominal = {}
for cid in sorted(by):
    idx = by[cid]; ts = [t_start[i] for i in idx]
    dts = sorted(ts[k + 1] - ts[k] for k in range(len(ts) - 1)); per = round(dts[len(dts) // 2] / 1000) * 1000.0
    nominal[cid] = per
    # slot index by nominal period (handles restarts / missing frames)
    k = [0]
    for j in range(1, len(ts)): k.append(k[-1] + round((ts[j] - ts[j - 1]) / per))
    n = len(ts); mk = sum(k) / n; mt = sum(ts) / n
    b = sum((k[j] - mk) * (ts[j] - mt) for j in range(n)) / sum((kk - mk) ** 2 for kk in k); a = mt - b * mk
    res = [ts[j] - (a + b * k[j]) for j in range(n)]
    print('%03X n=%d period=%.0fus fit=%.4fus skew=%+.1fppm slots=%d res[min %.0f max %.0f]us' % (cid, n, per, b, (b / per - 1) * 1e6, k[-1] + 1, min(res), max(res)))
    # profile: min residual per 10 s
    prof = collections.defaultdict(list)
    for j in range(n): prof[int((ts[j] - t_start[0]) / 10e6)].append(res[j])
    print('     min-res per 10s:', ' '.join('%.0f' % min(prof[s]) for s in sorted(prof)))
```

**스크립트: `work/borrowed_voice/scripts/episodes2.py`**

```python
# Owner grid with FIXED group skew (from clean IDs), offset by mode; residual per counter cycle; episodes; intersection estimate
import sys, statistics as st, bisect
sys.path.insert(0, sys.argv[2])
import common
recs, t_start, t_end, by = common.prep(sys.argv[1])
VERB = len(sys.argv) > 3 and sys.argv[3] == 'v'
SKEW = {0x0B6: -62.99, 0x1A4: -62.99, 0x2B4: -62.99, 0x0C4: -47.99, 0x2F2: -47.99, 0x1D0: -47.99,
        0x35A: -22.02, 0x4F0: -22.02, 0x3E1: 17.04, 0x33C: 17.04, 0x412: 17.04}
SKEWT = 157.99
def mode_center(vals, width=120):
    v = sorted(vals); best = (0, 0)
    for i, x in enumerate(v):
        j = bisect.bisect_right(v, x + width)
        if j - i > best[0]: best = (j - i, i)
    cnt, i = best
    return st.median(v[i:i + cnt]), cnt
def analyse(cid):
    idx = by[cid]; ts = [t_start[i] for i in idx]; per, k = common.slots(ts); n = len(ts)
    ctr = [recs[i][2][6] & 0xF for i in idx]
    b = per * (1 + SKEW[cid] * 1e-6); d = per * (SKEWT - SKEW[cid]) * 1e-6
    # segments: split where the gap is not a whole number of periods (ECU restart) or counter breaks
    cuts = [0]
    for j in range(1, n):
        gap = ts[j] - ts[j - 1]
        if ctr[j] != (ctr[j - 1] + k[j] - k[j - 1]) & 0xF or abs(gap - round(gap / per) * per) > 5000: cuts.append(j)
    cuts.append(n)
    out = []
    for s in range(len(cuts) - 1):
        seg = list(range(cuts[s], cuts[s + 1]))
        a, cnt = mode_center([ts[j] - b * k[j] for j in seg])
        res = {j: ts[j] - (a + b * k[j]) for j in seg}
        idle = {j: (t_start[idx[j]] - t_end[idx[j] - 1]) if idx[j] else 1e9 for j in seg}
        cyc = []; cur = []
        for j in seg:
            if ctr[j] == 0 and cur: cyc.append(cur); cur = []
            cur.append(j)
        cyc.append(cur)
        out.append(dict(seg=seg, res=res, idle=idle, cyc=cyc, a=a, cnt=cnt))
    return dict(cid=cid, idx=idx, ts=ts, per=per, k=k, ctr=ctr, b=b, d=d, segs=out)
if __name__ == '__main__':
    for cid in sorted(SKEW):
        A = analyse(cid); k = A['k']; ts = A['ts']; d = A['d']
        for S in A['segs']:
            seg, res, idle, cyc = S['seg'], S['res'], S['idle'], S['cyc']
            print('%03X seg j %d..%d period %.0f ms, owner grid mode holds %d/%d frames, telematics drift %.1f us/slot = %.0f us/cycle' % (cid, seg[0], seg[-1], A['per'] / 1000, S['cnt'], len(seg), d, 16 * d))
            med = [st.median([res[j] for j in g if idle[j] > 150] or [res[j] for j in g]) for g in cyc]
            thr = max(50, 16 * d * 0.9)
            hot = [m > thr for m in med]
            c = 0
            while c < len(cyc):
                if not hot[c]: c += 1; continue
                e = c
                while e + 1 < len(cyc) and hot[e + 1] and med[e + 1] > med[e] - 8 * d: e += 1
                js = [j for g in cyc[c:e + 1] for j in g if idle[j] > 150] or [j for g in cyc[c:e + 1] for j in g]
                r0 = st.median(res[j] - d * k[j] for j in js); kx = -r0 / d
                c0 = min((g[0] for g in cyc), key=lambda j: abs(k[j] - kx))
                print('   hot cycles %4d..%4d  t %7.2f..%7.2f s  peak med %5.0f | lines meet at slot %.1f; nearest cycle start j=%d (counter %X, slot %d, diff %+.1f) -> j %d..%d = %d frames = %.2f cycles' % (c, e, ts[cyc[c][0]] / 1e6, ts[cyc[e][-1]] / 1e6, max(med[c:e + 1]), kx, c0, A['ctr'][c0], k[c0], k[c0] - kx, c0, cyc[e][-1], cyc[e][-1] - c0 + 1, (cyc[e][-1] - c0 + 1) / 16))
                c = e + 1
            if VERB: print('   cycle medians:', ' '.join('%.0f' % m for m in med))
```

**스크립트: `work/borrowed_voice/scripts/classify.py`**

```python
# Per-frame consistency with the owner grid / attacker grid, given an episode list. Prints leftovers.
import sys
sys.path.insert(0, sys.argv[2])
import episodes2 as E, frames as F
recs, t_start, t_end = E.recs, E.t_start, E.t_end
TOL = 80.0
EPISODES = {   # cid -> list of (first j, last j) ; j = index among frames of that ID
    0x1D0: [(1128, 1447), (1784, 2119), (2392, 2759), (3688, 4007), (5832, 5991), (6216, 6567), (7800, 8199)],
    0x2B4: [(379, 442), (539, 586), (699, 810), (907, 986), (1579, 1626), (3179, 3226)],
    0x33C: [(0, 39), (840, 887), (1117, 1164), (1437, 1516), (1613, 1692)],
}
def consistent(S_i, B_i, R):          # could a frame released at R (+-TOL) have started at S_i given bus busy since B_i ?
    return (B_i - TOL) <= R <= (S_i + TOL)
def run(episodes, verbose=True):
    bad = {}
    for cid in sorted(E.SKEW):
        A = E.analyse(cid); k = A['k']; d = A['d']; eps = episodes.get(cid, [])
        n_own_bad = []; n_att_bad = []; amb = 0
        for S in A['segs']:
            for j in S['seg']:
                i = A['idx'][j]; B, nb = F.busy_start(i); Ro = t_start[i] - S['res'][j]
                ep = next((e for e in eps if e[0] <= j <= e[1]), None)
                if ep is None:
                    if not consistent(t_start[i], B, Ro): n_own_bad.append((j, round(S['res'][j]), nb))
                else:
                    # attacker grid anchored at the owner's ideal time of the episode's first frame; if the episode began before the capture use ctr-0 back-extrapolation given in ep[2]
                    k0 = ep[2] if len(ep) > 2 else k[ep[0]]
                    Ra = Ro + d * (k[j] - k0)
                    if not consistent(t_start[i], B, Ra): n_att_bad.append((j, round(S['res'][j]), round(S['res'][j] - d * (k[j] - k0)), nb))
                    elif consistent(t_start[i], B, Ro): amb += 1
        bad[cid] = (n_own_bad, n_att_bad)
        if verbose: print('%03X frames=%d episodes=%d (frames %d) | outside episodes but NOT owner-consistent: %d %s | inside but NOT attacker-consistent: %d %s | inside and also owner-consistent: %d' % (cid, len(A['idx']), len(eps), sum(e[1] - e[0] + 1 for e in eps), len(n_own_bad), n_own_bad[:14], len(n_att_bad), n_att_bad[:10], amb))
    return bad
if __name__ == '__main__':
    run(EPISODES)
```

**스크립트: `work/borrowed_voice/scripts/answer.py`**

```python
# Build the answer text from an episode list, hash it, and check it against flag.sealed (same maths as unseal.py, re-implemented).
import sys, hashlib, hmac
sys.path.insert(0, sys.argv[2])
import episodes2 as E
def unseal(blob, answer):
    salt, tag, ct = blob[5:21], blob[21:53], blob[53:]
    k = hashlib.pbkdf2_hmac('sha256', answer.encode(), salt, 200_000, 64)
    if not hmac.compare_digest(tag, hmac.new(k[32:], ct, 'sha256').digest()): return None
    ks = b''; i = 0
    while len(ks) < len(ct): ks += hashlib.sha256(k[:32] + i.to_bytes(4, 'big')).digest(); i += 1
    return bytes(a ^ b for a, b in zip(ct, ks)).decode()
def build(episodes):
    recs = E.recs; sel = []
    for cid, eps in episodes.items():
        idx = E.by[cid]
        for e in eps: sel += [idx[j] for j in range(e[0], e[1] + 1)]
    sel.sort()
    text = '\n'.join('%03X#%s' % (recs[i][1], recs[i][2].hex().upper()) for i in sel)
    return sel, text, hashlib.sha256(text.encode()).hexdigest()
if __name__ == '__main__':
    import classify
    blob = open(sys.argv[3], 'rb').read()
    sel, text, h = build(classify.EPISODES)
    print('frames', len(sel), 'first', text.split('\n')[0], 'last', text.split('\n')[-1])
    print('sha256', h)
    print('unseal:', unseal(blob, h))
    if len(sys.argv) > 4: open(sys.argv[4], 'w').write(text)
```

**출력 원본: `work/borrowed_voice/cap/02_skew.txt`**

```text
0B6 n=18001 period=10000us fit=9999.3708us skew=-62.9ppm slots=18001 res[min -86 max 283]us
     min-res per 10s: -74 -73 -74 -75 -75 -77 -83 -76 -76 -77 -73 -80 -81 -76 -79 -77 -81 -86
0C4 n=18001 period=10000us fit=9999.5203us skew=-48.0ppm slots=18001 res[min -81 max 289]us
     min-res per 10s: -77 -75 -76 -74 -75 -74 -78 -72 -72 -75 -75 -78 -74 -74 -78 -79 -81 -78
1A4 n=9001 period=20000us fit=19998.7403us skew=-63.0ppm slots=9001 res[min -77 max 263]us
     min-res per 10s: -74 -73 -76 -76 -71 -75 -73 -72 -74 -72 -73 -77 -71 -71 -72 -75 -72 -75
1D0 n=9000 period=20000us fit=19999.0434us skew=-47.8ppm slots=9000 res[min -274 max 1496]us
     min-res per 10s: -236 -241 -241 -249 -238 -247 -248 -254 -258 -255 -256 -260 -255 -262 -268 -274 -268 -250
2B4 n=3601 period=50000us fit=49996.8199us skew=-63.6ppm slots=3601 res[min -177 max 1185]us
     min-res per 10s: -177 -171 -162 -163 -145 -149 -138 -139 -124 -121 -105 -90 -101 -97 -88 -93 -83 -74
2F2 n=1800 period=100000us fit=99995.1993us skew=-48.0ppm slots=1800 res[min -74 max 220]us
     min-res per 10s: -68 -69 -64 -70 -71 -60 -64 -74 -69 -67 -60 -61 -66 -66 -69 -64 -67 -71
33C n=1798 period=100000us fit=100022.0500us skew=+220.5ppm slots=1800 res[min -12827 max 11637]us
     min-res per 10s: 4893 2844 865 -1094 -3201 -5256 -7285 -9362 -11363 -12827 9073 7062 5017 2956 1767 -1078 -3117 -5162
35A n=1801 period=100000us fit=99997.7859us skew=-22.1ppm slots=1801 res[min -94 max 476]us
     min-res per 10s: -92 -90 -86 -94 -80 -91 -87 -77 -81 -79 -74 -67 -69 -71 -64 -70 -71 -66
3E1 n=900 period=200000us fit=199878.5714us skew=-607.1ppm slots=901 res[min -36135 max 39125]us
     min-res per 10s: -21538 -15318 -9095 -2775 3496 9617 15887 22164 28434 -36135 -34452 -28185 -22009 -15790 -9516 -3251 2973 9200
412 n=360 period=500000us fit=500109.9260us skew=+219.9ppm slots=360 res[min -12717 max 11723]us
     min-res per 10s: 5068 3021 967 -1026 -3131 -5073 -7170 -9172 -11269 -12717 9234 7188 5187 3193 1144 -858 -2957 -4961
4F0 n=180 period=1000000us fit=999978.0891us skew=-21.9ppm slots=180 res[min -100 max 438]us
     min-res per 10s: -79 -82 -70 -53 -58 -58 -76 -72 -85 -78 -55 108 -37 -80 -77 -76 -100 -83
7A1 n=1800 period=100000us fit=100015.7988us skew=+158.0ppm slots=1800 res[min -88 max 421]us
     min-res per 10s: -83 -74 -76 -73 -79 -82 -71 -82 -77 -84 -74 -67 -83 -69 -80 -88 -83 -82
```

**출력 원본: `work/borrowed_voice/cap/11_answer_try1.txt`**

```text
frames 2952 first 33C#1B2D00D23CA4A8E8 last 33C#2413026CDEB6AFA2
sha256 8ca77818cde7f23c710f204b90bf9a2f8f4a63ed2c517d6240a2c2aef4d62805
unseal: LISATHON{n0_tw0_cryst4ls_t1ck_th3_s4m3}
```
