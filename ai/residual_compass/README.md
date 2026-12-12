# Residual Compass writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | AI / ml-interp, 308점 |
| 플래그 | `LISATHON{pr0b3_th3_r3s1du4l_l4t3nt_sp4c3}` |
| 플랫폼 제출 결과 | 오답 처리 없음 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 풀이 당시 확인: 오프라인 금고 복호화로 확인, 제출은 팀 |
| 풀이 기록 원본 | `work/residual_compass/` (notes.md = 시간순 기록, report.md = 보고서, scripts/ = 코드, cap/ 또는 out/ = 출력 원본) |

아래 본문은 풀이 직후 작성한 보고서(`work/residual_compass/report.md`)이다.

## 요약
64차원 활성값 스냅샷에서 선형 probe로 네 방향(X, Y, Z, LAYER)을 찾고, 큰 잡음을 지운 뒤 축을 직교화해 세 층에 그려진 단어를 읽는 문제다. 핵심은 (1) 불량 판독 제거, (2) 잡음 부분공간을 피하는 백색화 판독, (3) 직교하지 않는 probe 축의 그람-슈미트 직교화다. 약 4분 걸렸다.

## 단계별 풀이
1. 데이터 확인: `activations.npy`는 (4374, 64) float32, `probes.jsonl`은 probe 1800행(축 4개, 극성 +1/-1 각 225개)과 target 2574행. `vault.enc`는 텍스트 형식(kdf, iter, salt, verify, ciphertext 41바이트).
2. 불량 판독 제거: probe 행의 노름이 정상 6.5~9.1, 불량 약 520으로 뚜렷이 갈린다. 노름 100 이상 144행을 버린다.
3. 축 추정: 축마다 (양 예시 평균 - 음 예시 평균)/2. 네 축은 서로 직교하지 않는다(cos(X,Y)=0.59, cos(X,Z)=-0.45, cos(X,LAYER)=0.37).
4. 잡음 제거: target의 특이값은 큰 잡음 8개(556~504), 신호 4개(370, 169, 165, 159), 그 뒤 바닥(22.7, 8.6)이다. 상위 12 주성분 부분공간 안에서 GLS 판독 s_dual = (M^T S^-1 M)^-1 M^T S^-1 h 를 쓴다. 상위 8 PC를 단순히 지우거나 64차원 전체에서 GLS를 하면 그림이 흐려진다.
5. 직교화: s_dual 그림은 삼각형 꼴로 기울어 있다. M = QR(열 순서 X, Y, Z, LAYER)로 분해하면 R의 대각이 모두 6.50이고, 직교 좌표는 s = R s_dual 이다.
6. 층 분리: LAYER 좌표가 -9.06, -0.03, 8.84 세 무리(855/865/854행)로 갈린다. 1차원 k-means로 나눈다.
7. 읽기: 층마다 한 축은 납작하고 나머지 두 축에 글자가 있다. 낮은 층 X-Y = LATENT, 가운데 층 Y-Z = VECTOR, 높은 층 Z-X(가로 Z, 세로 X) = COSINE.
8. 볼트: 암호 `LATENT-VECTOR-COSINE`, PBKDF2-HMAC-SHA256 200000회 32바이트 키, 키스트림 SHA256(dk || u32_le(ctr)), ctr는 0부터.

재현 명령 (핸드아웃을 `$H`에 풀고, 출력 폴더 `$O`):
```
python3 -m venv venv && venv/bin/pip install numpy matplotlib
venv/bin/python -I scripts/solve4.py $H $O XYZL
venv/bin/python -I scripts/final_images.py $O      # word1_XY.png, word2_YZ.png, word3_ZX.png
python3 -I scripts/vault.py $H/vault.enc LATENT-VECTOR-COSINE
```

## 왜 통했나
- 모델 내부의 "개념"은 64차원 공간의 한 방향으로 표현된다는 것이 선형 probe의 전제다. 양·음 예시의 평균 차가 그 방향이다.
- 불량 판독은 크기가 80배라 평균을 망치지만 노름만 보면 걸러진다.
- 잡음은 8개 방향에 몰려 있고 신호보다 크다. 그 방향들과 수직이 되도록 읽는 벡터를 잡으면(공분산의 역으로 가중) 잡음이 사라진다.
- probe가 주는 방향은 서로 비스듬하다. 비스듬한 축으로 읽으면 그림이 평행사변형으로 찌그러진다. 문제의 "right angles"는 직각, 즉 축을 직교화하라는 뜻이었다.

