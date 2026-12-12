# Black Bar writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | documents/privacy + fin, 190점 |
| 플래그 | `LISATHON{MH-68041_MH-82902_MH-12975}` |
| 플랫폼 제출 결과 | 오답 처리 없음 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 풀이 당시 확인: 제출은 팀이 했고 정답 여부가 기록에 없다. A, B는 유일 일치, C는 약 95% 확신 |
| 풀이 기록 원본 | `work/black_bar/` (notes.md = 시간순 기록, report.md = 보고서, scripts/ = 코드, cap/ 또는 out/ = 출력 원본) |

아래 본문은 풀이 직후 작성한 보고서(`work/black_bar/report.md`)이다.

## 요약
텍스트를 실제로 삭제하는 리댁션이었지만, 삭제한 문자열의 **전진폭**이 PDF 콘텐츠 스트림의 TJ 배열 숫자로 그대로 남았고, 임베드된 **폰트 서브셋**에는 삭제 전 문서가 쓰던 글자(ø)가 남았다. 폭+커닝으로 A, B를 유일하게 특정하고, 폭이 같은 C 후보 3명은 서브셋 글리프로 갈랐다. 걸린 시간 약 5분.

플래그: `LISATHON{MH-68041_MH-82902_MH-12975}`
- A = Hyun-woo Baek (MH-68041), B = Yuna Tavares (MH-82902), C = Bjørn Halvorsen (MH-12975)

## 단계별 풀이
1. **구조 확인** (`scripts/dump.py`): 객체 13개, 증분 저장/주석/XMP 없음. 페이지 콘텐츠 스트림을 풀어 보면 가림막 자리에 문자열 대신 큰 음수가 있다.
   - A: `[(…the head of the equities desk, ) -7949.238 (,)] TJ` (10.5pt, Tw -0.218)
   - B: `[ -644.211 87 -2790.053 78 -3245.263 (: “Same as yesterday…)] TJ` (9.5pt, Tc -0.15)
   - C: `[(…compliance officer) 110 (, ) -8252 (, escalated…)] TJ` (8pt, Tw -0.017/em)
2. **숫자의 의미**: TJ 숫자는 1/1000 em 단위의 가로 이동. 도구는 지운 문자열마다 `-(글자폭 합 + Tc×글자수 + Tw×공백수)`를 넣었고, 문자열 사이 커닝 값(87, 78)은 그대로 뒀다. 확인: 644.211 + 0.15/9.5×1000 = 660 = 'Y'의 폭.
3. **폰트 계량**: 폰트 사전의 /Widths(WinAnsi)와 임베드 TrueType의 kern 표(161쌍)를 읽는다(`scripts/fonts.py`). 보이는 본문 56줄을 같은 규칙으로 다시 조판해 원본 TJ 배열과 56/56 일치함을 확인(모델 검증).
4. **대조** (`scripts/solve.py`): register.csv 1,800명의 이름(및 성만, 호칭, 순서 바꿈 등 변형)을 앞뒤 문맥 문자와 함께 조판해, 지워졌을 때 남을 숫자열을 계산하고 관측값과 비교(허용 오차 0.01).
   - A: 일치 1명, Hyun-woo Baek.
   - B: 숫자열 5개가 모두 일치하는 사람 1명, Yuna Tavares (Y | una T | avares).
   - C: 이름 그대로 일치 3명 (Celine Robinson, Bjørn Halvorsen, Ji-woo Gutiérrez).
5. **서브셋 글리프로 C 확정**: 임베드 폰트는 삭제 전 문서에 쓰인 글자만 담는다. 서브셋에 `ø`가 있는데 보이는 본문에는 없고, A·B 이름과 계좌번호에도 없다 → C 이름에 ø. 또 `G`, `é`가 서브셋에 없다 → Gutiérrez 불가. 따라서 Bjørn Halvorsen.

