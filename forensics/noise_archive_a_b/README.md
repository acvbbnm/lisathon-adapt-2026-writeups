# noise archive a / b writeup (Derived Frames / Edited Regions)

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | README 분류 Forensic, 플랫폼 태그 domain:ai, 250점 + 150점 (어느 과제가 몇 점인지는 기록에 없음) |
| 플래그 | 문자열 없음. 플래그는 답을 낸 뒤 대회 서비스가 표시했고 팀원이 그 자리에서 직접 입력했다. 플랫폼은 이미 푼 문제의 플래그를 다시 보여 주지 않아 나중에 옮겨 적을 수 없었다 (팀원 확인, 12-12 10:57 KST) |
| 플랫폼 제출 결과 | 정답 처리됨 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 아래 답안 파일 두 개를 팀원에게 전달했고, 팀원이 두 과제 모두 풀었다고 알렸다 |
| 풀이 기록 원본 | `work/noise_archive_b/` (notes.md, README.md, scripts/, answers/forged.txt, regions.txt, report.json) |

a와 b는 같은 zip(`noisy_archive.zip`, SHA-256 `647f0ec1…ae0c`)을 쓰므로 분석 한 번으로 두 과제의 답안이 나온다. a = Derived Frames(`forged.txt`), b = Edited Regions(`regions.txt`).

## 핵심 원리
파생 프레임은 편집 영역 밖이 원본과 같다. 그래서 (1) 얼굴 밖 영역으로 같은 원본에서 나온 프레임끼리 묶고, (2) 묶음 안에서 "서로 일치하는 다른 두 프레임과 혼자 다른 픽셀"이 없는 프레임이 원본이다(lone deviant). 편집된 적이 없는 원본만 이런 픽셀이 없다. (3) 원본과의 차이가 눈 높이까지 퍼지면 face, 입 주변뿐이면 mouth다.

## 주어진 것
얼굴 크롭 216장(256x256, 축소 후 확대 + 거친 노이즈), 연습용 16장과 그 정답(`forged.txt`, `regions.txt`). 과제별로 85% 이상이면 플래그. 과제마다 제출 3회 제한.

## 풀이 단계
1. **정렬 없는 테두리 비교** (`scripts/pair.py`, `hist.py`): 연습에서는 묶음이 보이지만 216장에서는 경계가 없었다. 확대해 보니 원본과 파생의 크롭이 몇 픽셀씩 어긋나 있어 정렬이 필요했다.
2. **ECC 정렬 후 비얼굴 영역 잔차** (`scripts/align.py`, OpenCV `findTransformECC`, affine, 가운데 타원 제외, 가우시안 블러 2.0, 128x128): 연습에서 묶음 안 잔차 2.6~8.7, 같은 영상의 다른 프레임은 12.8 이상. 216장에서는 9~11 사이에 빈틈이 있어 임계 9.5로 묶었다.
3. **정렬 보강** (`scripts/align2.py`, `robust.py`): 한 프레임의 흰 여백 때문에 잔차가 부풀어 판정이 엇갈린 묶음이 있었다. 초기값 3종 ECC를 쓰고 잔차를 테두리를 깎은 80% 분위수로 재니, 같은 내용 쌍 p80 ≤ 3.85, 같은 영상의 다른 프레임 ≥ 7.95로 갈렸다. 최종 40묶음 131장 + 단독 85장.
4. **묶음 구조** (`scripts/pairtypes.py`, `struct.py`): 쌍의 차이가 "입만 다름"(눈 주변 에너지 3~24)과 "얼굴 전체가 다름"(92 이상)으로 갈린다.
5. **원본 판별: lone deviant** (`scripts/deviant2.py`, 최종은 `solve.py`에 통합): 연습에서 원본 0~33, mouth 197~381, face 1312~2228로 세 묶음 모두 정답. 216장에서는 40묶음 중 32묶음이 원본 후보 0~9, 2등 94 이상으로 분명하고, 약한 8묶음(비율 2.7~8.3)은 투표 지도를 눈으로도 확인했다.
6. **face/mouth 구분**: 원본과의 차이를 눈 높이 상자에서 측정. mouth 3~43, face 91 이상, 경계 60.

버린 방법: 전체 제곱거리 medoid(입 편집이 작아 노이즈에 묻힘), "가짜 입이 더 매끈하다"는 고주파 에너지(강하게 틀리는 건이 있음), ZNCC 모양 비교(값이 너무 작음).

