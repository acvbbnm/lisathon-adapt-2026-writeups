# Unpublished Positions writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | fin, 497점 |
| 플래그 | `LISATHON{th3_3xp0n3nt_n3v3r_f0ll0w3d_th3_curr3ncy}` |
| 플랫폼 제출 결과 | 오답 처리 없음 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 풀이 당시 확인: 원본 unseal.py의 HMAC 검증은 통과 |
| 풀이 기록 원본 | `work/unpublished_positions/` (notes.md, scripts/, cap/02~06, files/SPEC.md) |

## 핵심 원리
차분 검증(differential testing)으로 사양과 운영 엔진의 차이를 찾는다. SPEC 그대로 구현한 엔진으로 11/9 저널을 돌려 공개된 마감 포지션과 비교하고, 옵션을 하나씩 바꿔 공개값을 정확히 재현하는 단 하나의 일탈을 찾는다. 찾은 버그는 **AMEND가 통화를 바꿀 때 새 통화의 환율은 쓰지만 10^e의 지수 e는 처음 PAY 때 통화의 것을 그대로 쓰는 것**이다(예: KRW(e=0)로 넣은 지급을 USD(e=2)로 정정하면 값이 100배).

## 주어진 것
`journal_20261109.rtgj`, `journal_20261110.rtgj`, `eod_positions_20261109.csv`, `SPEC.md`, `flag.sealed`, `unseal.py`. 운영 엔진이 11/10에 냈을 24개 은행 마감 잔액을 `CODE=balance;…` 문자열로 unseal.py에 넣으면 플래그가 열린다.

## 풀이 단계
1. **파싱과 SPEC 그대로 구현** (`scripts/engine.py`): 24개 은행, 통화 7개, PAY 5,228 / AMEND 596 / CANCEL 259 / CUTOFF 1. SPEC 그대로는 9일 공개값과 24개 은행 **전부 불일치**.
2. **저널 조사** (`scripts/explore.py`, `cap/02_explore.txt`): seq, t_ms 단조 증가, 중복 없음. 10일 개시 잔액 = 9일 공개 마감 잔액(이월 상태 없음). AMEND 596건 중 375건이 통화를 바꾸고, 통화마다 minor_exponent가 0, 2, 3으로 다르다.
3. **옵션 하나씩 바꿔 보기** (`scripts/engine2.py`): 반올림(even/up/trunc/float), 우선순위 방향, ≥ 대 >, 작업 목록 FIFO/LIFO, 재등록 규칙, operator 검사, AMEND 자리 유지 여부, AMEND 통화 처리.
   - **`amend_cur=oldexp` 하나만 바꾸면 9일 24개 은행이 전부 정확히 일치(차이 합 0).** 다른 단일 옵션은 0개 일치.
4. **9일로 구분되지 않는 옵션 점검** (`cap/04_variants.txt`): 9일을 정확히 재현하는 변형 중 10일 결과가 달라지는 것은 release의 재등록 규칙을 바꾼 경우뿐인데, SPEC과 다른 동작이고 9일 자료로는 근거가 없어 SPEC 문구를 따랐다. 반올림은 half-even만 9일과 일치.
5. **10일 계산과 unseal** (`scripts/solve.py`): 9일 재현을 assert로 확인한 뒤 10일을 계산하고 답 문자열을 만든다.

## 재현
```
python3 -I scripts/solve.py <문제 파일 폴더>        # 표준 라이브러리만
```

## 검증
- 9일 공개 포지션 24개 은행이 정확히 재현된다(solve.py의 assert).
- 답 문자열이 HMAC 검증을 통과했고, 원본 unseal.py에 같은 문자열을 넣어도 같은 플래그가 나왔다(`cap/06_unseal_original.txt`).
- 플래그 문구("지수가 통화를 따라가지 않았다")가 찾은 원인과 일치한다. 미끼 문자열은 없었다.

## 풀이 스크립트와 출력 (원본 그대로)

**스크립트: `work/unpublished_positions/scripts/solve.py`**