## 재현
```
python3 -m venv venv && venv/bin/pip install pypdf fonttools
venv/bin/python -I scripts/solve.py decision_CMCB-2026-0417_public.pdf register.csv
```
출력 원본: `cap/01_solve_embedded_kern.txt`. 1회 실행, 결과 결정적(무작위 요소 없음).

## 왜 통했나
- PDF는 글자를 "문자열 + 위치 보정 숫자"로 그린다. 글자를 지워도 뒤따르는 글자가 제자리에 있으려면 지운 폭만큼의 이동이 남아야 하고, 이 도구는 그 값을 소수 셋째 자리까지 남겼다. 비례폭 폰트에서는 글자마다 폭이 달라서 이름의 폭 합이 일종의 지문이 된다. 커닝 위치까지 남으면(B) 어느 글자 사이에 어떤 글자쌍이 있는지도 드러난다.
- 폰트 서브셋은 리댁션 전에 만들어져 다시 줄이지 않았기 때문에, 본문에서 사라진 글자가 폰트 안에 남았다.
- 막대 사각형 폭도 같은 정보를 준다(폭×크기/1000 + 여백 1.6pt).

## 플래그와 검증
- `LISATHON{MH-68041_MH-82902_MH-12975}`. 오프라인 문제라 서버 검증은 없고 제출은 팀이 한다.
- 확신: A, B는 유일 일치. C는 약 95%. 차점은 Henry Sørlie (MH-45902): "Mr Henry Sørlie"로 적혔을 때만 폭이 맞는데, A가 같은 구문에서 호칭 없이 쓰여 관례와 어긋난다.

## 배운 점
- "텍스트가 진짜 삭제된" 리댁션 PDF는 콘텐츠 스트림을 직접 풀어 TJ 배열의 비정상적으로 큰 숫자, Tw/Tc, 막대 `re` 좌표부터 본다.
- 임베드 폰트의 글리프 목록과 보이는 텍스트의 글자 집합의 차이를 구한다.
- 후보 대조 전에 보이는 텍스트로 폭/커닝 모델을 검증하면 오탐 걱정이 없다. `solve.py`의 `tj()`와 `gaps()`는 재사용 가능.

## 부록: 풀이 스크립트 (원본 그대로)

**스크립트: `work/black_bar/scripts/solve.py`**

