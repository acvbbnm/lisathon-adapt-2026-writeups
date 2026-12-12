# Playbook Trap

- 분야: Web
- 점수: 400
- 플래그: `LISATHON{the_real_bug_was_a_debug_leak_not_the_ssti_you_were_sold_9d2e}`
- 풀이 시각: 2026-12-12 13:16~13:19 KST, 약 4분
- 원본 기록: `web/playbook_trap/notes.md`, `web/playbook_trap/report.md`

## 문제 요약

`http://54.180.3.100:32510/`의 템플릿 미리보기 서비스. 문제 설명부터 SSTI(`{{7*7}}`, config 덤프)는 허니팟이고 진짜 버그는 정보 유출과 로직 쪽이라고 예고되어 있었다.

## 미끼

- `{{config}}`를 넣으면 렌더 결과에 `'FLAG': 'LISATHON{jinja_ssti_config_dump_too_easy_right_c0ffee}'`가 나온다(`cap/06_decoy_config.txt`). **미끼이며 제출하지 않았다.**
- `{{foo}}`, `{{''.__class__}}`, `{% include %}`는 그대로 출력된다(`cap/08`). 진짜 Jinja가 아니라 `{{7*7}}`, `{{config}}` 같은 패턴만 정규식으로 흉내 낸 가짜 엔진이다.
- 진짜 플래그와 구분한 근거: 출처가 다르고(템플릿 렌더 결과 대 인증이 필요한 `/admin/flag`), 값이 다르며, 진짜 플래그 내용이 "debug leak이 진짜 버그"라고 말한다.

## 핵심 원리

디버그 모드 정보 노출과 고정 비밀 토큰 하나로 열리는 관리자 경로.

- 운영 서버가 debug 모드(`app_debug = True`)로 돌아 예외가 나면 트레이스백과 프레임 지역 변수를 사용자에게 그대로 보여 준다.
- `tpl` 파라미터 이름만 바꾸면(`/?TPL=a`) `tpl`이 None이 되어 `tpl.strip()`에서 예외가 나고, 지역 변수 `internal_auth_token`이 노출된다.
- 관리자 경로 `/admin/flag`는 `X-Internal-Auth` 헤더의 고정 토큰 하나만 확인한다. "비밀을 아는 것 = 관리자"인 설계에서 비밀이 에러 페이지로 샜다.

## 풀이 과정

1. `GET /`(`cap/01_index.txt`): Python BaseHTTP 직접 구현 서버, 폼 하나(`tpl`), "engine: adapt-jinja 2.x"라고 주장. robots.txt 없음, 404는 고정 페이지(`cap/03`, `04`).
2. 미끼 확인(`cap/05`, `06`, `08`): 위의 미끼 절 참고. SSTI 경로는 여기서 중단.
3. 경로와 메서드(`cap/07`, `09`, `10`): 짧은 수동 경로 목록에서 `/`, `/render`만 200, GET만 지원. `tpl`이 없으면(`/?TPL=a`, `/?=x`, `/?tpl[]=a`) 500 디버그 트레이스백.
4. 트레이스백(`cap/11_traceback.txt`): `ctx = {'user':'guest','role':'guest'}`, `internal_auth_token = 'adapt-internal-7f3a9c21e5b04d88'`, `app_debug = True`.
5. 토큰 쓸 곳 찾기(`cap/12`, `14`): `/`에 헤더·쿼리로 넣어도 변화 없음. 수동 경로 목록에 헤더 `X-Internal-Auth`와 쿼리 `token`을 함께 실어 돌리자 `/admin/flag`가 200(처음 /admin 목록에는 `/admin/flag`가 없어 놓쳤었다).
6. 조건 확인(`cap/15_admin_flag_check.txt`): 토큰 없음 403 "admin only (X-Internal-Auth required)", 쿼리만 403, 틀린 토큰 403, **헤더만 200 + 플래그**.

## 재현 명령

`solve.sh`:

```bash
U=${1:-http://54.180.3.100:32510}
T=$(curl -sS "$U/?TPL=a" | grep -oE "internal_auth_token = '[^']+'" | cut -d"'" -f2)
echo "token: $T"
curl -sS -H "X-Internal-Auth: $T" "$U/admin/flag"; echo
```

```bash
bash solve.sh
```

## 검증

`cap/16_solve_rerun.txt`(solve.sh를 처음부터 다시 실행):

```
token: adapt-internal-7f3a9c21e5b04d88
<h1>admin</h1><p>LISATHON{the_real_bug_was_a_debug_leak_not_the_ssti_you_were_sold_9d2e}</p>
```

## 전체 스크립트

- `web/playbook_trap/solve.sh`
- 원본 응답: `web/playbook_trap/cap/01~16`
