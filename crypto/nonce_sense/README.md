# Nonce Sense writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | Crypto, 481점 |
| 플래그 | `LISATHON{h1dd3n_number_problem_lattice_r3duc3d_the_biased_nonces_7c4a}` |
| 플랫폼 제출 결과 | 정답 처리됨 (팀원 확인, 12-12 12:12 KST) |
| 풀이 기록 원본 | `work/nonce_sense/` (notes.md, scripts/solve.py, cap/01_solve.txt, handout/README.txt) |

## 핵심 원리
ECDSA의 nonce k가 편향되면(여기서는 상위 약 128비트가 0) 서명 하나가 개인키에 대한 선형 관계식 하나와 "k가 작다"는 정보를 준다. 이것이 숨은 수 문제(HNP)이고, 서명 수 × 누출 비트 > 키 비트(6 × 128 > 256)면 작은 격자의 LLL 축소로 개인키가 나온다.

## 주어진 것
`capture.json` (secp256k1 공개키와 서명 6개: msg, r, s), `vault.enc` (ct 70바이트, verify 16 hex), `README.txt`. README가 키 유도와 스트림 방식을 명시한다: key = sha256(d 32바이트 big-endian), 키스트림 블록 = sha256(key || u32_le(ctr)), 무결성 sha256(key || plaintext)[:16] == verify.

## 풀이 단계
명령 하나로 끝난다: `python3 -I scripts/solve.py handout/capture.json handout/vault.enc`

1. **관계식**: z_i = sha256(msg_i) mod n (msg는 ASCII 문자열 그대로). k_i = a_i + t_i·d (mod n), a_i = z_i/s_i, t_i = r_i/s_i, 0 ≤ k_i < 2^128.
2. **격자 구성**: k_i에서 2^127을 빼서 중심을 0으로 옮기고(recentering, 여유 1비트 확보) 8×8 격자를 만든다. 전체에 n을 곱해 정수로 유지한다.
   - i행(6개): n²·e_i
   - 7행: (t_1·n, …, t_6·n, 2^127, 0)
   - 8행: ((a_1 − 2^127)·n, …, (a_6 − 2^127)·n, 0, 2^127·n)
   - 짧은 벡터 = ((k_i − 2^127)·n, …, d·2^127, 2^127·n). 마지막 좌표가 ±2^127·n인 행에서 d를 읽는다.
3. **LLL**: 순수 파이썬 유리수 구현(차원 8이라 1초 이내, 외부 패키지 없음).
4. **결과**:
   - d = `0x6dbca290a9eab7061f00bca0042db9232c61275c9e6b6cf8950e87d7f5606616`
   - 복원한 nonce 6개가 125~128비트(가설 확인)
5. **복호화**: README 방식대로 key = sha256(d), 키스트림 XOR → 플래그.

## 검증
- 서명 6개 모두 공개키로 검증된다(해시 정의 확인).
- d·G == pub.
- vault의 무결성 태그 일치(533053b9a7c2f8e8).
- 스크립트는 처음부터 끝까지 한 번에 돌아간다(1회 실행). 핸드아웃에 미끼나 함정 문구는 없었다.

## 풀이 스크립트와 출력 (원본 그대로)

**스크립트: `work/nonce_sense/scripts/solve.py`**

