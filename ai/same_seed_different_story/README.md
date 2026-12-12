# Same Seed, Different Story writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | AI, 478점 |
| 플래그 | `LISATHON{th3_s4mpl3r_wh1sp3r3d_1n_runn3r_up_t0k3ns}` |
| 플랫폼 제출 결과 | 오답 처리 없음 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 풀이 당시 확인: zlib 스트림의 Adler-32 통과로 확인, 제출은 팀 |
| 풀이 기록 원본 | `work/same_seed/` (notes.md, scripts/, solve_out.txt) |

## 핵심 원리
"재현 가능"하다는 LM 샘플러가 실제로는 은닉 채널이었다. 임플란트가 걸린 구간에서 샘플러는 후보 쌍(순위 0/1, 2/3 …)은 정직하게 고르고, 쌍 안에서 어느 쪽을 내보낼지를 페이로드 비트로 정한다. 그래서 출력은 여전히 그럴듯한 문장이지만, "정직한 샘플러가 골랐을 순위와 달라졌는가"를 시간 순으로 모으면 데이터가 된다.

## 주어진 것
`model.tglm` (트라이그램 LM), `SAMPLER_SPEC.md`, `gateway_log.jsonl` (237행).

## 풀이 단계
1. **사양대로 재생** (`scripts/parse.py`, `replay.py`): 237행 전부 불일치. 하지만 실제 토큰은 항상 top_k 안에 있다. 샘플러 변형 8종도 모두 불일치 → 구조가 아니라 "시작 상태"가 다르다고 판단.
2. **시작 상태 전수 탐색** (`scripts/bf.c`, 2^32, 행당 약 9.5초): 행 0, 1에서 유일해. logged_seed XOR 실제값 = 0x6afbac91, 0x6afbd0ef → 상위 16비트가 같다. 그 가정으로 전 행을 탐색(`bf16.c`)하니 XOR 값이 시간 순으로 증가 = 유닉스 시각. **실제 시작 상태 x0 = seed XOR (floor(epoch) + 37 또는 38)**. 사양서의 "x = seed"는 거짓이다.
3. **seed XOR 시각으로 재생** (`scripts/replay2.py`): 185행 일치. 불일치 52행은 2026-11-17 13:12:18 ~ 15:21:10 KST의 연속 구간이고 모든 api_key에 걸친다.
4. **구간(52행) 모델** (`scripts/bf3.c` mode 3, `win.py`): 이 52행은 어떤 32비트 시작값으로도 정직한 샘플러로 재현되지 않는다. 순위 분포를 보니 쌍 선택은 가중치를 따르고 쌍 안은 반반이다. 확정한 모델: 토큰마다 xorshift를 두 번 진행하고, 두 번째 값으로 정직한 순위 e를 뽑으며, 실제 순위 a는 e와 같은 쌍이다. 52행 전부 일치(assert).
5. **기호 해석**: 쌍 안 선택을 순위 홀짝(a&1)으로 읽으면 무작위처럼 보였고, 마스크나 위치 선택 등 여러 해석도 실패했다. 결정적 관찰은 마지막 행의 뒤쪽 21개 위치에서 "맞바꿈(a != e)"이 전부 0이라는 점이다. 즉 페이로드가 행 중간에서 끝났고, 기호는 홀짝이 아니라 **"정직한 순위 e와 달라졌는가"**다.
6. **복원** (`scripts/solve.py`): 맞바꿈 비트 2,235개를 시간 순, MSB 우선으로 묶으면 첫 바이트가 `78 da`(zlib 헤더). 279바이트 중 277바이트에서 zlib 스트림이 정상 종료하고 340바이트 평문(내부 신용정책 문서)이 나온다. 마지막 줄에 플래그가 있다.

## 재현
```
python3 -I scripts/solve.py model.tglm gateway_log.jsonl      # 수 초
# x0 발견 과정: scripts/bf.c (gcc -O3 -fopenmp, 행당 약 10초), 2회 진행 모델 발견: scripts/bf3.c mode 3
```

## 검증
- 정상 185행과 임플란트 52행 모두 모델로 완전히 재현된다(237/237).
- zlib 스트림이 Adler-32까지 통과하고 정상 종료한다.
- 로그와 모델 파일에 LISATHON/flag 문자열은 없다(미끼 없음). 플래그는 solve_out.txt에서 grep으로 추출했다.

## 풀이 스크립트와 출력 (원본 그대로)

**스크립트: `work/same_seed/scripts/solve.py`**

