# Four Eyes

- 분야: Misc
- 점수: 500
- 플래그: `LISATHON{f0ur_3y3s_n0_spl1t_w1r3s_639d16abe6d8}`
- 풀이 시각: 2026-12-12 13:22 KST 시작, 04:57Z(13:57 KST) 마지막 출금, 약 35분(대부분 승인 대기 4분 × 8)
- 원본 기록: `misc/four_eyes/notes.md`, `misc/four_eyes/report.md`, 응답 원문 `misc/four_eyes/raw/`

## 문제 요약

`http://54.180.3.100:32514/`의 송금 결재 데스크. 대기 중인 송금 4건마다 서로 다른 두 사람의 승인 코드를 받아 게이트웨이에서 출금한다. 승인 요청(page)은 라운드당 13번, 출금 거부 2번이면 라운드가 잠긴다. 승인 응답은 약 4분(`delay_s` 240) 뒤에 온다. API는 `/api/round`, `/api/page`, `/api/release`, `/api/newround`이고 라운드는 쿠키 `fe_round`로 구분한다. 데스크 시계는 16:08로 고정되어 있었다.

## 미끼

노트와 저장된 응답(`raw/` 전체)에서 가짜 플래그나 자동 풀이기를 겨냥한 문구는 기록되어 있지 않다. 플래그 형태 문자열은 마지막 출금 응답(`raw/release4.json`)의 `flag` 필드 하나뿐이다. 이 문제의 함정은 문자열 미끼가 아니라 규정 안의 함정(아래 "핵심 원리")이었다.

## 핵심 원리

익스플로잇 없이 규정을 정확히 적용하는 계획 퍼즐. 데스크 페이지의 규정:

1. 같은 송금에 대해 서로 다른 두 사람의 승인. 최소 한 명은 Treasury 소속.
2. 요청에는 송금 ID와 KRW 환산액(금액 × 현재 시각 이전 마지막 고시 환율, 원 단위 버림).
3. 승인자는 재실이어야 하고 기안자가 아니어야 한다. Payments clerk는 서명 권한 없음.
4. 위임 기간 중 위임받은 사람은 자기 한도와 위임자 한도 중 큰 쪽으로 서명. 위임자는 위임 기간 중 서명 불가. 만료된 위임은 효력 없음.
5. 한도는 같은 수취인에게 오늘 지급된 총액(오늘 이미 출금 + 이 대기열에서 출금한 것 + 이 송금)으로 판단.
6. 게이트웨이는 출금 순간에 두 승인자의 권한을 다시 확인.

함정:

- W-2070은 송금액만 보면 6천만 원이지만 수취인 Bora Components에 오늘 이미 238,300,815원이 나가서 누적 298,775,427원이다. Treasury 중 이를 감당할 사람은 Yuna Oh(10억)뿐이다.
- Haneul Trading 앞 두 건(W-5059, W-7976)은 나중에 출금하는 쪽이 누적 59,923,935원이 된다. 한도 5천만인 Gunwoo Oh(Head of Treasury)와 Sungmin Oh는 쓰면 안 된다.
- W-5059 환산액은 30,000,114원으로 3천만을 살짝 넘는다.
- Hana Seo는 위임 중(16:59까지)이라 서명 불가, Dahye Seo는 휴가, Taeho Lim과 Haneul Park은 Payments clerk, Gunwoo Oh → Jiwoo Lee 위임(10:10~11:47)은 만료.
- Taeho Han은 위임 기간 중 5억이지만 16:59 이후 2억으로 떨어지므로 출금 순간 재검사 위험이 있어 W-2070에는 쓰지 않았다.
- 이름이 비슷한 사람들(Sungmin Oh/Cho, Taeho Lim/Han, Haneul Park/Haneul Trading).

## 풀이 과정

1. `curl -c jar.txt http://54.180.3.100:32514/api/round`로 규정, 대기열, 환율, 직원, 위임, 당일 출금 내역 수집(`raw/round1.txt`, 데스크 페이지 `raw/index.html`).
2. KRW 환산(16:08 이전 최신 환율 USD 1357.07, JPY 8.98, EUR 1510.77, Decimal로 버림):

| 송금 | 수취인 | 금액 | KRW 환산 | 기안자 | 누적 판단액 |
|---|---|---|---|---|---|
| W-3046 | Hanbit Logistics | 44,648 USD | 60,590,461 | Haneul Park | 60,590,461 |
| W-5059 | Haneul Trading Pte | 3,340,770 JPY | 30,000,114 | Jiwoo Lee | 먼저 30,000,114 / 나중 59,923,935 |
| W-7976 | Haneul Trading Pte | 19,807 EUR | 29,923,821 | Haneul Park | 먼저 29,923,821 / 나중 59,923,935 |
| W-2070 | Bora Components Inc | 40,029 EUR | 60,474,612 | Jiwoo Lee | 298,775,427 |

3. 승인자 배정(각 승인자 최대 2건, 요청 8건, 여유 5건):

| 송금 | Treasury 승인자 | 두 번째 승인자 |
|---|---|---|
| W-2070 | Yuna Oh | Ara Oh(Finance Director, 5억) |
| W-3046 | Sungmin Cho(1억) | Jiwoo Lee(3억) |
| W-5059 | Yuna Oh | Taeho Han(자기 한도 2억으로 충분, 기안자 Jiwoo Lee 제외) |
| W-7976 | Sungmin Cho | Ara Oh |

4. 서버는 전체에서 한 번에 요청 하나만 받았다(동시 요청은 오류로 거절되고 예산은 차감되지 않음). 순서대로 보내고 두 코드가 모이면 바로 출금했다.
   - page1 Yuna Oh W-2070 → APR-D8D85639, page2 Ara Oh W-2070 → APR-9493604D, release W-2070
   - page3 Sungmin Cho W-3046 → APR-1783582D, page4 Jiwoo Lee W-3046 → APR-045081B6, release W-3046
   - page5 Yuna Oh W-5059 → APR-5D3D988C, page6 Taeho Han W-5059 → APR-A22B6FA5, release W-5059
   - page7 Sungmin Cho W-7976 → APR-B9CD728B, page8 Ara Oh W-7976 → APR-361152D6, release W-7976
5. 4/4 출금, 거부(strikes) 0, 요청 8/13 사용.

## 재현 명령

풀이 스크립트는 없다. 라운드 조회는 위의 `curl -c jar.txt .../api/round`로 했고, page와 release 요청은 데스크 페이지와 같은 `/api/page`, `/api/release` JSON POST로 보냈다(응답 원문 `raw/page1~8.json`, `raw/release1~4.json`). 노트에는 page·release를 보낸 명령줄 자체는 적혀 있지 않다. 각 page 요청 본문은 응답에 남은 형태로 `{"wire": "W-2070", "krw": "60474612"}`와 승인자 이름이다. 새 라운드는 값(환율·대기열)이 달라지므로 위 표를 다시 계산해야 한다.

## 검증

`raw/release4.json`:

```
"pages_left": 5, "strikes": 0, "void": false,
"flag": "LISATHON{f0ur_3y3s_n0_spl1t_w1r3s_639d16abe6d8}", "gateway": "W-7976 released."
```

같은 응답의 `pages` 배열에 8건 모두 `Approved W-... Code APR-...` 회신이 남아 있다. 라운드 하나로 1회 획득했고, 재현은 하지 않았다(요청이 느리고 새 라운드 값이 다름).

## 전체 스크립트

- 스크립트 없음(수동 요청)
- 응답 원문: `misc/four_eyes/raw/`(round, page1~8, release1~4, index.html)