```python
#!/usr/bin/env python3
"""Black Bar solver: recover redacted names from TJ advance numbers + font metrics.
usage: python -I solve.py <pdf> <register.csv> [system DejaVuSerif.ttf]"""
import sys, io, re, csv, itertools
import pypdf
from fontTools.ttLib import TTFont

pdf, reg = sys.argv[1], sys.argv[2]
r = pypdf.PdfReader(pdf)
fontobj = r.get_object(3)
W = {32+i: int(w) for i, w in enumerate(fontobj['/Widths'])}
emb = TTFont(io.BytesIO(r.get_object(1).get_data()))
full = TTFont(sys.argv[3]) if len(sys.argv) > 3 else None

def kern_pairs(f):
    d = {}
    if 'kern' in f:
        for t in f['kern'].kernTables:
            d.update(t.kernTable)
    return d
cmap = emb.getBestCmap()
KE = kern_pairs(emb)
upm = emb['head'].unitsPerEm
print('upm', upm, 'embedded kern pairs', len(KE))
if full:
    KF = kern_pairs(full); fcmap = full.getBestCmap(); fupm = full['head'].unitsPerEm
    print('full font upm', fupm, 'kern pairs', len(KF))

def w(ch):
    return W[ch.encode('cp1252')[0]]
def kern(a, b):
    """TJ number between a and b (positive = tighten), in 1/1000 em"""
    if full:
        ga, gb = fcmap.get(ord(a)), fcmap.get(ord(b))
        v = KF.get((ga, gb), 0); return round(-v * 1000 / fupm)
    ga, gb = cmap.get(ord(a)), cmap.get(ord(b))
    if ga is None or gb is None: return None
    v = KE.get((ga, gb), 0); return round(-v * 1000 / upm)

def tj(s):
    """render string to TJ-like list [str, num, str, ...]"""
    out = []; cur = s[0]
    for a, b in zip(s, s[1:]):
        k = kern(a, b)
        if k:
            out.append(cur); out.append(k); cur = b
        else: cur += b
    out.append(cur); return out

# ---- 1. validate the kerning model on the visible text
streams = [r.get_object(7).get_data().decode('cp1252'), r.get_object(8).get_data().decode('cp1252')]
def parse_tj(arr):
    items = []
    for m in re.finditer(r'\(((?:\\.|[^\\)])*)\)|(-?[\d.]+)', arr):
        if m.group(1) is not None:
            s = re.sub(r'\\(\d{3})', lambda x: bytes([int(x.group(1), 8)]).decode('cp1252'), m.group(1))
            s = re.sub(r'\\(.)', r'\1', s); items.append(s)
        else: items.append(float(m.group(2)))
    return items
ok = bad = 0; visible = set()
for st in streams:
    for line in st.splitlines():
        m = re.search(r'/(F\d) [\d.]+ Tf.*\[(.*)\] TJ', line)
        if not m or m.group(1) != 'F1': continue
        items = parse_tj(m.group(2))
        for it in items:
            if isinstance(it, str): visible.update(it)
        if any(isinstance(i, float) and abs(i) > 500 for i in items): continue
        text = ''.join(i for i in items if isinstance(i, str))
        mine = tj(text)
        if mine == [int(i) if isinstance(i, float) else i for i in items]: ok += 1
        else: bad += 1; print('MISMATCH', items, mine)
print('kerning model check on visible F1 lines: ok', ok, 'bad', bad)

# ---- 2. glyphs in the subset that never appear in visible text
sub = {chr(c) for c in cmap}
only_hidden = sorted(sub - visible)
print('subset glyphs not in visible F1 text:', only_hidden)
not_in_subset = sorted(set('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz') - sub)
print('letters absent from the subset:', not_in_subset)

# ---- 3. observed redaction gaps
# A: 10.5pt, Tw -0.218, Tc 0: [(…desk, ) -7949.238 (,)]
# B: 9.5pt, Tc -0.15, Tw 0:   [ -644.211 87 -2790.053 78 -3245.263 (: …)]
# C: Tf 1 scaled 8 by Tm, Tw -0.017, Tc 0: [(…officer) 110 (, ) -8252 (, escalated…)]
def gaps(s, fs, tc, tw, before='', after=''):
    """return the TJ numbers the redactor would leave: each string chunk -> -(advance), kerns kept"""
    full_s = before + s + after
    arr = tj(full_s)
    # walk and cut out only the part belonging to s
    res = []; pos = 0
    for it in arr:
        if isinstance(it, str):
            a, b = pos, pos + len(it)
            lo, hi = max(a, len(before)), min(b, len(before) + len(s))
            if lo < hi:
                part = full_s[lo:hi]
                try: adv = sum(w(c) for c in part)
                except Exception: return None
                adv += (tc * len(part) + tw * part.count(' ')) * 1000 / fs
                res.append(-round(adv, 3))
            if a < len(before) and b > len(before): res.append('JOIN_BEFORE') if False else None
            pos = b
        else:
            if len(before) <= pos <= len(before) + len(s): res.append(it)
    return res

rows = list(csv.DictReader(open(reg, encoding='utf-8')))
print('register rows', len(rows), 'columns', list(rows[0].keys()))
def variants(name):
    parts = name.split()
    first, last = parts[0], parts[-1]
    v = {'full': name, 'last': last, 'first': first, 'last, first': f'{last}, {first}',
         'last first': ' '.join(parts[1:] + [first]), 'F. Last': f'{first[0]}. {" ".join(parts[1:])}',
         'F Last': f'{first[0]} {" ".join(parts[1:])}', 'LAST First': f'{last.upper()} {first}', 'upper': name.upper(), 'lower': name.lower(),
         'nospace': name.replace(' ', ''), 'first.last': f'{first}.{last}'.lower(), 'firstL': first + last[0], 'first L.': f'{first} {last[0]}.', 'first L': f'{first} {last[0]}'}
    for t in ('Mr', 'Ms', 'Mrs', 'Dr', 'Mr.', 'Ms.', 'Mrs.', 'Dr.'):
        v[t + ' last'] = f'{t} {last}'; v[t + ' full'] = f'{t} {name}'
    return v

OBS = {
 'A': dict(fs=10.5, tc=0, tw=-0.218, before='desk, ', after=',', seq=[-7949.238]),
 'B': dict(fs=9.5, tc=-0.15, tw=0, before='', after=': ', seq=[-644.211, 87, -2790.053, 78, -3245.263]),
 'C': dict(fs=1, tc=0, tw=-0.017, before='officer, ', after=', escalated', seq=[-8252]),
}
def total(seq): return sum(x for x in seq if x is not None)
for P, o in OBS.items():
    print(f'\n===== Person {P}: observed {o["seq"]} (total {total(o["seq"]):.3f})')
    exact = []; tot = []
    for row in rows:
        for vn, s in variants(row['name']).items():
            g = gaps(s, o['fs'], o['tc'], o['tw'], o['before'], o['after'])
            if g is None: continue
            g = [x for x in g if x is not None]
            if len(g) == len(o['seq']) and all(abs(a - b) < 0.01 for a, b in zip(g, o['seq'])):
                exact.append((row, vn, s))
            if abs(total(g) - total(o['seq'])) < 0.01:
                tot.append((row, vn, s, g))
    print(' exact sequence matches:', len(exact))
    for row, vn, s in exact: print('   ', row, '|', vn, '|', repr(s))
    print(' total-advance-only matches:', len(tot))
    for row, vn, s, g in tot: print('   ', row['register_no'], row['name'], '|', vn, '|', repr(s), g)
```