## 플래그와 검증
- 플래그: `LISATHON{pr0b3_th3_r3s1du4l_l4t3nt_sp4c3}`
- 새 폴더에서 처음부터 다시 돌려 같은 좌표와 같은 플래그를 1회 재현했다.
- `verify_sha256_16` 필드가 무엇의 해시인지는 확인하지 못했다. 평문 41바이트가 전부 플래그 형식이라는 점으로 판단했다.

## 배운 점
- 판독 그림이 기울어 보이면 축의 직교성부터 본다(축 사이 코사인, QR의 R 대각).
- 잡음과 신호의 크기가 비슷하면 PCA로 잡음만 떼어낼 수 없다. 신호+잡음 부분공간 안에서 GLS를 쓴다.
- 재사용: `scripts/solve4.py`(축 추정, GLS, 직교화, 층 분리, 그림), `scripts/vault.py`(PBKDF2 + SHA-256 CTR 볼트).

## 부록: 풀이 스크립트 (원본 그대로)

**스크립트: `work/residual_compass/scripts/solve4.py`**

```python
#!/usr/bin/env python3
# Residual Compass, final readout.
# Step A (denoise): GLS readout inside the top-12 principal subspace gives s_dual, the coefficients of each
#   target row on the four probe directions with the loud noise nulled.
# Step B ("right angles"): the probe directions are NOT orthogonal (cos X.Y = 0.59 ...). The s_dual pictures are
#   sheared in a triangular pattern (x mixes y,z; y mixes z; z pure), i.e. the drawing lives on an orthonormal
#   frame obtained by Gram-Schmidt of the probes. With M = Q R (QR decomposition, order given below),
#   the orthonormal coordinates are s = R s_dual  (= Q^T applied to the denoised row).
# Usage: python -I solve4.py <handout_dir> <out_dir> [order, default XYZL]
import sys, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

d, out = sys.argv[1], sys.argv[2]
order = sys.argv[3] if len(sys.argv) > 3 else "XYZL"
A = np.load(d + "/activations.npy", allow_pickle=False).astype(np.float64)
rows = [json.loads(l) for l in open(d + "/probes.jsonl")]
role = np.array([r["role"] for r in rows]); conc = np.array([r["concept"] or "" for r in rows]); pol = np.array([r["polarity"] for r in rows])
T = A[role == "target"]
names = {"X": "AXIS_X", "Y": "AXIS_Y", "Z": "AXIS_Z", "L": "AXIS_LAYER"}
nr = np.linalg.norm(A, axis=1)
D = []
for k in order:
    n = names[k]
    P = A[(conc == n) & (pol == 1) & (nr < 100)]      # faulty readings have norm ~520, clean ones < 10
    N = A[(conc == n) & (pol == -1) & (nr < 100)]
    D.append((P.mean(0) - N.mean(0)) / 2)
M = np.stack(D).T                                     # 64 x 4, columns in `order`
Tc = T - np.median(T, 0)
K = 12
U_, S_, Vt_ = np.linalg.svd(Tc, full_matrices=False)
B = Vt_[:K]
Mk = B @ M
Sik = np.diag(1.0 / (S_[:K] ** 2 / (len(Tc) - 1)))
Rd = np.linalg.solve(Mk.T @ Sik @ Mk, Mk.T @ Sik) @ B  # 4 x 64 dual readout
s_dual = Tc @ Rd.T
Q, R = np.linalg.qr(M)
sg = np.sign(np.diag(R)); Q, R = Q * sg, (R.T * sg).T  # make diagonal positive so axis signs follow the probes
print("order", order, "R =\n", np.round(R, 3))
s = s_dual @ R.T
ix = {k: i for i, k in enumerate(order)}
coords = np.c_[s[:, ix["X"]], s[:, ix["Y"]], s[:, ix["Z"]], s[:, ix["L"]]]
L = coords[:, 3]
cen = np.percentile(L, [10, 50, 90])
for _ in range(50):
    a = np.argmin(np.abs(L[:, None] - cen[None]), 1)
    cen = np.array([L[a == i].mean() for i in range(3)])
lab = a
print("layer centres", np.round(cen, 3), "sizes", np.bincount(lab), "within-layer std", [round(float(L[lab == i].std()), 3) for i in range(3)])
np.save(out + f"/coords_final_{order}.npy", np.c_[coords, lab])
pairs = [(0, 1, "X", "Y"), (0, 2, "X", "Z"), (1, 2, "Y", "Z")]
fig, axs = plt.subplots(3, 3, figsize=(27, 15))
for li in range(3):
    C = coords[lab == li]
    print(f"layer {li} std x,y,z", np.round(C[:, :3].std(0), 3), "robust spread (p5..p95)", np.round(np.percentile(C[:, :3], 95, 0) - np.percentile(C[:, :3], 5, 0), 3))
    for pj, (a_, b_, na, nb) in enumerate(pairs):
        ax = axs[li, pj]; ax.scatter(C[:, a_], C[:, b_], s=5, c="k"); ax.set_aspect("equal", adjustable="datalim")
        ax.set_title(f"[{order}] layer {li} (low->high)  {na} vs {nb}  n={len(C)}")
        lo = np.percentile(C[:, [a_, b_]], 1, 0); hi = np.percentile(C[:, [a_, b_]], 99, 0); pad = 0.15 * (hi - lo).max()
        f2, a2 = plt.subplots(figsize=(18, 6))
        a2.scatter(C[:, a_], C[:, b_], s=14, c="k"); a2.set_aspect("equal", adjustable="box")
        a2.set_xlim(lo[0] - pad, hi[0] + pad); a2.set_ylim(lo[1] - pad, hi[1] + pad)
        a2.set_title(f"layer {li}  {na} (horizontal) vs {nb} (vertical)")
        f2.tight_layout(); f2.savefig(out + f"/final_{order}_layer{li}_{na}{nb}.png", dpi=100); plt.close(f2)
fig.tight_layout(); fig.savefig(out + f"/grid_final_{order}.png", dpi=60); plt.close(fig)
```

