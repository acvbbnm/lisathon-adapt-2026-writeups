# Secure Settlement writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | fin / crypto + reversing, 378점 |
| 플래그 | `LISATHON{whitebox_7f3a9c2e_a91_f4}` |
| 플랫폼 제출 결과 | 오답 처리 없음 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 풀이 당시 확인: 공개 검증 벡터 3개 일치로 확인, 제출은 팀 |
| 풀이 기록 원본 | `work/secure_settlement/` (notes.md, scripts/, cap/03_solve.txt) |

## 핵심 원리
화이트박스 AES는 키를 테이블에 녹여 숨긴다. 그런데 이 구현은 라운드 사이에 테이블 출력끼리 그냥 XOR한다(인코딩된 XOR 테이블이 없음). 그러면 내부 상태 인코딩은 GF(2)-선형(아핀)일 수밖에 없다. AES에서 비선형인 부분은 S-box 하나뿐이므로, 테이블에서 S-box를 "벗겼을 때 나머지가 선형이 되는" 키 바이트는 하나뿐이다. 바이트마다 256개 후보를 넣어 보면 키가 나온다. 정적 분석만으로 끝난다(실행 파일은 한 번도 실행하지 않음).

## 주어진 것
`README.md`, `settlement_tool`, `libwbaes.so`, `public_vectors.json` (검증 벡터 3개), `settlement.enc` (256바이트, IV || AES-128-CBC, PKCS#7). JSON의 `audit_note`가 답.

## 풀이 단계
1. **파일 확인** (`file`, `nm -D`, `readelf -S`): libwbaes.so는 export 하나(`settlement_encrypt_block` @0x1120), .rodata가 0x27000바이트로 전부 테이블.
2. **디스어셈블** (`objdump -d -M intel`)로 읽은 구조:
   - 0x28000: 16×256 바이트 테이블 E[i] (입력 바이트 인코딩)
   - 0x27000: 16×256 바이트 테이블, 결과가 죽은 변수에만 쓰임(미끼)
   - 0x23000: 16×256 dword, 1라운드 T-box. `state[col] ^= T1[i][E[i][in[i]]]`
   - 0x3000: 8라운드 × 16 × 256 dword (2~9라운드)
   - 0x2000: 16×256 바이트, 최종 라운드
3. **최종 테이블 검사** (`scripts/analyze.py`): `F[j][x] == S[x^a]^b`인 (a,b)는 없다 → 바이트 단위 선형 인코딩이 걸려 있다.
4. **선형성 판별로 키 복구** (`scripts/recover.py`):
   - 1라운드: G_i(x) = T1[i][E[i][x]] = M(S(x^k_i)) ^ c. 후보 k마다 y → G(S⁻¹(y)^k) ^ G(S⁻¹(0)^k)가 선형인지 검사. 맞는 k에서만 선형이고 바이트마다 후보가 정확히 1개.
     **key = `244a6c837265e9e8f19465230915df5d`**
   - 최종 라운드: F[j][x] = S(A(x)) ^ b. 후보 b마다 S⁻¹(F[j][x]^b)가 아핀인지 검사 → 10라운드 키 `54342b6d2d8c8e1c0303e80d0d0ed933`.
5. **복호화** (`scripts/solve.py`): settlement.enc를 AES-128-CBC로 풀고 PKCS#7 패딩 확인, JSON 파싱.

## 재현
```
pip install pycryptodome
python -I scripts/solve.py libwbaes.so public_vectors.json settlement.enc
```

## 검증
- 복구한 key를 키 스케줄로 확장한 10라운드 키가 최종 테이블에서 따로 구한 값과 일치한다(교차 검증).
- public_vectors.json의 3개 벡터 모두 일치.
- 패딩 정상, JSON 필드 7개 중 플래그 형식은 audit_note 하나뿐.

## 풀이 스크립트와 출력 (원본 그대로)

**스크립트: `work/secure_settlement/scripts/recover.py`**

```python
import sys, struct, json, ctypes
libpath, vecpath = sys.argv[1], sys.argv[2]
lib = open(libpath,'rb').read()
def b(off,n): return lib[off:off+n]
def mk():
    p=q=1; s=[0]*256
    while True:
        p = p ^ ((p<<1)&0xff) ^ (0x1b if p&0x80 else 0)
        q ^= q<<1; q ^= q<<2; q ^= q<<4; q &= 0xff
        if q&0x80: q ^= 0x09
        x = q ^ ((q<<1|q>>7)&0xff) ^ ((q<<2|q>>6)&0xff) ^ ((q<<3|q>>5)&0xff) ^ ((q<<4|q>>4)&0xff)
        s[p] = x ^ 0x63
        if p==1: break
    s[0]=0x63; return s
S=mk(); Si=[0]*256
for i,v in enumerate(S): Si[v]=i
F=[b(0x2000+256*j,256) for j in range(16)]
E=[b(0x28000+256*j,256) for j in range(16)]
T1=[struct.unpack('<256I', b(0x23000+1024*j,1024)) for j in range(16)]

def is_linear(f):  # f: list of 256 ints with f[0]==0, test f(x^y)=f(x)^f(y)
    if f[0]!=0: return False
    basis=[f[1<<i] for i in range(8)]
    for x in range(256):
        v=0
        for i in range(8):
            if x>>i&1: v^=basis[i]
        if v!=f[x]: return False
    return True

# Round 1: G_i(x) = T1[i][E[i][x]];  expect G_i(x) = M(S(x^k)) ^ c  with M GF(2)-linear 8->32
k0=[]
for i in range(16):
    G=[T1[i][E[i][x]] for x in range(256)]
    cands=[]
    for k in range(256):
        # h(y) = G(Si[y]^k) ^ G(Si[0]^k) must be linear in y
        h=[G[Si[y]^k]^G[Si[0]^k] for y in range(256)]
        if is_linear(h): cands.append(k)
    k0.append(cands)
print("round-1 key byte candidates:", k0)

# Final round: F[j][x] = S(A(x)) ^ b, A affine
k10=[]
for j in range(16):
    cands=[]
    for bb in range(256):
        g=[Si[F[j][x]^bb] for x in range(256)]
        h=[v^g[0] for v in g]
        if is_linear(h): cands.append(bb)
    k10.append(cands)
print("final key byte candidates (in table order j):", k10)
```

**스크립트: `work/secure_settlement/scripts/solve.py`**

```python
# Secure Settlement solve: static key recovery from white-box tables -> verify -> decrypt
# usage: python -I solve.py <libwbaes.so> <public_vectors.json> <settlement.enc>
import sys, struct, json
from Crypto.Cipher import AES
libpath, vecpath, encpath = sys.argv[1:4]
lib = open(libpath,'rb').read()
def b(off,n): return lib[off:off+n]
def mk():
    p=q=1; s=[0]*256
    while True:
        p = p ^ ((p<<1)&0xff) ^ (0x1b if p&0x80 else 0)
        q ^= q<<1; q ^= q<<2; q ^= q<<4; q &= 0xff
        if q&0x80: q ^= 0x09
        x = q ^ ((q<<1|q>>7)&0xff) ^ ((q<<2|q>>6)&0xff) ^ ((q<<3|q>>5)&0xff) ^ ((q<<4|q>>4)&0xff)
        s[p] = x ^ 0x63
        if p==1: break
    s[0]=0x63; return s
S=mk(); Si=[0]*256
for i,v in enumerate(S): Si[v]=i
E =[b(0x28000+256*j,256) for j in range(16)]                         # input byte encodings
T1=[struct.unpack('<256I', b(0x23000+1024*j,1024)) for j in range(16)] # round-1 T-boxes
F =[b(0x2000+256*j,256) for j in range(16)]                          # final-round tables
def is_linear(f):
    if f[0]!=0: return False
    basis=[f[1<<i] for i in range(8)]
    for x in range(256):
        v=0
        for i in range(8):
            if x>>i&1: v^=basis[i]
        if v!=f[x]: return False
    return True
key=[]
for i in range(16):
    G=[T1[i][E[i][x]] for x in range(256)]
    c=[k for k in range(256) if is_linear([G[Si[y]^k]^G[Si[0]^k] for y in range(256)])]
    assert len(c)==1, (i,c); key.append(c[0])
key=bytes(key); print("recovered key:", key.hex())
k10=[]
for j in range(16):
    c=[]
    for bb in range(256):
        g=[Si[F[j][x]^bb] for x in range(256)]
        if is_linear([v^g[0] for v in g]): c.append(bb)
    assert len(c)==1; k10.append(c[0])
k10=bytes(k10)
# key schedule cross-check
def expand(k):
    w=[list(k[i:i+4]) for i in range(0,16,4)]; rc=1
    for i in range(4,44):
        t=list(w[i-1])
        if i%4==0:
            t=t[1:]+t[:1]; t=[S[x] for x in t]; t[0]^=rc; rc=(rc<<1)^(0x11b if rc&0x80 else 0)
        w.append([a^c for a,c in zip(w[i-4],t)])
    return bytes(sum(w[40:44],[]))
print("round-10 key from schedule:", expand(key).hex())
print("round-10 key from final tables:", k10.hex(), "match:", expand(key)==k10)
vec=json.load(open(vecpath))
ok=True
for v in vec["vectors"]:
    ct=AES.new(key,AES.MODE_ECB).encrypt(bytes.fromhex(v["pt"])).hex()
    print("vector", v["pt"], ct, ct==v["ct"]); ok &= ct==v["ct"]
assert ok
enc=open(encpath,'rb').read()
pt=AES.new(key,AES.MODE_CBC,enc[:16]).decrypt(enc[16:])
pad=pt[-1]; assert 1<=pad<=16 and pt[-pad:]==bytes([pad])*pad
pt=pt[:-pad]
print("plaintext:"); print(pt.decode())
doc=json.loads(pt)
print("audit_note =", doc["audit_note"])
```

**출력 원본: `work/secure_settlement/cap/03_solve.txt`**

```text
Sat Dec 12 00:38:21 UTC 2026
recovered key: 244a6c837265e9e8f19465230915df5d
round-10 key from schedule: 54342b6d2d8c8e1c0303e80d0d0ed933
round-10 key from final tables: 54342b6d2d8c8e1c0303e80d0d0ed933 match: True
vector 00000000000000000000000000000000 64b4b0f26d55d00781cb40eb74ad6b0b True
vector 000102030405060708090a0b0c0d0e0f ba99f63c41abb0e14d5885ff24f7cf6c True
vector 00112233445566778899aabbccddeeff a14b3707c2624717663b39e63687b271 True
plaintext:
{
  "terminal_id": "POS-042",
  "business_date": "2026-09-23",
  "transaction_count": 128,
  "approved_amount": 18425000,
  "currency": "KRW",
  "settlement_status": "CLOSED",
  "audit_note": "LISATHON{whitebox_7f3a9c2e_a91_f4}"
}
audit_note = LISATHON{whitebox_7f3a9c2e_a91_f4}
```