```python
#!/usr/bin/env python3
"""Unpublished Positions solver.
usage: python3 -I solve.py <dir with journal_*.rtgj, eod_positions_20261109.csv, flag.sealed>
Production engine = SPEC rev 3.2 with ONE deviation found by diffing 9 Nov:
on AMEND the new currency's fixing rate is used, but the minor-unit exponent stays
that of the currency the payment was originally entered in (stale exponent)."""
import sys, os, csv, hashlib, hmac
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine2 import load, run

D = sys.argv[1]
W = os.path.dirname(D.rstrip('/')) if os.path.basename(D.rstrip('/')) == 'files' else D
OPT = dict(amend_cur='oldexp')      # everything else exactly as SPEC
j9, R9 = load(W, '20261109'); j10, R10 = load(W, '20261110')
pub = [(r['bank'], int(r['closing_balance_krw'])) for r in csv.DictReader(open(f'{W}/files/eod_positions_20261109.csv'))]
b9 = run(j9, R9, OPT)
assert [c for c, _ in j9['banks']] == [c for c, _ in pub]
assert b9 == [v for _, v in pub], 'model does not reproduce 9 Nov'
print('9 Nov reproduced exactly for', len(b9), 'banks')
assert [b for _, b in j10['banks']] == b9, '10 Nov opening != 9 Nov close'
b10 = run(j10, R10, OPT)
assert sum(b10) == sum(b9)
answer = ';'.join(f'{c}={v}' for (c, _), v in zip(j10['banks'], b10))
print('answer:', answer)

def _ks(key, n):
    out = b''; i = 0
    while len(out) < n:
        out += hashlib.sha256(key + i.to_bytes(4, 'big')).digest(); i += 1
    return out[:n]
blob = open(f'{W}/files/flag.sealed', 'rb').read()
salt, tag, ct = blob[5:21], blob[21:53], blob[53:]
k = hashlib.pbkdf2_hmac('sha256', answer.encode(), salt, 200_000, 64)
if hmac.compare_digest(tag, hmac.new(k[32:], ct, 'sha256').digest()):
    print('UNSEALED:', bytes(a ^ b for a, b in zip(ct, _ks(k[:32], len(ct)))).decode())
else:
    print('unseal: no')
```

**스크립트: `work/unpublished_positions/scripts/engine2.py`**

```python
#!/usr/bin/env python3
"""Parametrised RTGS engine for hunting the production engine's deviations from SPEC."""
import sys, itertools, csv, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import parse, decode, rhe, rhu, trunc

def fl(num, den): return int(round(num / den))
def fl2(amt, rate, e): return int(round(amt * (rate / 1e4) / 10**e))
ROUND = dict(even=rhe, up=rhu, trunc=trunc, float=fl)

def run(j, R, o):
    rnd = ROUND[o.get('round', 'even')]
    curs = j['curs']; nb = len(j['banks'])
    bal = [b for _, b in j['banks']]
    queues = [[] for _ in range(nb)]
    pay = {}
    arr = [0]
    def value(c, amt, ecur=None):
        code, e, rate = curs[c]
        if ecur is not None: e = curs[ecur][1]
        return rnd(amt * rate, 10**e * 10**4)
    prio = o.get('prio', 'high'); tie = o.get('tie', 'seq')
    def key(p):
        a = -p['pr'] if prio == 'high' else (p['pr'] if prio == 'low' else 0)
        b = p['seq'] if tie == 'seq' else p['arr']
        return (a, b)
    cmpgt = o.get('cmp', 'ge') == 'gt'
    wl = o.get('wl', 'fifo'); readd = o.get('readd', 'notonlist')
    def release(b):
        work = [b]; seen = {b}
        while work:
            x = work.pop(0) if wl == 'fifo' else work.pop()
            q = queues[x]
            while q and (bal[x] > q[0]['val'] if cmpgt else bal[x] >= q[0]['val']):
                h = q.pop(0); del pay[h['seq']]
                bal[x] -= h['val']; bal[h['r']] += h['val']
                r = h['r']
                if readd == 'notonlist':
                    if r not in work: work.append(r)
                elif readd == 'seen':
                    if r not in seen: seen.add(r); work.append(r)
                elif readd == 'notonlist_orcur':   # current bank counts as "on the list"
                    if r not in work and r != x: work.append(r)
                elif readd == 'always':
                    work.append(r)
                elif readd == 'never':
                    pass
    opchk = o.get('opchk', 'none')
    def opok(r, p):
        if opchk == 'none': return True
        if opchk == 'bank': return r['op'] // 100 == p['op'] // 100
        if opchk == 'same': return r['op'] == p['op']
        if opchk == 'diff': return r['op'] != p['op']     # four-eyes
    for r in R:
        t = r['t']
        if t == 1:
            arr[0] += 1
            p = dict(seq=r['seq'], s=r['s'], r=r['r'], pr=r['pr'], val=value(r['c'], r['amt']), c=r['c'], amt=r['amt'], op=r['op'], arr=arr[0])
            q = queues[p['s']]; q.append(p); q.sort(key=key); pay[p['seq']] = p
            release(p['s'])
        elif t == 2:
            p = pay.get(r['ref'])
            if p and opok(r, p):
                ac = o.get('amend_cur', 'new')
                if ac == 'new': p['val'] = value(r['c'], r['amt']); p['c'] = r['c']
                elif ac == 'oldexp': p['val'] = value(r['c'], r['amt'], p['c']); 
                elif ac == 'oldcur': p['val'] = value(p['c'], r['amt'])
                elif ac == 'oldexp_sticky': p['val'] = value(r['c'], r['amt'], p['c0'] if 'c0' in p else p['c']); p.setdefault('c0', p['c']); p['c'] = r['c']
                p['amt'] = r['amt']
                ap = o.get('amend_place', 'keep')
                if ap == 'reseq':
                    arr[0] += 1; p['seq_orig'] = p.get('seq_orig', p['seq']); p['arr'] = arr[0]
                    q = queues[p['s']]; q.remove(p)
                    k = lambda z: ((-z['pr'] if prio == 'high' else (z['pr'] if prio == 'low' else 0)), z.get('k2', z['seq']))
                    p['k2'] = r['seq']; q.append(p); q.sort(key=k)
                if o.get('amend_release', True): release(p['s'])
            elif o.get('miss_release', False):
                pass
        elif t == 3:
            p = pay.get(r['ref'])
            if p and opok(r, p):
                queues[p['s']].remove(p); del pay[p['seq']]
                if o.get('cancel_release', True): release(p['s'])
        elif t == 4:
            for q in queues: q.clear()
            pay.clear()
    return bal

def load(W, day):
    j = parse(f'{W}/files/journal_{day}.rtgj')
    R = [decode(r) for r in j['recs']]
    return j, R

if __name__ == '__main__':
    W = sys.argv[1]
    j, R = load(W, '20261109')
    pub = [int(r['closing_balance_krw']) for r in csv.DictReader(open(f'{W}/files/eod_positions_20261109.csv'))]
    assert sum(pub) == sum(b for _, b in j['banks']), 'published total != opening total'
    grid = dict(round=['even', 'up', 'trunc', 'float'], prio=['high', 'low', 'none'], tie=['seq'], cmp=['ge', 'gt'],
                wl=['fifo', 'lifo'], readd=['notonlist', 'seen', 'notonlist_orcur', 'always', 'never'],
                opchk=['none', 'same', 'diff'], amend_cur=['new', 'oldexp', 'oldcur'], amend_place=['keep', 'reseq'])
    keys = list(grid); res = []
    for combo in itertools.product(*grid.values()):
        o = dict(zip(keys, combo))
        try: bal = run(j, R, o)
        except Exception as e: continue
        m = sum(a == b for a, b in zip(bal, pub)); d = sum(abs(a - b) for a, b in zip(bal, pub))
        res.append((m, -d, o))
    res.sort(key=lambda x: (x[0], x[1]), reverse=True)
    for m, d, o in res[:15]: print(m, -d, o)
```

