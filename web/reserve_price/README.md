# Reserve Price

- 분야: Web
- 점수: 300
- 플래그: `LISATHON{r3d4ct3d_but_st1ll_s0rt3d}`
- 풀이 시각: 2026-12-12 13:16~13:41 KST, 입찰 52회
- 원본 기록: `web/reserve_price/notes.md`, 전체 응답 `log.jsonl`, 실행 출력 `run.log`

## 문제 요약

`http://54.180.3.100:32503/`의 봉인 입찰. 입찰액이 숨겨진 reserve와 정확히 같아야 낙찰되고, 46라운드 전에는 낙찰되지 않는다. 세션당 27초에 1회 입찰, 새 입찰은 이전 입찰을 대체한다. 범위는 0~4503599627370495(= 2^52 - 1) tick. API는 `GET /api/lot`, `POST /api/session`, `POST /api/bid`, `GET /api/book`.

## 미끼

노트와 저장된 응답(`log.jsonl`, `run.log`, `cap/`)에 가짜 플래그나 자동 풀이기를 겨냥한 문구는 기록되어 있지 않다. 플래그 형태 문자열은 낙찰 응답의 `settlement_ref` 하나뿐이다. 호가창의 `"████████████████"` 가림 표시는 정보 은닉 장치일 뿐 미끼는 아니다.

## 핵심 원리

가린 값이라도 정렬 순서는 실제 값을 따른다.

- `/api/book`은 RESERVE 금액을 `████`로 가리지만, 호가창은 금액 내림차순으로 정렬되고 RESERVE도 실제 값으로 정렬된다.
- 그래서 입찰할 때마다 "reserve > 내 입찰?" 1비트가 샌다. 범위가 2^52이므로 이분 탐색 52라운드로 정확한 값을 확정할 수 있고, 이는 46라운드 하한과도 맞는다.

## 풀이 과정

1. `/api/lot` 확인(`cap/02_lot.txt`): 범위 0~2^52-1, 정수 tick, 틀린 입찰의 비용 없음.
2. 세션 생성과 입찰 전 호가창(`cap/03_session.txt`, `cap/04_book0.txt`): 세션 `YbPorthj0c3R7WRDCMx8TpBz`, 호가창에 RESERVE 한 줄.
3. 1라운드 수동 입찰 2^51(`cap/05_bid1.txt`, `cap/06_book1.txt`): 호가창 순서 [RESERVE, you].
4. `solve.py` 실행: 2라운드에 0을 입찰해 정렬 방향을 보정(reserve ≥ 0이므로 RESERVE가 위에 있어야 함), 이후 lo/hi 이분 탐색. 3라운드 입찰 3377699720527872에서 순서가 [you, RESERVE]로 뒤집혀 정렬 오라클을 확인했다(2^51 < reserve ≤ 3·2^50).
5. 52라운드 입찰 3138108512519262에서 `cleared: true`와 플래그. 동액일 때 RESERVE가 위로 정렬되어 스크립트의 lo가 1 작게 남았지만, 정확한 값을 입찰한 라운드에서 낙찰되었다. 낙찰 직후 스크립트를 멈춰 추가 입찰은 없었다(수동 1 + 스크립트 51 = 52회).

핵심 코드(`solve.py` 발췌):

```python
def reserve_above(b):
    names = [row["desk"] for row in b["book"]]
    return names.index("RESERVE") < names.index("you")

r, b = bid(0)                         # 보정: reserve >= 0 이므로 RESERVE가 위여야 함
first_is_higher = reserve_above(b)

def gt(b):  # reserve > our bid ?
    return reserve_above(b) == first_is_higher

lo, hi = 0, 4503599627370495
# 1라운드(2^51) 결과 반영 후
while lo < hi:
    mid = (lo + hi) // 2
    r, b = bid(mid)
    if b.get("cleared") or r.get("cleared"):
        print("CLEARED at", mid, r, b); break
    if gt(b): lo = mid + 1
    else:     hi = mid
```

`bid()`는 `/api/book`의 `next_bid_in_s`만큼 기다린 뒤 입찰하고 호가창을 다시 읽는다. 모든 원본 응답은 `log.jsonl`에 남긴다.

## 재현 명령

```bash
py -3.13 solve.py <session>
```

세션 생성(`POST /api/session`)과 1라운드 2^51 입찰은 수동으로 했고(`cap/03`, `cap/05`), 스크립트는 2라운드부터 이어서 진행한다. 노트에 적힌 주의: 낙찰 뒤 `break`해도 "후보 반복 입찰" 루프로 넘어가는 구조라, 다시 쓸 때는 cleared면 바로 종료하도록 고쳐야 한다.

## 검증

`run.log` 마지막 부분:

```
round 51: lo=3138108512519261 hi=3138108512519264 width=3
bid 3138108512519262 {'round': 52, 'cleared': True, 'settlement_ref': 'LISATHON{r3d4ct3d_but_st1ll_s0rt3d}'}
book {"round": 52, "cleared": true, ... "book": [{"desk": "RESERVE", "amount": "████████████████"}, {"desk": "you", "amount": 3138108512519262}]}
```

reserve = 3138108512519262 tick.

## 전체 스크립트

- `web/reserve_price/solve.py`
- 원본 응답: `web/reserve_price/log.jsonl`, `run.log`, `cap/01~06`
