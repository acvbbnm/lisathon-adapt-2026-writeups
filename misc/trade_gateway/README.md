# Trade Gateway

- 분야: Networking / Scripting
- 점수: 133
- 플래그: `LISATHON{tr4d3_s3ss10n_synchr0n1z3d}`
- 풀이 시각: 2026-12-12 09:4x KST(노트 기록 그대로, 분 단위 미기록), 접속 1회
- 원본 기록: `misc/trade_gateway/notes.md`, 실행 로그 `misc/trade_gateway/run1.log`

## 문제 요약

`ctf.schlisa.org:32513`. TCP 한 연결에서 세 단계를 통과하면 감사 토큰을 준다. [Shuttle Control](shuttle_control.md)과 같은 구조이고 커밋 단어가 `LISA_COMMIT`이다.

1. F(N) mod 10^9를 1초 안에.
2. 2단계 안내를 서버가 보낸 뒤 1.4~1.6초 사이에 `LISA_COMMIT` 도착(서버 측정, 네트워크 지연 포함).
3. `sha256(nonce + 1단계 답)` 소문자 hex를 3초 안에.

## 핵심 원리

- 서버 측 경과 = (내 송신 + RTT/2) - (t2 - RTT/2) = 로컬 지연 + RTT. 그래서 2단계 안내 첫 바이트 수신 시각 t2에서 `1.5초 - RTT` 뒤에 보낸다. 단방향 지연을 양쪽(안내 도착, 응답 도착)에서 빼야 하므로 RTT 하나만큼 앞당기는 것이다.
- TCP는 메시지 경계가 없어 줄 단위 버퍼로 파싱한다. 2단계 안내는 `GO!`로 끝나고 개행이 늦게 올 수 있어 이것도 처리한다.

## 풀이 과정

1. `client.py` 작성: 소켓 하나로 3단계를 줄 단위 스트림으로 처리. `TCP_NODELAY`, `perf_counter`, 마지막 2 ms는 busy-wait.
2. 1단계: N = 26398 → 반복문으로 F(N) mod 1e9 = 914907199 (노트 기록: 30,000회, 수 ms), 1 ms 만에 전송.
3. 2단계: connect RTT 30.4 ms. t2 기준 로컬 지연 1469.6 ms에 송신 → 서버 측 약 1.50 s, 1회에 통과.
4. 3단계: `sha256(nonce + str(answer))`를 보내자 서버가 바로 감사 기록과 플래그를 출력했다.

핵심 코드(`client.py` 발췌):

```python
if stage == 2 and t2 is None:
    t2 = t  # first byte after stage-1 answer = start of stage-2 prompt
...
elif stage == 2 and text.rstrip().endswith("GO!"):
    target = t2 + TARGET - rtt + OFFSET
    while now() < target - 0.002:
        time.sleep(0.0005)
    while now() < target:
        pass
    send(WORD)
elif stage == 3:
    m = re.match(r"\s*Nonce\s*=\s*([0-9a-fA-F]{16})", text)
    if m:
        h = hashlib.sha256((m.group(1) + str(answer)).encode("ascii")).hexdigest()
        send(h)
```

## 재현 명령

```bash
py -3.13 client.py 32513 LISA_COMMIT
```

스크립트 사용법은 `client.py [port] [word] [offset_ms]`이고 기본값이 포트 32513, `LISA_COMMIT`, 보정 0 ms다. 실제 실행 때 넘긴 인자는 노트에 따로 적혀 있지 않다.

## 검증

`run1.log`:

```
[connect rtt 30.4 ms]
[   0.031] << N = 26398
[   0.032] >> 914907199
[   0.036] << [+] Stage 1 passed.
[   0.036] << GO!
[   1.506] >> LISA_COMMIT
  [local delay from t2 1469.6 ms, rtt 30.4]
[   1.510] << [+] Stage 2 passed.
[   1.510] << Nonce = 1ff857f598cc1290
[   1.510] >> 363796788a1dd870d60bc30bfc1769c1ee134572f100463452ab7d7ca6918675
[   1.514] << [+] Audit record unlocked.
[   1.514] << LISATHON{tr4d3_s3ss10n_synchr0n1z3d}
```

서버 출력에서 플래그 형태 문자열은 `[+] Audit record unlocked.` 바로 다음 줄의 1개뿐이었다.

## 전체 스크립트

- `misc/trade_gateway/client.py`
- 실행 로그: `misc/trade_gateway/run1.log`
