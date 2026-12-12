# Orrery Mosaic writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | vision / ai, 404점 |
| 플래그 | `LISATHON{r0t4t3d_p0rth0l3_m0s41c_g3st4lt}` |
| 플랫폼 제출 결과 | 오답 처리 없음 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 풀이 당시 확인: 오프라인 금고 복호화로 확인, 제출은 팀 |
| 풀이 기록 원본 | `work/orrery_mosaic/` (notes.md, scripts/) |

금고 암호: `QUARTZ-HELIX-AMBER`

## 핵심 원리
1. 체인형 암호화(앞 동전의 복원 결과가 뒤 동전의 키에 들어감)는 맨 앞 단위부터 하나씩 "그림다운가(이웃 픽셀 차이 평균)"로 검증하면 디코더의 버그를 따로따로 찾을 수 있다. 최종 CRC는 마지막 확인용이다.
2. 원형 조각은 가장자리가 한 점에서만 닿아 테두리 맞추기가 약하다. 대신 조각 내부 단서(글자 색 = 행, 테두리 방향 = 회전, 반쪽 글자 짝 = 열)로 배치를 정한다.

## 주어진 것
`board.html` (JS 디코더, CRC MISMATCH로 고장), `coins.mzc` (552,980바이트), `vault.enc` (텍스트). 오프라인.

## 풀이 단계
1. **파일 구조**: magic `MZC1`, w=h=96, 동전 20개, seed=0x4d5a4331, 기대 CRC=0xa83ee5a2. 디코더는 동전 k마다 slot 위치의 암호문을 xorshift32 키스트림(상태 = seed ^ chain ^ k*0x9E3779B9)으로 XOR하고, 뒤집기와 채널 재배열을 한 뒤 복원한 바이트로 chain을 FNV-1a 갱신한다.
2. **k=0 동전 찾기** (`scripts/t1.py`): k=0은 chain 초깃값만 쓰므로 혼자 검증할 수 있다. 20개 slot을 모두 풀어 매끄러움 점수를 보니 slot 19만 14.7, 나머지는 약 170(잡음). board.html은 slot 7을 읽으므로 slot 식이 틀렸다.
3. **k=1로 채널 순서와 뒤집기 확정** (`scripts/t2.py`): 채널 순열 6가지 × 뒤집기 2가지 중 순열 (2,0,1) + 뒤집기 없음일 때만 slot 2가 점수 15.4.
4. **전체 복호화와 CRC** (`scripts/decode_fixed.py`): slot 순서 (3k+19)%20, 뒤집기는 홀수 k. CRC 0xa83ee5a2 = 헤더 값 → CRC OK.
   - **버그 3개**: (1) slot `(k*7+7)%n` → `(k*3+19)%n`, (2) vflip `(k&1)===0` → `(k&1)===1`, (3) 채널 `xored[src+1],[src+2],[src+0]` → `xored[src+2],[src+0],[src+1]`
5. **행과 회전** (눈으로 + `scripts/colors.py`): 글자 조각 색이 세 가지(연하늘 e0f2fe, 노랑 fef08a, 흰색 f8fafc)이고 동전마다 한두 가지뿐이다. 단어가 행 사이 틈에 걸치므로 색 하나가 단어 하나다. 색 조합으로 5개씩 네 행이 정해진다. 글자 조각은 동전의 위나 아래, 테두리는 바깥쪽이라는 조건으로 20개의 회전이 정해진다.
6. **180도 수정** (`scripts/render.py`): 첫 렌더에서 글자가 뒤집혀 보였다. 좌우 반전으로는 N이 맞지 않았고 180도 회전하니 Q, Z, H, X, T가 바로 섰다.
7. **열 순서** (`scripts/zoom.py`): 위아래 반쪽 글자를 짝지어 AMBER, HELIX, QUARTZ를 읽었다. 최종 배치(위→아래, 왼→오, 수리한 디코더의 k):
   ```
   1, 15, 11, 18, 9
   8, 2, 6, 12, 10
   4, 19, 3, 7, 13
   16, 14, 5, 17, 0
   ```
8. **금고 열기** (`scripts/vault.py`): dk = PBKDF2-HMAC-SHA256("QUARTZ-HELIX-AMBER", salt, 200000, 32), 키스트림 = SHA256(dk || u32_le(ctr)), ctr는 0부터. 첫 시도에 플래그가 나왔다(암호 시도 1회, 무작위 대입 없음).

## 재현
```
pip install numpy Pillow
python3 -I scripts/solve.py <핸드아웃 폴더> <출력 폴더>     # CRC OK, final.png, 플래그까지 한 번에
```

## 검증
- 수리한 디코더의 CRC가 헤더 값과 일치한다.
- solve.py로 처음부터 다시 실행해 같은 CRC, 같은 그림(픽셀 차이 0), 같은 플래그를 확인했다.
- 확인하지 못한 것: `vault.enc`의 `verify_sha256_16` 필드가 무엇의 해시인지(dk, 평문, 암호 문자열의 SHA-256 앞 16자리는 모두 아님). 평문이 플래그 형식 41바이트로 깨끗하게 나와 정답으로 판단했다.

## 풀이 스크립트 (원본 그대로)

**스크립트: `work/orrery_mosaic/scripts/solve.py`**

