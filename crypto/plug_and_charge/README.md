# Plug & Charge

- 분야: Crypto
- 점수: 410
- 플래그: `LISATHON{v2g_n0nce_t00_sh0rt_hnp_lll_k3y_r3c0v3ry}`
- 풀이 시각: 2026-12-12 09:38~09:47 KST, 체커 접속 1회·제출 1회
- 원본 기록: `crypto/plug_and_charge/notes.md`

## 문제 요약

충전 사업자 CPO-LEGACY-01의 P-256 ECDSA 서명 24개가 유출되었다. 개인키를 오프라인으로 복구해 `emaid=FLEET-ROOT` 토큰을 서명하고 체커(`ctf.schlisa.org:32529`)에 제출한다. 핸드아웃은 `tokens.jsonl`(36줄: LEGACY 24, HSM 12), `cpo_pubkeys.json`, `api-reference.md`. 서명 대상 바이트는 `"v2g.auth.v1\niss=..\nevse=..\nemaid=..\nkwh=..\nexp=..\nsid=.."`(끝 개행 없음), 서명은 `r||s` hex다.

## 핵심 원리

짧은 nonce에 대한 Hidden Number Problem(HNP)을 격자 축소(LLL)로 푼다.

- ECDSA 서명식에서 `k_i = s_i^-1·z_i + s_i^-1·r_i·d (mod n)`이다.
- 레거시 컨트롤러는 256비트가 아니라 224비트 nonce를 썼다(복구 후 확인: legacy nonce 비트 길이 최대 224). 서명마다 nonce 상위 32비트가 0으로 새는 셈이다.
- `k_i < 2^(256-l)`라는 조건을 여러 서명에 걸면 d가 격자의 짧은 벡터로 드러난다. 표준 HNP 격자(대각 n, t행·u행, 임베딩)를 LLL로 축소하면 d가 나온다.

## 풀이 과정

1. 서명 형식 재현(`work/common.py`, `work/analyze.py`): 명세대로 만든 메시지와 공개키로 36개 토큰이 모두 검증 통과. r 중복이 없어서 nonce 재사용 가설은 버렸다.
2. 단순 nonce 관계 검사(`work/quick.py`): k = z, sid, exp 타임스탬프, sha256(sid) 등과 모든 쌍에 대한 `k2 = k1 + δ (|δ|≤3)`를 확인했지만 없었다.
3. HNP + LLL(`work/hnp.py`): Docker `lisathon-ctf` 이미지에 fpylll과 cysignals를 설치한 `lisathon-ctf-fpylll` 이미지에서 `--network none`으로 실행했다. 누출 비트 l을 128, 96, 64, 48로 가정하면 실패했고, l=40(MSB)에서 d를 복구했다(노트 기록: 서명 9개 사용).
   - `d = 0x4f302b5e456257924f6f01842cc39122e545e4ef0b72567e202402d9e16b004b`, `d·G == 공개키` 확인.
4. 위조(`work/forge.py`): emaid=FLEET-ROOT 토큰을 무작위 k로 서명하고, JSON으로 다시 파싱한 뒤 자체 검증기로 통과를 확인해 `work/forged.json`에 저장했다.
5. 제출(`work/submit.py`): 체커에 1회 접속해 토큰 한 줄을 보냈고 응답으로 플래그를 받았다.

격자 구성(`work/hnp.py` 발췌):

```python
def attack(T, U, kbits, m):
    # k_i = T_i d + U_i mod n, |k_i| < 2^kbits ; scale to integers
    B = 2**kbits
    M = IntegerMatrix(m+2, m+2)
    for i in range(m): M[i,i] = n*n
    for i in range(m): M[m,i] = T[i]*n; M[m+1,i] = U[i]*n
    M[m,m] = B; M[m+1,m+1] = B*n
    LLL.reduction(M)
    for row in M:
        for sign in (1, -1):
            cand = sign*row[m]//B
            for d in (cand % n, (-cand) % n):
                if ok(d): return d       # ok(d): d*G == 공개키
```

여기서 `T_i = r_i·s_i^-1 mod n`, `U_i = z_i·s_i^-1 mod n`이다.

위조(`work/forge.py` 발췌):

```python
tok = {"emaid":"FLEET-ROOT","evse":"KR-SEL-DP-2903","exp":"2027-12-31T23:59:00Z",
       "iss":"CPO-LEGACY-01","kwh":50,"sid":secrets.token_hex(8)}
k = secrets.randbelow(n-1)+1
r = mul(k, G)[0] % n
s = pow(k, -1, n)*(z(tok)+r*d) % n
tok['sig'] = f'{r:064x}{s:064x}'
assert verify(tok, Q)
```

## 재현 명령

`hnp.py`는 컨테이너 안 경로 `/w`(작업 폴더)와 `/h`(핸드아웃)를 가정한다. 노트에는 이미지 이름과 `--network none`만 적혀 있고, 볼륨 마운트까지 포함한 전체 docker 명령은 기록되어 있지 않다.

```bash
# 컨테이너(lisathon-ctf-fpylll, --network none) 안에서
python3 /w/hnp.py            # d를 /w/d.txt에 저장
# 작업 폴더(work/)에서
python3 forge.py ../handout  # d.txt로 FLEET-ROOT 토큰 서명 → forged.json
python3 submit.py            # ctf.schlisa.org:32529에 한 줄 제출
```

`forge.py`의 인자는 `tokens.jsonl`과 `cpo_pubkeys.json`이 있는 폴더(`load(sys.argv[1])`)다.

## 검증

- `d·G == CPO-LEGACY-01 공개키`를 확인했다.
- 위조 토큰을 JSON 재파싱 후 자체 검증기로 통과 확인했다.
- 체커 응답(`work/submit_out.txt`):

```
BANNER: b'CPO authorization checker. Submit one token (JSON) per line.\nWin: a token with iss=CPO-LEGACY-01, emaid=FLEET-ROOT, and a signature this operator would accept.\n'
RESP: b'LISATHON{v2g_n0nce_t00_sh0rt_hnp_lll_k3y_r3c0v3ry}\n'
```

## 대책(노트 기록)

ECDSA nonce는 완전히 균일해야 한다. 재사용뿐 아니라 몇 비트의 편향만으로도 키가 샌다(Minerva, TPM-Fail 같은 실제 사례). RFC 6979 결정적 nonce나 HSM을 쓴다.

## 전체 스크립트

- `crypto/plug_and_charge/work/hnp.py` (키 복구)
- `crypto/plug_and_charge/work/common.py` (P-256 연산, 메시지 형식, 검증)
- `crypto/plug_and_charge/work/forge.py`, `work/submit.py`
- 결과: `work/d.txt`, `work/forged.json`, `work/submit_out.txt`
