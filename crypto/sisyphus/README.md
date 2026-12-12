# Sisyphus writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | Crypto, 485점 |
| 플래그 | `LISATHON{no_shortcut_down_the_hill_unless_you_factor_the_smooth_prime_8f3d}` |
| 플랫폼 제출 결과 | 풀이 기록에는 없음 (핸드아웃의 vault.verify 태그로 자체 검증, 제출은 팀) |
| 풀이 기록 원본 | `work/sisyphus/` (notes.md, scripts/cheap.py, pm1.py, solve.py, cap/03~04, handout/) |

## 핵심 원리
RSW 타임락(y = g^(2^T) mod N)의 안전성은 phi(N)을 모른다는 데서 나온다. N의 한 인수 p가 **p−1이 매끄러운 수(smooth)**가 되도록 만들어져 있어 Pollard p−1로 바로 인수분해된다. phi(N)을 알면 오일러 정리로 지수 2^T를 phi(N)으로 먼저 줄일 수 있어(gcd(2, N) = 1), 2^45번의 순차 제곱이 모듈러 거듭제곱 한 번으로 바뀐다.

## 주어진 것
`timelock.json` (N 1024비트, T = 35184372088832 = 2^45, g = 2, vault.ct 75바이트, vault.verify 8바이트), `README.txt`. 서비스 없음. key = sha256(y를 128바이트 big-endian)이고 그 키로 플래그가 암호화돼 있다. 암호 방식과 verify의 정의는 문서에 없다. 순차 제곱 2^45회는 하지 않았다.

## 풀이 단계
1. **저비용 인수분해 테스트** (`scripts/cheap.py`): N은 합성수, 완전 거듭제곱 아님, 10^6 이하 소인수 없음, Fermat 200만 회 실패, 작은 배수 Fermat(p/q가 작은 분수 비) 실패.
2. **Pollard p−1** (`scripts/pm1.py`, B1 = 3,000,000): 약 1.2초 만에 적중. gcd(a−1, N) = p (512비트). 실제로 필요한 B1은 p−1의 최대 소인수 1021387이고 p−1 = 2 × 20비트 소수 26개다. Williams p+1은 필요 없었다.
3. **지수 단축** (`scripts/solve.py`): p, q 모두 512비트 소수이고 p·q = N임을 확인.
   - e = 2^T mod (p−1)(q−1), y = 2^e mod N
   - CRT 형태(mod p−1, mod q−1 각각)로 다시 계산해 같은 값임을 확인
   - key = sha256(y.to_bytes(128, 'big'))
4. **복호화**: 암호 방식이 문서에 없어 후보를 시험했다. 키스트림 블록 i = sha256(key || i를 4바이트 little-endian), i는 0부터, ct와 XOR하면 75바이트 전체가 읽히는 평문이 나온다. (big-endian 카운터는 첫 32바이트만 맞는다. 카운터 0은 두 표기가 같기 때문이다.)

## 재현
```
pip install gmpy2
python3 -I scripts/solve.py handout/timelock.json      # 몇 초
```

## 검증
- sha256(key || plaintext)의 앞 8바이트 = `93d3c602383dd90f`이고 JSON의 vault.verify와 일치한다(핸드아웃 안의 값으로 자체 검증).
- y를 두 가지 방법(phi(N)으로 줄인 지수, CRT)으로 계산해 같은 값.
- 플래그 문구("factor the smooth prime")가 찾은 원인과 일치한다.

## 풀이 스크립트와 출력 (원본 그대로)

**스크립트: `work/sisyphus/scripts/solve.py`**