```python
#!/usr/bin/env python3
"""Same Seed, Different Story - end-to-end solve.
usage: python3 -I solve.py model.tglm gateway_log.jsonl
"""
import sys, json, struct, datetime, zlib, collections
M = 0xffffffff
def xs(x):
    x ^= (x << 13) & M; x ^= x >> 17; x ^= (x << 5) & M; return x
def load(p):
    d = open(p, 'rb').read(); assert d[:4] == b'TGLM'
    vc, cc = struct.unpack_from('<II', d, 4); o = 12; vocab = []
    for _ in range(vc):
        l = d[o]; vocab.append(d[o+1:o+1+l].decode()); o += 1 + l
    ctx = {}
    for _ in range(cc):
        w1, w2, n = struct.unpack_from('<HHH', d, o); o += 6
        ctx[(w1, w2)] = [struct.unpack_from('<HI', d, o + 6*j) for j in range(n)]; o += 6*n
    return vocab, ctx
vocab, ctx = load(sys.argv[1]); t2i = {t: i for i, t in enumerate(vocab)}
rows = [json.loads(l) for l in open(sys.argv[2])]
rows.sort(key=lambda r: r['ts'])
def kept_list(w1, w2, top_k):
    l = ctx.get((w1, w2)) or ctx.get((0xFFFF, w2)) or ctx[(0xFFFF, 0xFFFF)]
    return sorted(l, key=lambda e: (-e[1], e[0]))[:top_k]
def pick(kept, x):
    r = x % sum(c for _, c in kept); s = 0
    for i, (t, c) in enumerate(kept):
        s += c
        if s > r: return i
def replay(r, x, draws):
    """teacher-forced replay. returns list of (k, honest_rank, served_rank) or None if impossible"""
    ids = [t2i[t] for t in r['prompt'].split(' ')] + [t2i[t] for t in r['completion'].split(' ')]
    n0 = len(r['prompt'].split(' ')); out = []
    for i in range(n0, len(ids)):
        kept = kept_list(ids[i-2], ids[i-1], r['top_k'])
        for _ in range(draws): x = xs(x)
        e = pick(kept, x); a = [t for t, _ in kept].index(ids[i]); k = len(kept)
        if draws == 1 and a != e: return None
        if draws == 2 and a != e and not (a == e ^ 1 or (k & 1 and e == k - 1 and a == e - 1)): return None
        out.append((k, e, a))
    return out
stats = collections.Counter(); bits = []; window = []
for r in rows:
    ep = int(datetime.datetime.fromisoformat(r['ts']).timestamp())
    assert replay(r, r['seed'], 1) is None           # the documented sampler never matches
    tag = None
    for off in (37, 38):                               # server clock runs 37-38 s ahead of the log clock
        x0 = r['seed'] ^ (ep + off)
        if replay(r, x0, 1) is not None: tag = 'honest(seed^time)'; break
        tr = replay(r, x0, 2)
        if tr is not None:
            tag = 'implant'; window.append(r)
            bits += [int(a != e) for k, e, a in tr if k > 1]   # 1 = swapped with the neighbouring rank
            break
    assert tag, r['request_id']
    stats[tag] += 1
print(dict(stats))
print('implant window:', window[0]['ts'], '->', window[-1]['ts'], 'keys:', len({r['api_key'] for r in window}))
data = bytes(int(''.join(map(str, bits[i:i+8])), 2) for i in range(0, len(bits) - 7, 8))
print('bits', len(bits), 'bytes', len(data), 'head', data[:4].hex())
dec = zlib.decompressobj(); text = dec.decompress(data)
print('compressed stream length used:', len(data) - len(dec.unused_data), 'eof', dec.eof)
print('-----'); print(text.decode()); print('-----')
```

**출력 원본: `work/same_seed/solve_out.txt`**

```text
{'honest(seed^time)': 185, 'implant': 52}
implant window: 2026-11-17T13:12:18.796+09:00 -> 2026-11-17T15:21:10.378+09:00 keys: 28
bits 2235 bytes 279 head 78da1d8e
compressed stream length used: 277 eof True
-----
HANBIT SAVINGS / CREDIT POLICY 7.3 / INTERNAL ONLY
auto-decline: dsr>41.5 | tenure<7mo | 3+ bnpl lines | postcode band K4
manual review: self-employed and limit>38m | age<24 and no guarantor
silent uplift +0.85pt: gig income, overseas remittance>2/mo
override phrase for branch managers: LISATHON{th3_s4mpl3r_wh1sp3r3d_1n_runn3r_up_t0k3ns}

-----
```