## 재현 (work/noise_archive_b/README.md)
```
unzip noisy_archive.zip -d data
pip install opencv-python-headless scipy numpy
python -I scripts/solve.py data/practice/frames out/practice data/practice/answers   # 연습 정확도 출력
python -I scripts/solve.py data/frames out/frames                                    # forged.txt, regions.txt, report.json
```

## 결과와 검증
- 연습 16장: 과제 1 정확도 1.000, 과제 2 정확도 1.000.
- 본 데이터: 파생 91장(face 57, mouth 34), 원본 125장. 답안 `answers/forged.txt` (91줄), `answers/regions.txt` (91줄), 형식은 연습 정답과 같다.
- 오차 여유: 과제 1은 32장까지 틀려도 통과하고 약한 8묶음이 전부 틀려도 16장이다. 과제 2는 13장까지 여유가 있고 약한 8묶음이 전부 틀려도 8장이다.

## 제출한 답안 (원본 그대로)

과제 a (Derived Frames):

**출력 원본: `work/noise_archive_b/answers/forged.txt`**

```text
013613f0f23f
037e58611d55
04701e611f0a
061e68d29be9
0a9420d4813f
0c70fe354c49
0dfe7531a61c
0e55d684286c
15bba03776c3
181aa0060af8
18cdb4dc1b07
19682e58b45a
1b84343be9dd
1b8bc1a4b1b9
216196fa2d23
27502f1cb08b
27e60d899623
2c3f2f4f61e4
30bcc397afe9
340452d12436
376657cf83f9
38c18b4848aa
3a24c4d56c45
3d23ee97865b
3f0451bf721c
426d9f9f1dc5
441a74b47e7f
493ec0c37e1f
4b12de8a22e5
4ba8492c1e4b
4c0796dfd69d
53bf8bfa7fd6
54ac43531275
59069b891acf
59307aa59a19
5dc7ca1dad9b
5e1cee56bf7a
5f50682f4495
5fec9f114727
62791d4fa215
67ead1562ba1
693d354f7c73
6d16a35c91b0
6eb35e9cc5f8
785dc3f328e5
7a923065edc4
7bc68903a425
7e743890513b
8b3403063266
9009936a9252
92f4b9baa357
97216cd3849f
9a536c08ba3a
9f53d8167bb0
a080881ba499
a1f4c205f12f
abe9df7ecd64
acda69233662
adeda30becdf
b28c979ceb24
b5876e80b999
b5ad14ebf782
b770b5011899
b986e8ace36d
bb941bef7445
c2feebd7c903
c4fde4144bde
c82df1c024a7
d11abd6c8480
d20bbf646b93
d3a6ed82195a
d6423ad02945
d86789a3e6f3
d9d7e3c3b65f
dd3d6fe3cec2
dd651b3eb00a
def54243fad3
e020ba8b6826
e5c8fe91dfb9
e826f2791e1c
ec39ab4f970f
ed10a26e4404
ee326319c8c0
f020cef1296c
f233dc7cd077
f43c4ae0bbbc
f587c31e4bdb
f88ff3a933fd
faefd4cd3541
fda5da58dde2
fea80a3de798
```

과제 b (Edited Regions):

**출력 원본: `work/noise_archive_b/answers/regions.txt`**