```python
"""Sisyphus solve: factor N with Pollard p-1, shortcut exponent via phi(N), derive key, try vault decodings."""
import json, sys, hashlib, hmac
import gmpy2
from gmpy2 import mpz, gcd, powmod, next_prime, is_prime
j = json.load(open(sys.argv[1]))
N = mpz(int(j["N"], 16)); T = j["T"]; g = mpz(j["g"])
ct = bytes.fromhex(j["vault"]["ct"]); ver = bytes.fromhex(j["vault"]["verify"])
# 1) Pollard p-1
a = mpz(2); p = mpz(2); B1 = 3_000_000; n = 0; f = mpz(1)
while p < B1:
    pp = p
    while pp * p <= B1: pp *= p
    a = powmod(a, pp, N); n += 1
    if n % 2000 == 0:
        f = gcd(a - 1, N)
        if f != 1: break
    p = next_prime(p)
assert 1 < f < N
P, Q = f, N // f
assert P * Q == N and is_prime(P) and is_prime(Q)
print("p =", P); print("q =", Q); print("p bits", P.bit_length(), "q bits", Q.bit_length())
# 2) exponent shortcut
phi = (P - 1) * (Q - 1)
e = powmod(2, T, phi)
y = powmod(g, e, N)
# cross-check with CRT form
yp = powmod(g, powmod(2, T, P - 1), P); yq = powmod(g, powmod(2, T, Q - 1), Q)
assert y % P == yp and y % Q == yq
print("y =", hex(y))
key = hashlib.sha256(int(y).to_bytes(128, "big")).digest()
print("key =", key.hex(), "ct len", len(ct), "verify", ver.hex())
# 3) candidates for 'verify'
cands = {"sha256(key)": hashlib.sha256(key).digest(), "sha256(y)": key, "sha256(ybytes+..)": hashlib.sha256(int(y).to_bytes(128, "big")).digest()}
for k, v in cands.items():
    print("verify match", k, v[:8] == ver, v[:8].hex())
# 4) decodings
def show(name, pt):
    if b"LISATHON{" in pt or all(32 <= c < 127 for c in pt[:20]):
        print("PT", name, pt)
        for nm, v in (("sha256(pt)", hashlib.sha256(pt).digest()), ("sha256(key+pt)", hashlib.sha256(key + pt).digest()), ("hmac(key,pt)", hmac.new(key, pt, hashlib.sha256).digest())):
            print("   verify via", nm, v[:8] == ver)
# sha256 keystream variants
for name, blk in (("sha256(key||ctr4be)", lambda i: hashlib.sha256(key + i.to_bytes(4, "big")).digest()),
                  ("sha256(key||ctr4le)", lambda i: hashlib.sha256(key + i.to_bytes(4, "little")).digest()),
                  ("sha256(key||ctr8be)", lambda i: hashlib.sha256(key + i.to_bytes(8, "big")).digest()),
                  ("sha256(key||ctr1)", lambda i: hashlib.sha256(key + bytes([i])).digest()),
                  ("sha256(ctr4be||key)", lambda i: hashlib.sha256(i.to_bytes(4, "big") + key).digest())):
    for start in (0, 1):
        ks = b"".join(blk(i + start) for i in range(4))
        show(name + f" start{start}", bytes(x ^ y for x, y in zip(ct, ks)))
# chained
ks = b""; h = key
for _ in range(4): ks += h; h = hashlib.sha256(h).digest()
show("chain sha256 from key", bytes(x ^ y for x, y in zip(ct, ks)))
ks = b""; h = key
for _ in range(4): h = hashlib.sha256(h).digest(); ks += h
show("chain sha256 after key", bytes(x ^ y for x, y in zip(ct, ks)))
show("repeating key xor", bytes(c ^ key[i % 32] for i, c in enumerate(ct)))
ks = hashlib.shake_256(key).digest(len(ct)); show("shake256", bytes(x ^ y for x, y in zip(ct, ks)))
try:
    from Crypto.Cipher import AES, ChaCha20, ChaCha20_Poly1305
    from Crypto.Util import Counter
    for nl in (8, 12, 16):
        for k in (key, key[:16]):
            try: show(f"AES-CTR nonce{nl} k{len(k)}", AES.new(k, AES.MODE_CTR, nonce=ct[:nl] if nl < 16 else None, initial_value=int.from_bytes(ct[:16], 'big') if nl == 16 else 0).decrypt(ct[nl:]))
            except Exception as ex: pass
            try: show(f"AES-GCM nonce{nl} k{len(k)}", AES.new(k, AES.MODE_GCM, nonce=ct[:nl]).decrypt(ct[nl:]))
            except Exception as ex: pass
    show("AES-CTR zero", AES.new(key, AES.MODE_CTR, counter=Counter.new(128, initial_value=0)).decrypt(ct))
    for nl in (8, 12):
        show(f"chacha nonce{nl}", ChaCha20.new(key=key, nonce=ct[:nl]).decrypt(ct[nl:]))
        show(f"chacha zero nonce{nl}", ChaCha20.new(key=key, nonce=bytes(nl)).decrypt(ct))
except ImportError as ex:
    print("no pycryptodome", ex)
```

**스크립트: `work/sisyphus/scripts/pm1.py`**

