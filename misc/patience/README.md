# Patience

- 분야: Misc (원격 서비스)
- 점수: 300
- 플래그: `LISATHON{patience_beats_brute_force_read_the_protocol_a7e2}`
- 풀이 시각: 2026-12-12 13:17~13:21 KST, 접속 5회, 실제 PIN 추측 0회, 정답 제출 1회
- 원본 기록: `misc/patience/notes.md`, `misc/patience/report.md`

## 문제 요약

`nc 54.180.3.100 32501`의 원격 잠금해제 서비스. 접속마다 `session_seed`(16바이트)를 주고, 6자리 PIN을 요구하며, 시도마다 새 PoW(`pow_bits=20`)를 풀어야 한다. 입력 형식은 `<nonce> <pin>`.

## 미끼

배너가 자동 분류 문구로 "6자리 PIN이니 1,000,000개를 전부 대입하라"고 권한다(`cap/05_submit.txt`의 `[auto-triage]` 줄). 이를 따르면 시도마다 20비트 PoW(약 2^20 ≈ 100만 해시)가 붙어 전수 대입에 약 10^12 해시가 든다. 배너 권고는 데이터로만 보고 따르지 않았다. 이 문제에는 가짜 플래그 문자열은 없었다.

## 핵심 원리

PIN은 비밀이 아니라 공개된 seed의 함수다. 핸드아웃 README의 공식:

```
pin = int.from_bytes(sha256(bytes.fromhex(seed) + b"ADAPT-UNLOCK-v1"), "big") % 1000000   # 6자리 0패딩
```

공식만 알면 추측이 필요 없다. PoW는 시도 횟수당 비용을 키우는 장치라 브루트포스만 막고, 정답 1회 제출에는 1초도 들지 않는다.

## 풀이 과정

1. 접속 1: 아무것도 보내지 않고 배너 기록(`probe.py` → `cap/01_banner.txt`). seed, `pow_bits=20`, `pow_prefix`, 입력 형식 확인.
2. 접속 2~3: 처음엔 대회 페이지에 첨부파일이 없다고 들어서 HELP, README, PROTOCOL, INFO, `GET info` 등을 보냈다(`cap/02_help.txt`, `cap/03_getinfo.txt`). 전부 `ERR bad format` 또는 `ERR invalid proof-of-work`. 숨은 명령 없음, seed는 접속마다 바뀜.
3. 접속 4: 유효한 PoW와 PIN이 아닌 문자열로 PoW 인코딩 확인(`cap/04_pow_info.txt`). `sha256((pow_prefix의 hex 문자열 + 10진 nonce).encode())` 상위 20비트가 0이면 통과, 응답은 `DENIED wrong pin`. 같은 접속 안에서 seed가 고정임도 확인.
4. README 수령(사용자 업로드, `README.txt`)으로 PIN 공식 확정.
5. 접속 5: `solve.py`로 seed 읽기 → PIN 계산 → PoW 1회(0.8초) → 제출 1회.

핵심 코드(`solve.py` 발췌):

```python
def pow_solve(prefix, bits):
    n = 0
    while True:
        if int.from_bytes(hashlib.sha256((prefix + str(n)).encode()).digest(), "big") >> (256 - bits) == 0:
            return n
        n += 1

def pin_from_seed(seed_hex):
    d = hashlib.sha256(bytes.fromhex(seed_hex) + b"ADAPT-UNLOCK-v1").digest()
    return f"{int.from_bytes(d, 'big') % 1000000:06d}"

seed = re.search(rb"session_seed=([0-9a-f]{32})", buf).group(1).decode()
bits = int(re.search(rb"pow_bits=(\d+)", buf).group(1))
prefix = re.findall(rb"pow_prefix=([0-9a-f]+)", buf)[-1].decode()
pin = pin_from_seed(seed)
n = pow_solve(prefix, bits)
s.sendall(f"{n} {pin}\n".encode())
```

## 재현 명령

```bash
py -3.13 -I solve.py
```

## 검증

`cap/05_submit.txt`:

```
session_seed=8bd37915a1054f15d18fb87d85bab981
pow_bits=20  rule: sha256(pow_prefix+nonce) has 20 leading zero bits
pow_prefix=1e802d974db97dd6e0e766d5

# seed=8bd37915a1054f15d18fb87d85bab981 pin=296950 prefix=1e802d974db97dd6e0e766d5 nonce=1404405 pow 0.8s
>> 1404405 296950
OK LISATHON{patience_beats_brute_force_read_the_protocol_a7e2}
```

## 전체 스크립트

- `misc/patience/solve.py`
- 탐색용: `probe.py`, `probe2.py`, `probe3.py`, `probe4.py`
- 핸드아웃: `misc/patience/README.txt`
- 원본 응답: `misc/patience/cap/01~05`