```python
#!/usr/bin/env python3
"""Orrery Mosaic (LISAthon 2026, 404) - end-to-end reproduction.
usage: python3 -I solve.py <handout_dir> <out_dir>
Needs numpy + Pillow. Decodes coins.mzc with the three decoder fixes, checks the CRC,
renders the assembled 5x4 map (final.png) and opens vault.enc with the three words."""
import sys, struct, zlib, hashlib
import numpy as np
from PIL import Image, ImageDraw
M = 0xFFFFFFFF
src, out = sys.argv[1], sys.argv[2]

# ---------- stage 1: repaired decoder ----------
b = open(src + '/coins.mzc', 'rb').read()
assert b[:4] == b'MZC1'
w, h, n = struct.unpack('<HHH', b[4:10])
seed, expected = struct.unpack('<II', b[12:20])
raw = np.frombuffer(b[20:], dtype=np.uint8); cb = w * h * 3

def keystream(st, n):                      # xorshift32 13/17/5, low byte (unchanged from board.html)
    o = np.empty(n, dtype=np.uint8)
    for i in range(n):
        st ^= (st << 13) & M; st ^= st >> 17; st ^= (st << 5) & M
        o[i] = st & 0xFF
    return o
def fnv(buf, hsh):                         # FNV-1a chaining (unchanged)
    for x in buf: hsh = ((hsh ^ x) * 16777619) & M
    return hsh

chain = seed ^ 0x811C9DC5
coins = []
for k in range(n):
    slot = (k * 3 + 19) % n                # FIX 1: board.html had (k*7+7)%n
    st = (seed ^ chain ^ ((k * 0x9E3779B9) & M)) & M or 1
    x = (raw[slot*cb:(slot+1)*cb] ^ keystream(st, cb)).reshape(h, w, 3)
    if k & 1: x = x[::-1]                  # FIX 2: vflip on ODD k (board.html: even k)
    x = np.ascontiguousarray(x[:, :, [2, 0, 1]])   # FIX 3: R,G,B = xored[2],[0],[1] (board.html: 1,2,0)
    chain = fnv(x.tobytes(), chain)
    coins.append(x)
crc = zlib.crc32(b''.join(c.tobytes() for c in coins))
print('CRC %08x expected %08x ->' % (crc, expected), 'CRC OK' if crc == expected else 'CRC MISMATCH')
assert crc == expected

# ---------- stage 2: assembled board ----------
# rows top->bottom, left->right: (coin index k, counter-clockwise rotation in degrees)
ROWS = [[(1,180),(15,270),(11,45),(18,180),(9,315)],
        [(8,180),(2,180),(6,180),(12,315),(10,135)],
        [(4,180),(19,315),(3,135),(7,135),(13,135)],
        [(16,225),(14,270),(5,270),(17,225),(0,180)]]
S = 3
W = Image.new('RGB', (5*96*S, 4*96*S), (11, 15, 23))
mask = Image.new('L', (96*S, 96*S), 0); ImageDraw.Draw(mask).ellipse((0, 0, 96*S-1, 96*S-1), fill=255)
for r, row in enumerate(ROWS):
    for q, (k, deg) in enumerate(row):
        im = Image.fromarray(coins[k]).resize((96*S, 96*S), Image.NEAREST)
        im = im.rotate(deg, resample=Image.NEAREST if deg % 90 == 0 else Image.BICUBIC)
        W.paste(im, (q*96*S, r*96*S), mask)
W.save(out + '/final.png'); print('wrote', out + '/final.png')

# ---------- stage 3: vault ----------
f = {}
for line in open(src + '/vault.enc').read().splitlines()[1:]:
    for part in line.split(';'):
        a, v = part.split('=', 1); f[a] = v
pw = 'QUARTZ-HELIX-AMBER'
dk = hashlib.pbkdf2_hmac('sha256', pw.encode(), bytes.fromhex(f['salt']), int(f['iter']), 32)
ct = bytes.fromhex(f['ciphertext_hex'])
ks = b''.join(hashlib.sha256(dk + struct.pack('<I', c)).digest() for c in range(len(ct)//32 + 1))
print(pw, '->', bytes(a ^ b for a, b in zip(ct, ks)).decode())
```

**스크립트: `work/orrery_mosaic/scripts/vault.py`**

```python
# usage: python3 -I vault.py vault.enc PASS [PASS...]
import sys, hashlib, struct
txt=open(sys.argv[1]).read()
print(txt)
f={}
for line in txt.splitlines()[1:]:
    for part in line.split(';'):
        k,v=part.split('=',1); f[k]=v
salt=bytes.fromhex(f['salt']); ct=bytes.fromhex(f['ciphertext_hex']); it=int(f['iter'])
for pw in sys.argv[2:]:
    for saltv,sn in ((salt,'saltbytes'),(f['salt'].encode(),'salthex')):
        dk=hashlib.pbkdf2_hmac('sha256',pw.encode(),saltv,it,32)
        ks=b''.join(hashlib.sha256(dk+struct.pack('<I',c)).digest() for c in range(len(ct)//32+1))
        pt=bytes(a^b for a,b in zip(ct,ks))
        print(pw,sn,'verify(dk)',hashlib.sha256(dk).hexdigest()[:16],'verify(pt)',hashlib.sha256(pt).hexdigest()[:16],pt)
```
