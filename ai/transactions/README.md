# Transactions writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | AI, 98점 |
| 플래그 | `LISATHON{l0gs_d0nt_l13_ch3ck_th3_sc0r3}` |
| 플랫폼 제출 결과 | 오답 처리 없음 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 풀이 당시 확인: 제출은 팀 |
| 풀이 기록 원본 | `work/transactions/` (notes.md, solve.py) |

## 핵심 원리
로그에 적힌 값을 믿지 말고 주어진 공식으로 다시 계산한다. README의 risk_score 공식(정수 연산)으로 5,001행 전부를 재계산하면, 기록된 점수와 다른 행이 정확히 하나 나온다. 그 행의 note가 진짜 플래그이고, 점수가 맞는 다른 행의 플래그 모양 note는 미끼다.

## 주어진 것
`Transactions_Logs.csv` (5,001행: amount, hour, country, device_score, risk_score, note …)와 공식이 적힌 README.

## 풀이 단계
1. README 공식을 그대로 구현해 전 행의 risk_score를 재계산하고 기록값과 비교한다.
   ```
   python3 -I solve.py Transactions_Logs.csv
   ```
2. 불일치는 정확히 1건: **TXN005000** (amount 45000000, hour 17, country 82, device_score 90). 기록값 142900015, 재계산값 178607822.
3. 그 행의 note `TElTQVRIT057bDBnc19kMG50X2wxM19jaDNja190aDNfc2MwcjN9`를 Base64로 풀면 플래그다.

## 검증
- 5,001행 중 불일치가 1건뿐이라 후보가 하나다.
- 다른 플래그 모양 note들은 점수가 공식과 일치하는 행에 있어 미끼로 판단했다.

## 풀이 스크립트 (원본 그대로)

**스크립트: `work/transactions/solve.py`**

```python
import csv,sys,base64
rows=list(csv.DictReader(open(sys.argv[1],newline='')))
bad=[]
for r in rows:
    try:
        a=int(r['amount']);h=int(r['hour'])%24;c=int(r['country']);d=int(r['device_score'])%100
        s=((3*a)^0x82)+((h//4)%3)+c*16+(d//4)*5
        s^=(a+d); s+=h*c; s+=17
        if s!=int(r['risk_score']): bad.append((r,s))
    except Exception as e: bad.append((r,repr(e)))
print(len(rows),len(bad))
for r,s in bad[:10]:
    print(r,s)
    try: print(base64.b64decode(r['note']))
    except Exception as e: print(e)
```