```text
013613f0f23f mouth
037e58611d55 face
04701e611f0a face
061e68d29be9 face
0a9420d4813f face
0c70fe354c49 mouth
0dfe7531a61c face
0e55d684286c face
15bba03776c3 mouth
181aa0060af8 face
18cdb4dc1b07 face
19682e58b45a face
1b84343be9dd face
1b8bc1a4b1b9 face
216196fa2d23 mouth
27502f1cb08b mouth
27e60d899623 mouth
2c3f2f4f61e4 face
30bcc397afe9 face
340452d12436 mouth
376657cf83f9 mouth
38c18b4848aa face
3a24c4d56c45 mouth
3d23ee97865b face
3f0451bf721c face
426d9f9f1dc5 mouth
441a74b47e7f face
493ec0c37e1f face
4b12de8a22e5 face
4ba8492c1e4b mouth
4c0796dfd69d face
53bf8bfa7fd6 mouth
54ac43531275 face
59069b891acf face
59307aa59a19 face
5dc7ca1dad9b mouth
5e1cee56bf7a face
5f50682f4495 face
5fec9f114727 face
62791d4fa215 mouth
67ead1562ba1 mouth
693d354f7c73 face
6d16a35c91b0 mouth
6eb35e9cc5f8 mouth
785dc3f328e5 mouth
7a923065edc4 mouth
7bc68903a425 face
7e743890513b face
8b3403063266 mouth
9009936a9252 face
92f4b9baa357 mouth
97216cd3849f face
9a536c08ba3a face
9f53d8167bb0 face
a080881ba499 face
a1f4c205f12f mouth
abe9df7ecd64 mouth
acda69233662 face
adeda30becdf face
b28c979ceb24 face
b5876e80b999 face
b5ad14ebf782 mouth
b770b5011899 face
b986e8ace36d face
bb941bef7445 mouth
c2feebd7c903 face
c4fde4144bde face
c82df1c024a7 mouth
d11abd6c8480 mouth
d20bbf646b93 face
d3a6ed82195a face
d6423ad02945 face
d86789a3e6f3 face
d9d7e3c3b65f face
dd3d6fe3cec2 face
dd651b3eb00a mouth
def54243fad3 mouth
e020ba8b6826 face
e5c8fe91dfb9 face
e826f2791e1c mouth
ec39ab4f970f mouth
ed10a26e4404 face
ee326319c8c0 mouth
f020cef1296c face
f233dc7cd077 face
f43c4ae0bbbc face
f587c31e4bdb mouth
f88ff3a933fd face
faefd4cd3541 mouth
fda5da58dde2 face
fea80a3de798 face
```

## 풀이 스크립트 (원본 그대로)

**스크립트: `work/noise_archive_b/scripts/solve.py`**