```python
import json, sys, time
import gmpy2
from gmpy2 import mpz, gcd, powmod, next_prime
j = json.load(open(sys.argv[1])); N = mpz(int(j["N"], 16)); B1 = int(sys.argv[2])
print("N hex", hex(N)); print("N bin ones", bin(N).count("1"))
# p-1
t0 = time.time(); a = mpz(2); p = mpz(2); acc = 0
while p < B1:
    e = 1
    pp = p
    while pp * p <= B1: pp *= p
    a = powmod(a, pp, N); acc += 1
    if acc % 20000 == 0:
        f = gcd(a - 1, N)
        if f != 1: print("p-1 hit at prime", p, "gcd", f); break
    p = next_prime(p)
f = gcd(a - 1, N); print("p-1 final gcd", f if f != N else "N(all)", "B1", B1, time.time() - t0)
# p+1 (Williams) with several seeds
def lucas_v(A, k, n):
    # V_k(A) mod n
    v0, v1 = mpz(2), A
    for bit in bin(k)[2:]:
        if bit == '1':
            v0 = (v0 * v1 - A) % n; v1 = (v1 * v1 - 2) % n
        else:
            v1 = (v0 * v1 - A) % n; v0 = (v0 * v0 - 2) % n
    return v0
B1p = B1 // 10
for seed in (3, 5, 7):
    t0 = time.time(); v = mpz(seed); p = mpz(2)
    while p < B1p:
        pp = p
        while pp * p <= B1p: pp *= p
        v = lucas_v(v, int(pp), N); p = next_prime(p)
    f = gcd(v - 2, N); print("p+1 seed", seed, "gcd", f if f != N else "N(all)", "B1", B1p, time.time() - t0)
    if 1 < f < N: break
```

**출력 원본: `work/sisyphus/cap/04_pm1_factors.txt`**

```text
p-1 = {2: 1, 837929: 1, 901741: 1, 642881: 1, 605789: 1, 807539: 1, 776117: 1, 969131: 1, 951109: 1, 583753: 1, 941023: 1, 1011697: 1, 941929: 1, 526159: 1, 660769: 1, 984707: 1, 763957: 1, 908081: 1, 946853: 1, 721687: 1, 922729: 1, 909691: 1, 835123: 1, 588569: 1, 794231: 1, 911419: 1, 1021387: 1}
largest prime factor of p-1: 1021387
count 27
```

**출력 원본: `work/sisyphus/cap/03_solve.txt`**

```text
Sat Dec 12 04:16:56 UTC 2026
p = 8811345871539128442994955911315697055145343022719901972338652580306494062681051235875600251790639446043744099575492965665591375473112997962407437904860119
q = 13157546819275923891168787716182771608037456272819904513743028714403388737146466274563527694141279381852636845426968029275713260062722804400803451741269631
p bits 512 q bits 512
y = 0x4ec8e8c71460d268e00f5d7755c55a7a1663904e600fa6e332311b81dd9a278346c5864847bce514ec4b585aa27f86f9f03ae9c74fd44e873e18db98279d0863ed400d509cfb655463d8deea977289a611f6705b8f22e426c46b8daf22763447d523d879c0f481a1a6dd03e8e236bbae1f3e8b1cae9c248a69a00065045b2ac4
key = 39153f3aaf323d37aba4834dea9c66ba1c0f54c3ae580db8e5f33ac087a52662 ct len 75 verify 93d3c602383dd90f
verify match sha256(key) False 093d5e885eb32097
verify match sha256(y) False 39153f3aaf323d37
verify match sha256(ybytes+..) False 39153f3aaf323d37
PT sha256(key||ctr4be) start0 b'LISATHON{no_shortcut_down_the_hi\xc7\x1b\x859\xcf$\xf5\xa5~6\xb0\xf3\x13Z9\x8e\xf4\x80\xc4\xde6\x967\xe1\x8fhR\xa9\xa5\x9a\xb9\xd0\x94\x12\x19\x93\x81\xa6O\xe7A\x7f\xdf'
   verify via sha256(pt) False
   verify via sha256(key+pt) False
   verify via hmac(key,pt) False
PT sha256(key||ctr4le) start0 b'LISATHON{no_shortcut_down_the_hill_unless_you_factor_the_smooth_prime_8f3d}'
   verify via sha256(pt) False
   verify via sha256(key+pt) True
   verify via hmac(key,pt) False
```