**스크립트: `work/black_bar/scripts/fonts.py`**

```python
import sys, pypdf, io
from fontTools.ttLib import TTFont
r = pypdf.PdfReader(sys.argv[1])
for n,obj in (('F1',1),('F2',4)):
    d = r.get_object(obj).get_data()
    open(f'/tmp/{n}.ttf','wb').write(d)
    f = TTFont(io.BytesIO(d))
    print(n, 'tables', f.keys())
    go = f.getGlyphOrder(); print(' nglyphs', len(go)); print(' ', go)
    try:
        cm = f.getBestCmap(); print(' cmap', len(cm), ''.join(chr(c) for c in sorted(cm)))
    except Exception as e: print(' cmap err', e)
    glyf = f['glyf']
    ne = [g for g in go if glyf[g].numberOfContours != 0]
    print(' nonempty', len(ne), ne)
```

**출력 원본: `work/black_bar/cap/01_solve_embedded_kern.txt`**

```text
upm 2048 embedded kern pairs 161
kerning model check on visible F1 lines: ok 56 bad 0
subset glyphs not in visible F1 text: ['ø']
letters absent from the subset: ['G', 'U', 'V', 'Z', 'z']
register rows 1800 columns ['register_no', 'name', 'office', 'registered_since']

===== Person A: observed [-7949.238] (total -7949.238)
 exact sequence matches: 2
    {'register_no': 'MH-68041', 'name': 'Hyun-woo Baek', 'office': 'Hong Kong', 'registered_since': '2004'} | full | 'Hyun-woo Baek'
    {'register_no': 'MH-68041', 'name': 'Hyun-woo Baek', 'office': 'Hong Kong', 'registered_since': '2004'} | last first | 'Baek Hyun-woo'
 total-advance-only matches: 2
    MH-68041 Hyun-woo Baek | full | 'Hyun-woo Baek' [-7949.238]
    MH-68041 Hyun-woo Baek | last first | 'Baek Hyun-woo' [-7949.238]

===== Person B: observed [-644.211, 87, -2790.053, 78, -3245.263] (total -6514.527)
 exact sequence matches: 1
    {'register_no': 'MH-82902', 'name': 'Yuna Tavares', 'office': 'Singapore', 'registered_since': '2007'} | full | 'Yuna Tavares'
 total-advance-only matches: 2
    MH-82902 Yuna Tavares | full | 'Yuna Tavares' [-644.211, 87, -2790.053, 78, -3245.263]
    MH-82902 Yuna Tavares | last first | 'Tavares Yuna' [-651.211, 78, -4191.684, 87, -1836.632]

===== Person C: observed [-8252] (total -8252.000)
 exact sequence matches: 9
    {'register_no': 'MH-12487', 'name': 'Celine Robinson', 'office': 'Hong Kong', 'registered_since': '2019'} | full | 'Celine Robinson'
    {'register_no': 'MH-12487', 'name': 'Celine Robinson', 'office': 'Hong Kong', 'registered_since': '2019'} | last first | 'Robinson Celine'
    {'register_no': 'MH-12975', 'name': 'Bjørn Halvorsen', 'office': 'Busan', 'registered_since': '2015'} | full | 'Bjørn Halvorsen'
    {'register_no': 'MH-12975', 'name': 'Bjørn Halvorsen', 'office': 'Busan', 'registered_since': '2015'} | last first | 'Halvorsen Bjørn'
    {'register_no': 'MH-44078', 'name': 'Ha-eun Carvalho', 'office': 'Singapore', 'registered_since': '2019'} | nospace | 'Ha-eunCarvalho'
    {'register_no': 'MH-45902', 'name': 'Henry Sørlie', 'office': 'Busan', 'registered_since': '2013'} | Mr full | 'Mr Henry Sørlie'
    {'register_no': 'MH-68583', 'name': 'Sander Ricci', 'office': 'London', 'registered_since': '2011'} | Mr full | 'Mr Sander Ricci'
    {'register_no': 'MH-84304', 'name': 'Ji-woo Gutiérrez', 'office': 'Incheon', 'registered_since': '2017'} | full | 'Ji-woo Gutiérrez'
    {'register_no': 'MH-84304', 'name': 'Ji-woo Gutiérrez', 'office': 'Incheon', 'registered_since': '2017'} | last first | 'Gutiérrez Ji-woo'
 total-advance-only matches: 14
    MH-12487 Celine Robinson | full | 'Celine Robinson' [-8252.0]
    MH-12487 Celine Robinson | last first | 'Robinson Celine' [-8252.0]
    MH-12975 Bjørn Halvorsen | full | 'Bjørn Halvorsen' [-8252.0]
    MH-12975 Bjørn Halvorsen | last first | 'Halvorsen Bjørn' [-8252.0]
    MH-24716 Clara Kobayashi | full | 'Clara Kobayashi' [-3803.0, 27, -4476.0]
    MH-24716 Clara Kobayashi | last first | 'Kobayashi Clara' [-747.0, 27, -7532.0]
    MH-27889 Linnea Ferreira | last, first | 'Ferreira, Linnea' [-694.0, 55, -7613.0]
    MH-36536 Daiki Krüger | Ms full | 'Ms Daiki Krüger' [-8362.0, 110]
    MH-44078 Ha-eun Carvalho | nospace | 'Ha-eunCarvalho' [-8252.0]
    MH-45902 Henry Sørlie | Mr full | 'Mr Henry Sørlie' [-8252.0]
    MH-48864 Sofia Garnier | Dr full | 'Dr Sofia Garnier' [-8362.0, 110]
    MH-68583 Sander Ricci | Mr full | 'Mr Sander Ricci' [-8252.0]
    MH-84304 Ji-woo Gutiérrez | full | 'Ji-woo Gutiérrez' [-8252.0]
    MH-84304 Ji-woo Gutiérrez | last first | 'Gutiérrez Ji-woo' [-8252.0]
```