```python
#!/usr/bin/env python3
"""Nonce Sense: HNP lattice attack on biased-nonce secp256k1 ECDSA.
usage: python3 -I solve.py capture.json vault.enc
"""
import sys, json, hashlib
from fractions import Fraction

p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
G = (0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
     0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)

def add(P, Q):
    if P is None: return Q
    if Q is None: return P
    if P[0] == Q[0] and (P[1] + Q[1]) % p == 0: return None
    if P == Q: l = 3 * P[0] * P[0] * pow(2 * P[1], -1, p) % p
    else: l = (Q[1] - P[1]) * pow(Q[0] - P[0], -1, p) % p
    x = (l * l - P[0] - Q[0]) % p
    return (x, (l * (P[0] - x) - P[1]) % p)

def mul(k, P):
    R = None
    while k:
        if k & 1: R = add(R, P)
        P = add(P, P); k >>= 1
    return R

def lll(B, delta=Fraction(3, 4)):
    """Exact-rational textbook LLL on integer row basis."""
    B = [list(r) for r in B]; m = len(B)
    def gs():
        Bs, mu = [], [[Fraction(0)] * m for _ in range(m)]
        for i in range(m):
            v = [Fraction(x) for x in B[i]]
            for j in range(i):
                mu[i][j] = sum(Fraction(a) * b for a, b in zip(B[i], Bs[j])) / sum(b * b for b in Bs[j])
                v = [a - mu[i][j] * b for a, b in zip(v, Bs[j])]
            Bs.append(v)
        return Bs, mu
    Bs, mu = gs(); k = 1
    nrm = lambda v: sum(x * x for x in v)
    while k < m:
        for j in range(k - 1, -1, -1):
            q = round(mu[k][j])
            if q:
                B[k] = [a - q * b for a, b in zip(B[k], B[j])]
                Bs, mu = gs()
        if nrm(Bs[k]) >= (delta - mu[k][k - 1] ** 2) * nrm(Bs[k - 1]):
            k += 1
        else:
            B[k], B[k - 1] = B[k - 1], B[k]
            Bs, mu = gs(); k = max(k - 1, 1)
    return B

def main(cap_path, vault_path):
    cap = json.load(open(cap_path)); vault = json.load(open(vault_path))
    pub = (int(cap["pub"]["x"], 16), int(cap["pub"]["y"], 16))
    assert (pub[1] ** 2 - pub[0] ** 3 - 7) % p == 0, "pub not on curve"
    sigs = []
    for s_ in cap["signatures"]:
        z = int.from_bytes(hashlib.sha256(s_["msg"].encode()).digest(), "big") % n
        r, s = int(s_["r"], 16), int(s_["s"], 16)
        # sanity: signature verifies under pub
        w = pow(s, -1, n)
        X = add(mul(z * w % n, G), mul(r * w % n, pub))
        print("sig verifies:", X[0] % n == r, "| msg:", s_["msg"])
        sigs.append((z, r, s))
    assert len({r for _, r, _ in sigs}) == len(sigs)
    m = len(sigs); Bk = 1 << 128
    # k_i = a_i + t_i * d (mod n), 0 <= k_i < Bk ; recenter k_i - Bk/2 in [-Bk/2, Bk/2)
    t = [r * pow(s, -1, n) % n for z, r, s in sigs]
    a = [z * pow(s, -1, n) % n for z, r, s in sigs]
    half = Bk // 2
    # rows: n*e_i ; (t_1..t_m, half/n-scaled) ; (a_1-half.., 0, half)
    # scale all by n so that the d-column weight half/n stays integral: column m = half (for d), entries *n elsewhere
    M = []
    for i in range(m):
        row = [0] * (m + 2); row[i] = n * n; M.append(row)
    M.append([ti * n for ti in t] + [half, 0])
    M.append([(ai - half) * n for ai in a] + [0, half * n])
    R = lll(M)
    found = None
    for row in R:
        if abs(row[m + 1]) != half * n: continue
        sign = 1 if row[m + 1] > 0 else -1
        d = (sign * row[m]) * pow(half, -1, n) % n  # row[m] = d' * half where d' = d mod n representative
        for cand in (d, (-d) % n):
            if mul(cand, G) == pub: found = cand
    if found is None:
        # fallback: derive d from each short row's k-vector
        for row in R:
            for sgn in (1, -1):
                k0 = sgn * row[0] // n + half
                z, r, s = sigs[0]
                cand = (s * k0 - z) * pow(r, -1, n) % n
                if mul(cand, G) == pub: found = cand
    assert found is not None, "d not found"
    d = found
    print("d =", hex(d))
    print("d*G == pub:", mul(d, G) == pub)
    for z, r, s in sigs:
        k = (z + r * d) * pow(s, -1, n) % n
        print("k bits:", k.bit_length(), hex(k))
    key = hashlib.sha256(d.to_bytes(32, "big")).digest()
    ct = bytes.fromhex(vault["ct"]); ks = b""; ctr = 0
    while len(ks) < len(ct):
        ks += hashlib.sha256(key + ctr.to_bytes(4, "little")).digest(); ctr += 1
    pt = bytes(x ^ y for x, y in zip(ct, ks))
    tag = hashlib.sha256(key + pt).hexdigest()[:16]
    print("verify tag ok:", tag == vault["verify"], tag, vault["verify"])
    print("plaintext:", pt)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
```

**출력 원본: `work/nonce_sense/cap/01_solve.txt`**

```text
2026-12-12T03:11:44Z
sig verifies: True | msg: ADAPT wire transfer #1001 to vendor 0x41
sig verifies: True | msg: ADAPT wire transfer #1002 to vendor 0x0b
sig verifies: True | msg: ADAPT firmware release v7.3 signed
sig verifies: True | msg: ADAPT config rotation 2026-12-12
sig verifies: True | msg: ADAPT audit log checkpoint 88213
sig verifies: True | msg: ADAPT key-custody attestation nonce 5
d = 0x6dbca290a9eab7061f00bca0042db9232c61275c9e6b6cf8950e87d7f5606616
d*G == pub: True
k bits: 128 0xf26fff4cc4fd394d4c10a4fe30cffddb
k bits: 128 0xa26b351e6c8042c56814a2bc786a6d2e
k bits: 128 0xd4c08880a5a4666d54760e7fbc051c6d
k bits: 128 0xc34bd8e2fe5213e529610ae0eed8f1e8
k bits: 127 0x6f28d015a2aa0b9d6c50afb6e9fb123e
k bits: 125 0x194f9545adba52ce4e385994ebac94b0
verify tag ok: True 533053b9a7c2f8e8 533053b9a7c2f8e8
plaintext: b'LISATHON{h1dd3n_number_problem_lattice_r3duc3d_the_biased_nonces_7c4a}'
```
