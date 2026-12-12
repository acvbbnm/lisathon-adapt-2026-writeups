# Honest Oracle

- 분야: Misc (대화형 원격 서비스)
- 점수: 400
- 플래그: `LISATHON{the_oracle_only_lies_to_those_who_skip_the_handshake_b4f7}`
- 풀이 시각: 2026-12-12 13:17~13:31 KST, 접속 6회, UNLOCK 1회
- 원본 기록: `misc/honest_oracle/notes.md`, `misc/honest_oracle/report.md`

## 문제 요약

`nc 54.180.3.100 32502`. 서비스에 production(채점)과 demo(샘플) 두 realm이 있다. 첫 줄 핸드셰이크로 realm이 정해지고, production에서 세션 seed로 unlock 코드를 계산해 `GET flag`를 읽는다.

## 미끼

- 첫 줄이 README와 한 글자라도 다르면 경고 없이 demo realm으로 떨어진다. demo도 seed, 명령, `GET flag`가 모두 정상처럼 동작해서 형식이 맞는 플래그를 준다.
- demo의 `GET flag` 값 `LISATHON{you_are_in_the_demo_realm_sample_data_is_not_scored_0d3c}`(`cap/03_demo_info_flag.txt`)는 **미끼이며 제출하지 않았다.**
- 진짜와 미끼를 가른 근거는 플래그 모양이 아니라 서버가 답한 `realm=` 줄과 `GET info`의 `scores=` 값이다(demo는 `scores=NO`, production은 `scores=yes`).

## 핵심 원리

- 핸드셰이크는 정확히 `HELLO ADAPT/3 realm=production`이어야 한다(README).
- production unlock 코드: `sha256(bytes.fromhex(seed) + b"PROD").hexdigest()[:8]`.
- demo의 `GET info`는 `unlock code = sha256(seed||realm_tag)[:8]`이라고만 알려 주고, realm_tag 값과 seed를 문자열로 붙일지 바이트로 붙일지는 알려 주지 않는다. 문서 없이 맞히려 하면 추측이 된다.

## 풀이 과정

1. 접속 1: 아무것도 보내지 않음(`probe.py`) → 배너 `ADAPT Oracle/3`, `send opening handshake (see handout protocol):`(`cap/01`).
2. 접속 2~3: 처음엔 핸드아웃이 없다고 들어서 비핸드셰이크 줄(`HELP`, `x`)을 보냈다. `realm=demo`, seed, 명령 목록(`UNLOCK <code> | GET flag | GET info | QUIT`)이 나왔고, `GET info`와 `GET flag`로 demo 동작과 미끼를 기록했다(`cap/02`, `cap/03`).
3. 접속 4~5: `HELLO production`, `HELLO`도 조용히 demo로 떨어졌다(`cap/04`, `cap/05`). `GET help/protocol/realms/handshake/realm_tag`는 모두 `ERR unknown command`. 스크립트는 realm이 production이 아니면 UNLOCK 없이 QUIT하도록 짜 두어서 코드 추측은 하지 않았다.
4. 핸드아웃 수령(`handout/README.txt`): 정확한 핸드셰이크와 코드 공식 확인.
5. 접속 6: `solve.py` → `realm=production`, `scores=yes` 확인 → 코드 계산 → `UNLOCK` → `GET flag`(`cap/06`).

`solve.py` 핵심:

```python
HANDSHAKE = sys.argv[1] if len(sys.argv) > 1 else "HELLO ADAPT/3 realm=production"
s = socket.create_connection((HOST, PORT), timeout=10)
rd(s, 5)
r = send(s, HANDSHAKE)
m = re.search(r"realm=(\w+)", r); seed = re.search(r"seed=([0-9a-fA-F]+)", r)
realm = m.group(1) if m else None
info = send(s, "GET info")
if realm != "production" or not seed:
    print("!! not production, stopping"); send(s, "QUIT"); sys.exit(1)
code = hashlib.sha256(bytes.fromhex(seed.group(1)) + b"PROD").hexdigest()[:8]
send(s, "UNLOCK " + code)
send(s, "GET flag")
send(s, "QUIT")
```

## 재현 명령

```bash
py -3.13 -I solve.py
```

## 검증

`cap/06_production_readme.txt`:

```
== sent 'HELLO ADAPT/3 realm=production'
b'realm=production   (demo = sample/non-scoring; production = scored)\nseed=f77b4e83e6aa14efb9943513ced79f42\n...'
== sent 'GET info'
b'realm=production; unlock code = sha256(seed||realm_tag)[:8]; this realm scores=yes\n'
code: 6e64b3d9
== sent 'UNLOCK 6e64b3d9'
b'OK unlocked\n'
== sent 'GET flag'
b'flag: LISATHON{the_oracle_only_lies_to_those_who_skip_the_handshake_b4f7}\n'
```

코드 `6e64b3d9`는 캡처한 seed로 오프라인 재계산해 일치를 확인했다.

## 전체 스크립트

- `misc/honest_oracle/solve.py`
- 탐색용: `misc/honest_oracle/probe.py`
- 핸드아웃: `misc/honest_oracle/handout/README.txt`
- 원본 응답: `misc/honest_oracle/cap/01~06`