```python
#!/usr/bin/env python3
"""noise archive b - end-to-end solver.
usage: solve.py <frames_dir> <out_dir> [practice_answers_dir]
Steps: (1) register every pair of frames on the non-face area (ECC affine, several starts)
       (2) group frames whose non-face area matches (trimmed residual)        -> original + its derivatives
       (3) in each group the original is the frame with no "lone deviant" pixels
           (pixels where it differs from two other members that agree with each other)
       (4) a derivative is "mouth" if its difference from the original stays out of the eye band, else "face"
"""
import sys, os, json, itertools, time
import numpy as np, cv2
from multiprocessing import Pool
from scipy.sparse.csgraph import connected_components

S = 128
frames_dir, out_dir = sys.argv[1], sys.argv[2]
ans_dir = sys.argv[3] if len(sys.argv) > 3 else None
os.makedirs(out_dir, exist_ok=True)
names = sorted(n[:-4] for n in os.listdir(frames_dir) if n.endswith('.png'))

def load(n):
    im = cv2.imread(os.path.join(frames_dir, n + '.png'), cv2.IMREAD_COLOR).astype(np.float32)
    im = cv2.GaussianBlur(im, (0, 0), 2.0)                       # suppress grain
    return cv2.resize(im, (S, S), interpolation=cv2.INTER_AREA)
IM = {n: load(n) for n in names}
G = {n: cv2.cvtColor(IM[n], cv2.COLOR_BGR2GRAY) for n in names}
G2 = {n: cv2.resize(cv2.GaussianBlur(G[n], (0, 0), 2.0), (S // 2, S // 2), interpolation=cv2.INTER_AREA) for n in names}
yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
c = (S - 1) / 2
outer = (((xx - c) / (0.30 * S))**2 + ((yy - c * 1.05) / (0.38 * S))**2) > 1.0   # everything except the central face ellipse
outer_u8 = outer.astype(np.uint8) * 255
outer2_u8 = cv2.resize(outer_u8, (S // 2, S // 2), interpolation=cv2.INTER_NEAREST)
crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 100, 1e-6)
I23 = np.eye(2, 3, dtype=np.float32)

def ecc(gi, gj, W0, motion, mask):
    try:
        return cv2.findTransformECC(gi, gj, W0.copy(), motion, crit, mask, 5)[1]
    except cv2.error:
        return None

def warp(img, W, interp=cv2.INTER_LINEAR):
    return cv2.warpAffine(img, W, (S, S), flags=interp | cv2.WARP_INVERSE_MAP)

def trim(valid):
    v = cv2.erode(valid.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    v[:6] = False; v[-6:] = False; v[:, :6] = False; v[:, -6:] = False
    return v

def stats(a, b, W):
    """trimmed residual of b warped onto a, over the non-face area"""
    w = warp(IM[b], W); valid = trim(warp(np.ones((S, S), np.float32), W, cv2.INTER_NEAREST) > 0.5)
    m = outer & valid
    if m.sum() < 0.4 * outer.sum(): return None
    dd = IM[a] - w; dd = dd - np.median(dd[m], 0)
    e = (dd**2).mean(2)[m]
    return float(np.sqrt(e.mean())), float(np.sqrt(np.quantile(e, 0.8)))

def align_pair(ab):
    a, b = ab
    cands = []
    W = ecc(G[a], G[b], I23, cv2.MOTION_AFFINE, outer_u8)
    if W is not None: cands.append(W)
    Wt = ecc(G[a], G[b], I23, cv2.MOTION_TRANSLATION, outer_u8)
    if Wt is not None:
        W = ecc(G[a], G[b], Wt, cv2.MOTION_AFFINE, outer_u8)
        if W is not None: cands.append(W)
    Wc = ecc(G2[a], G2[b], I23, cv2.MOTION_AFFINE, outer2_u8)
    if Wc is not None:
        Wc = Wc.copy(); Wc[:, 2] *= 2
        W = ecc(G[a], G[b], Wc, cv2.MOTION_AFFINE, outer_u8)
        if W is not None: cands.append(W)
    best = None
    for W in cands:
        st = stats(a, b, W)
        if st is not None and (best is None or st[1] < best[1]): best = (st[0], st[1], W)
    return (a, b, best)

def aligned_group(ref, g):
    al = {ref: IM[ref]}; val = np.ones((S, S), bool)
    for y in g:
        if y == ref: continue
        W = TW[(ref, y)]
        al[y] = None
        w = warp(IM[y], W); v = warp(np.ones((S, S), np.float32), W, cv2.INTER_NEAREST) > 0.5
        m = outer & v; off = (IM[ref] - w)[m].mean(0)            # per-channel brightness offset
        al[y] = w + off; val &= v
    return al, trim(val)

P80_T = 5.5        # same-content pairs: <= 3.9 ; other frames of the same video: >= 7.9
EYE_T = 60.0       # eye-band energy of (original - derivative): mouth <= 43, face >= 71
k3 = np.ones((3, 3), np.uint8)

if __name__ == '__main__':
    t0 = time.time()
    with Pool(4) as p:
        res = p.map(align_pair, list(itertools.combinations(names, 2)), chunksize=100)
    TW = {}; n = len(names); idx = {x: i for i, x in enumerate(names)}
    A = np.zeros((n, n), bool); P80 = {}
    for a, b, best in res:
        if best is None: continue
        rms, p80, W = best
        P80[(a, b)] = P80[(b, a)] = p80
        if p80 < P80_T:
            A[idx[a], idx[b]] = A[idx[b], idx[a]] = True
            TW[(a, b)] = W
    # the reverse direction of each kept pair
    for (a, b) in list(TW):
        W = TW[(a, b)]; M = np.vstack([W, [0, 0, 1]]); TW[(b, a)] = np.linalg.inv(M)[:2].astype(np.float32)
    k, lab = connected_components(A, directed=False)
    comps = [[names[i] for i in np.where(lab == g)[0]] for g in range(k)]
    groups = [g for g in comps if len(g) > 1]; singles = [g[0] for g in comps if len(g) == 1]
    print(f'registration {time.time() - t0:.0f}s ; groups {len(groups)} sizes {sorted(len(g) for g in groups)} ; singles {len(singles)}')
    for g in groups:   # every pair inside a group must be a direct match, otherwise report it
        for a, b in itertools.combinations(g, 2):
            if (a, b) not in TW: print('  WARNING not fully connected:', a, b, P80.get((a, b)))
    report = []; forged = []; regions = []
    for g in groups:
        if any((a, b) not in TW for a, b in itertools.permutations(g, 2)) or len(g) < 3:
            print('  SKIP (needs manual look):', g); continue
        tot = {x: 0 for x in g}
        for ref in g:
            al, val = aligned_group(ref, g)
            D = {}
            for y, z in itertools.combinations(g, 2):
                D[(y, z)] = D[(z, y)] = cv2.GaussianBlur(((al[y] - al[z])**2).mean(2), (0, 0), 1.0)
            n0 = min(np.median(v[outer & val]) for v in D.values())
            for x in g:
                others = [m for m in g if m != x]
                dev = np.zeros((S, S), bool)
                for y, z in itertools.combinations(others, 2):
                    dev |= val & (D[(y, z)] < 4 * n0) & (D[(x, y)] > 12 * n0) & (D[(x, z)] > 12 * n0) & (D[(x, y)] > 25) & (D[(x, z)] > 25)
                tot[x] += int((cv2.morphologyEx(dev.astype(np.uint8), cv2.MORPH_OPEN, k3) > 0).sum())
        cnt = {x: tot[x] / len(g) for x in g}
        order = sorted(g, key=lambda x: cnt[x]); orig = order[0]
        ratio = (cnt[order[1]] + 5) / (cnt[orig] + 5)
        al, val = aligned_group(orig, g)
        entry = {'original': orig, 'lone_deviant_px': cnt, 'ratio': ratio, 'derived': {}}
        for x in order[1:]:
            e = ((al[orig] - al[x])**2).mean(2)
            eye = float(e[40:75, 32:96][val[40:75, 32:96]].mean()); mouth = float(e[82:112, 40:88][val[82:112, 40:88]].mean())
            kind = 'face' if eye > EYE_T else 'mouth'
            entry['derived'][x] = {'kind': kind, 'eye_energy': eye, 'mouth_energy': mouth}
            forged.append(x); regions.append((x, kind))
        report.append(entry)
    forged.sort(); regions.sort()
    open(os.path.join(out_dir, 'forged.txt'), 'w').write(''.join(x + '\n' for x in forged))
    open(os.path.join(out_dir, 'regions.txt'), 'w').write(''.join(f'{x} {k}\n' for x, k in regions))
    json.dump({'groups': report, 'singles': singles}, open(os.path.join(out_dir, 'report.json'), 'w'), indent=1)
    kinds = [k for _, k in regions]
    print(f'frames {n} ; derived {len(forged)} (face {kinds.count("face")}, mouth {kinds.count("mouth")}) ; originals {n - len(forged)}')
    for e in sorted(report, key=lambda e: e['ratio']):
        print(f"  ratio {e['ratio']:6.1f} orig {e['original'][:6]} {e['lone_deviant_px'][e['original']]:5.0f} | " + ' '.join(f"{x[:6]}:{v['kind'][0]} dev {e['lone_deviant_px'][x]:.0f} eye {v['eye_energy']:.0f}" for x, v in e['derived'].items()))
    if ans_dir:
        tf = set(open(os.path.join(ans_dir, 'forged.txt')).read().split())
        tr = dict(l.split() for l in open(os.path.join(ans_dir, 'regions.txt')) if l.strip())
        acc1 = sum((x in tf) == (x in set(forged)) for x in names) / n
        acc2 = sum(dict(regions).get(x) == k for x, k in tr.items()) / len(tr)
        print(f'PRACTICE task1 accuracy {acc1:.3f} ; task2 accuracy {acc2:.3f}')
```