**스크립트: `work/residual_compass/scripts/vault.py`**

```python
#!/usr/bin/env python3
# Open vault.enc with a passphrase. Usage: python -I vault.py <vault.enc> <PASSPHRASE> [more passphrases...]
# Layout (text): COMPASS-VAULT-v1 / kdf=pbkdf2-sha256;iter=N;salt=hex / verify_sha256_16=hex / ciphertext_hex=hex
import sys, hashlib, struct
txt = open(sys.argv[1], "rb").read().decode().strip().split("\n")
assert txt[0] == "COMPASS-VAULT-v1", txt[0]
kv = dict(p.split("=", 1) for p in txt[1].split(";"))
it, salt = int(kv["iter"]), bytes.fromhex(kv["salt"])
ver = txt[2].split("=", 1)[1]; ct = bytes.fromhex(txt[3].split("=", 1)[1])
print("iter", it, "salt", salt.hex(), "verify", ver, "ct bytes", len(ct))
for pw in sys.argv[2:]:
    for dklen in (32, 16, 64):
        dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, it, dklen)
        for start in (0, 1):
            ks = b"".join(hashlib.sha256(dk + struct.pack("<I", c)).digest() for c in range(start, start + len(ct) // 32 + 1))
            pt = bytes(a ^ b for a, b in zip(ct, ks))
            checks = {"sha256(pt)": hashlib.sha256(pt).hexdigest()[:16], "sha256(dk)": hashlib.sha256(dk).hexdigest()[:16], "sha256(pw)": hashlib.sha256(pw.encode()).hexdigest()[:16]}
            ok = [k for k, v in checks.items() if v == ver]
            if ok or pt.startswith(b"LISATHON{"):
                print("OPEN", pw, "dklen", dklen, "ctr start", start, "verify matches:", ok, "->", pt)
                break
        else:
            continue
        break
    else:
        print("no", pw)
```

**출력 원본: `work/residual_compass/out/07_solve4_XYZL.txt`**

```text
order XYZL R =
 [[ 6.5    4.798 -3.906  3.398]
 [-0.     6.504  4.2   -3.597]
 [-0.    -0.     6.502  3.903]
 [ 0.     0.     0.     6.505]]
layer centres [-9.056 -0.029  8.839] sizes [855 865 854] within-layer std [0.539, 0.633, 0.572]
layer 0 std x,y,z [5.156 1.872 0.47 ] robust spread (p5..p95) [16.383  5.381  0.584]
layer 1 std x,y,z [0.677 5.387 1.9  ] robust spread (p5..p95) [ 0.439 16.378  5.231]
layer 2 std x,y,z [1.816 0.329 5.294] robust spread (p5..p95) [ 5.166  0.499 16.48 ]
```

**출력 원본: `work/residual_compass/out/08_vault.txt`**

```text
iter 200000 salt 8f9b80bf6f5ef5b604858f3060de9b2f verify 92259cb790f2ac11 ct bytes 41
OPEN LATENT-VECTOR-COSINE dklen 32 ctr start 0 verify matches: [] -> b'LISATHON{pr0b3_th3_r3s1du4l_l4t3nt_sp4c3}'
```