**스크립트: `work/unpublished_positions/scripts/engine.py`**

```python
#!/usr/bin/env python3
"""RTGS journal parser + settlement engine (spec rev 3.2), with switchable deviations."""
import struct, sys
from fractions import Fraction

def parse(path):
    d = open(path, 'rb').read()
    assert d[:4] == b'RTGJ', d[:4]
    ver, nb, day = struct.unpack_from('<HHI', d, 4)
    o = 12
    banks = []
    for _ in range(nb):
        code = d[o:o+8]; bal, = struct.unpack_from('<q', d, o+8); o += 16
        banks.append((code.decode('latin1'), bal))
    nc = d[o]; o += 1
    curs = []
    for _ in range(nc):
        code = d[o:o+3].decode('latin1'); e = d[o+3]; rate, = struct.unpack_from('<Q', d, o+4); o += 12
        curs.append((code, e, rate))
    recs = []
    while o < len(d):
        t, ln = d[o], d[o+1]; p = d[o+2:o+2+ln]; o += 2+ln
        recs.append((t, ln, p, o-2-ln))
    return dict(ver=ver, day=day, banks=banks, curs=curs, recs=recs, size=len(d), end=o)

def rhe(num, den):
    q, r = divmod(num, den)
    if 2*r > den or (2*r == den and q % 2 == 1): q += 1
    return q
def rhu(num, den):
    q, r = divmod(num, den)
    if 2*r >= den: q += 1
    return q
def trunc(num, den): return num // den
ROUND = dict(even=rhe, up=rhu, trunc=trunc)

def decode(rec):
    t, ln, p, off = rec
    if t == 1:
        seq, tms, s, r, c, pr, amt, op = struct.unpack('<IIBBBBQH', p[:22]); return dict(t=1, seq=seq, tms=tms, s=s, r=r, c=c, pr=pr, amt=amt, op=op, extra=p[22:], off=off)
    if t == 2:
        seq, tms, ref, c, amt, op = struct.unpack('<IIIBQH', p[:23]); return dict(t=2, seq=seq, tms=tms, ref=ref, c=c, amt=amt, op=op, extra=p[23:], off=off)
    if t == 3:
        seq, tms, ref, op = struct.unpack('<IIIH', p[:14]); return dict(t=3, seq=seq, tms=tms, ref=ref, op=op, extra=p[14:], off=off)
    if t == 4:
        seq, tms = struct.unpack('<II', p[:8]); return dict(t=4, seq=seq, tms=tms, extra=p[8:], off=off)
    return dict(t=t, raw=p, off=off)

def run(j, opt=None):
    opt = opt or {}
    rnd = ROUND[opt.get('round', 'even')]
    banks = j['banks']; curs = j['curs']
    bal = [b for _, b in banks]
    queues = [[] for _ in banks]   # list of payment dicts
    pay = {}                       # seq -> payment (queued only)
    def value(c, amt):
        code, e, rate = curs[c]
        return rnd(amt * rate, 10**e * 10**4)
    def key(p): return (-p['pr'], p['seq'])
    def release(b):
        work = [b]
        while work:
            x = work.pop(0)
            q = queues[x]
            while q and bal[x] >= q[0]['val']:
                h = q.pop(0); del pay[h['seq']]
                bal[x] -= h['val']; bal[h['r']] += h['val']
                if h['r'] not in work and (opt.get('requeue_self', True) or h['r'] != x):
                    work.append(h['r'])
    stats = dict(amend_hit=0, amend_miss=0, cancel_hit=0, cancel_miss=0, rejected=0, after_cutoff=0)
    cut = False
    for rec in j['recs']:
        r = decode(rec)
        if cut: stats['after_cutoff'] += 1
        if cut and opt.get('stop_at_cutoff', False): continue
        if r['t'] == 1:
            p = dict(seq=r['seq'], s=r['s'], r=r['r'], pr=r['pr'], val=value(r['c'], r['amt']), c=r['c'], amt=r['amt'])
            q = queues[p['s']]; q.append(p); q.sort(key=key); pay[p['seq']] = p
            release(p['s'])
        elif r['t'] == 2:
            p = pay.get(r['ref'])
            if p:
                stats['amend_hit'] += 1
                p['c'] = r['c']; p['amt'] = r['amt']; p['val'] = value(r['c'], r['amt'])
                release(p['s'])
            else: stats['amend_miss'] += 1
        elif r['t'] == 3:
            p = pay.get(r['ref'])
            if p:
                stats['cancel_hit'] += 1
                queues[p['s']].remove(p); del pay[p['seq']]
                release(p['s'])
            else: stats['cancel_miss'] += 1
        elif r['t'] == 4:
            cut = True
            stats['rejected'] += len(pay)
            for q in queues: q.clear()
            pay.clear()
    return bal, stats

if __name__ == '__main__':
    j = parse(sys.argv[1])
    print('ver', j['ver'], 'day', j['day'], 'banks', len(j['banks']), 'size', j['size'], 'end', j['end'])
    print('curs', j['curs'])
    from collections import Counter
    print('types', Counter((r[0], r[1]) for r in j['recs']))
    bal, st = run(j)
    print(st)
    for (c, o), b in zip(j['banks'], bal): print(c, o, b)
```

**출력 원본: `work/unpublished_positions/cap/05_solve.txt`**

```text
9 Nov reproduced exactly for 24 banks
answer: KOEXKRSE=241537064874;HVBKKRSE=55522108659;SHBKKRSE=6166024314;NACFKRSE=40358676524;CZNBKRSE=83597684870;IBKOKRSE=3763909770;KODBKRSE=7402240585;DAEBKR22=80934735941;PUSBKR2P=124922373;KWABKR22=80156850765;JEONKR22=223638414019;CJUBKR22=167721274079;KYNAKR22=352522840003;SCBLKRSE=688787362;CITIKRSX=119684351518;HSBCKRSE=650215595;BOFAKR2X=3394763246;CHASKRSX=145175990998;DEUTKRSE=2598053152;BNPAKRSE=50385597665;MHCBKRSE=11131803786;BOTKKRSX=3028827952;ICBKKRSE=332197560324;NFFCKRSE=226617301626
UNSEALED: LISATHON{th3_3xp0n3nt_n3v3r_f0ll0w3d_th3_curr3ncy}
```