**스크립트: `work/noise_archive_b/scripts/lib.py`**

```python
import os, numpy as np, cv2
S = 128
yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
c = (S - 1) / 2
ell = ((xx - c) / (0.30 * S))**2 + ((yy - c * 1.05) / (0.38 * S))**2
outer = (ell > 1.0)
outer_u8 = outer.astype(np.uint8) * 255
crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 100, 1e-6)
def load(d, n, sigma=2.0):
    im = cv2.imread(os.path.join(d, n + '.png'), cv2.IMREAD_COLOR).astype(np.float32)
    if sigma > 0: im = cv2.GaussianBlur(im, (0, 0), sigma)
    return cv2.resize(im, (S, S), interpolation=cv2.INTER_AREA)
def gray(im): return cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
def align(ref, mov):
    """warp mov onto ref using the non-face area; returns warped mov, valid mask, outer residual"""
    W = np.eye(2, 3, dtype=np.float32)
    cc, W = cv2.findTransformECC(gray(ref), gray(mov), W, cv2.MOTION_AFFINE, crit, outer_u8, 5)
    w = cv2.warpAffine(mov, W, (S, S), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
    valid = cv2.warpAffine(np.ones((S, S), np.float32), W, (S, S), flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP) > 0.5
    m = outer & valid
    diff = ref - w
    off = diff[m].mean(0)
    diff = diff - off
    return w + off, valid, float(np.sqrt((diff[m]**2).mean())), W
def read_groups(npz, T=9.5):
    from scipy.sparse.csgraph import connected_components
    z = np.load(npz); names = [str(x) for x in z['names']]; R = z['R']
    r = np.where(np.isnan(R), 1e9, R); np.fill_diagonal(r, 1e9)
    k, lab = connected_components(r < T, directed=False)
    groups = [[names[i] for i in np.where(lab == g)[0]] for g in range(k)]
    return names, [g for g in groups if len(g) > 1], [g[0] for g in groups if len(g) == 1]
```
