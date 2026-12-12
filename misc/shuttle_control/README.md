# Shuttle Control — Dispatch Protocol

- 분야: Networking / Misc
- 점수: 64
- 플래그: `LISATHON{shuttle_dispatch_11221a56fb1b34cc}`
- 풀이 시각: 2026-12-12 09:40~09:44 KST, 접속 1회
- 원본 기록: `misc/shuttle_control/notes.md`

## 문제 요약

TCP 한 연결 안에서 세 단계를 통과하면 운행 감사 토큰을 준다. `nc ctf.schlisa.org 32527`, 2단계 커밋 단어는 `LISA_DISPATCH`.

1. 피보나치 F(N) mod 10^9를 1초 안에 보낸다.
2. 서버가 안내를 보내기 시작한 뒤 1.4~1.6초 사이에 `LISA_DISPATCH`가 도착해야 한다. 시간은 서버가 재고 네트워크 지연도 포함한다.
3. `sha256(nonce + 1단계 답)`을 소문자 hex로 3초 안에 보낸다.

## 핵심 원리

- 1단계: N이 1만대라 fast doubling(`F(2k) = F(k)(2F(k+1) - F(k))`, `F(2k+1) = F(k)^2 + F(k+1)^2`)으로 즉시 계산한다.
- 2단계: 서버 기준 시각 맞추기. 서버 측 경과 시간 = (내 송신 - t0) + RTT 정도다(안내가 나에게 오는 단방향 지연 + 내 응답이 서버로 가는 단방향 지연). 그래서 2단계 안내의 첫 바이트를 받은 시각 t0에서 `1.5초 - RTT` 뒤에 보낸다. RTT는 TCP connect 시간으로 추정했다.
- TCP는 메시지 경계가 없으므로 버퍼에 쌓아 정규식으로 `N = ...`, `Nonce = ...`를 찾는다.

## 풀이 과정

1. `client.py` 작성: 소켓 하나, `TCP_NODELAY`, `perf_counter`로 시각 측정, 송신 직전은 busy-wait.
2. 실행 1회로 3단계 모두 통과(`cap/01_run.txt`).
   - 1단계: N=13257, F(N) mod 1e9 = 288611362, 0.2 ms 만에 응답.
   - 2단계: 답 보낸 뒤 3.7 ms에 안내 수신(t0). connect RTT 30.5 ms를 빼고 t0+1469.5 ms에 송신 → 통과.
   - 3단계: `sha256("b2d2a546079b9425" + "288611362")` 제출 → 통과.

핵심 코드(`client.py` 발췌):

```python
def fib_mod(n, m=MOD):
    def fd(k):
        if k == 0:
            return (0, 1)
        a, b = fd(k >> 1)
        c = (a * ((2 * b - a) % m)) % m
        d = (a * a + b * b) % m
        return (d, (c + d) % m) if k & 1 else (c, d)
    return fd(n)[0]

# Stage 2: t0 = 답 이후 첫 수신 바이트 시각
t_send = t0 + a.target - off          # target 1.5 s, off = connect RTT
while time.perf_counter() < t_send - 0.02 and not c.closed:
    c.pump(t_send - 0.02 - time.perf_counter())
while time.perf_counter() < t_send:
    pass
c.send(a.word)

# Stage 3
h = hashlib.sha256((nonce + str(ans)).encode()).hexdigest()
```

## 재현 명령

```bash
py -3.13 client.py ctf.schlisa.org 32527 LISA_DISPATCH
```

## 검증

실행 로그(`cap/01_run.txt`) 발췌:

```
connect RTT = 30.5 ms, send offset = 30.5 ms
[  0.0002] >> '288611362'
t0 = 0.0039 (after answer 3.7 ms)
[  1.4733] >> 'LISA_DISPATCH'
sent 1469.5 ms after t0; GO! seen: True
[  1.4771] >> '68c5b852e025d3e849087e12897c9361a3474f5ed1f4989449e58dbe4c5672bd'
[  1.4815] << '[+] 운행 감사 기록의 접근이 허용되었습니다.\nLISATHON{shuttle_dispatch_11221a56fb1b34cc}\n'
```

성공 메시지 바로 다음 줄의 플래그 하나만 나왔다. 서버가 잰 시각은 통과 메시지에 나오지 않는다.

## 전체 스크립트

- `misc/shuttle_control/client.py`
- 실행 로그: `misc/shuttle_control/cap/01_run.txt`
- 같은 프로토콜의 다른 문제: [Trade Gateway](trade_gateway.md)
