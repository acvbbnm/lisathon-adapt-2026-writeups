# Fraud Operations Console writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | fin (round 1, 팀 셸), 160점 |
| 플래그 | `LISATHON{fraud_rule_bypassed}` |
| 플랫폼 제출 결과 | 팀 셸의 `./submit`이 "confirmed" 메시지와 함께 플래그를 출력 (10:24 KST, 첫 제출) |
| 풀이 기록 원본 | `work/fraud_console/` (notes.md, scripts/fc1.py, fc2.py) |

## 핵심 원리
로그 트리아지와 규칙 추론. 사기 탐지 규칙은 어디에도 적혀 있지 않다. 엔진이 내린 판정(APPROVE/BLOCK) 자체에서 규칙을 되살린 뒤, 그 규칙과 어긋나는 판정 하나를 찾는다.

## 주어진 것
브라우저 팀 셸 (`~`에 `README.txt`, `monitor`, `submit`). `./monitor`로 거래 피드를 보고 `./submit TX…`로 신고한다. 오답은 쿨다운이 걸린다. 클라우드 스레드는 셸에 접속할 수 없어서, 팀원이 블록을 붙여 넣고 출력을 돌려주는 방식으로 진행했다(왕복 3회, 약 7분).

## 풀이 단계
1. **핸드아웃 확인** (붙여넣기 블록 1, `scripts/fc1.py`): README는 인수인계 메모일 뿐 규칙이 없다. `monitor`는 `tail -F /var/log/fraudops/transactions.log`를 감싼 bash 스크립트, `submit`은 TX id를 유닉스 소켓 `/run/fraudops/submit.sock`으로 보낸다.
   - 피드 형식: `[HH:MM:SS] TX=18001 USER=C2000 AMOUNT=670,000 RISK=27 APPROVE|BLOCK`
2. **피드 수집과 규칙 맞춤** (블록 2, `scripts/fc2.py`):
   ```
   timeout 4 ./monitor > /tmp/fc_feed.txt
   ```
   788행(APPROVE 717, BLOCK 71; TX 18001~18788, 형식 오류나 id 빈틈 없음).
   - RISK 규칙: BLOCK은 전부 RISK ≥ 70, APPROVE의 최고 RISK는 65. RISK만으로는 불일치 0건이라, 빠져나간 거래는 RISK 규칙을 어기지 않는다.
   - AMOUNT: 승인된 금액은 4,480,000(TX18293) 이하인데 **TX18404만 8,900,000, RISK=07, APPROVE**. 5,100,000 이상의 다른 행은 전부 BLOCK이다.
   - 추론(셸 어디에도 명시되지 않음): 고액(약 5M 이상)은 차단되거나 높은 RISK를 받아야 하는데 TX18404는 RISK 07로 승인됐다. 후보는 정확히 하나.
   - 검토한 미끼: RISK 63~65의 승인 11건(기준 바로 아래, 정상), 반복 사용자 34명(속도/누적 패턴 없음).
3. **제출**: `cd ~; ./submit TX18404` → `[+] TX18404 confirmed: it bypassed the fraud rule.` 뒤에 플래그.

## 검증
`./submit`이 직접 확인 메시지와 플래그를 출력했다. 첫 제출이라 쿨다운은 없었다. TX id는 팀이나 셸 인스턴스마다 다를 수 있고 방법은 같다.

## 배운 점
자동 2규칙 맞춤은 RISK가 두 부류를 완벽히 가르기 때문에 불일치 0건을 보고했다. 답은 불일치 목록이 아니라 "APPROVE 중 최고 금액" 목록에서 나왔다. 필드마다 부류별 극값을 항상 출력한다.

## 풀이 스크립트 (원본 그대로, 팀 셸에 붙여 넣은 분석 코드)

**스크립트: `work/fraud_console/scripts/fc2.py`**

```python
import re,sys,collections
L=[l.strip() for l in open(sys.argv[1],errors='replace') if l.strip()]
rx=re.compile(r'^\[(\d\d):(\d\d):(\d\d)\] TX=(\d+) USER=(C\d+) AMOUNT=(\d{1,3}(?:,\d{3})*) RISK=(\d\d) (APPROVE|BLOCK)$')
R=[];bad=[]
for l in L:
    m=rx.match(l)
    if m: R.append(dict(t=int(m[1])*3600+int(m[2])*60+int(m[3]),ts=l[1:9],tx=int(m[4]),u=m[5],a=int(m[6].replace(',','')),r=int(m[7]),d=m[8],l=l))
    else: bad.append(l)
A=[x for x in R if x['d']=='APPROVE'];B=[x for x in R if x['d']=='BLOCK']
f=lambda x:'TX%d %s %s a=%d r=%d %s'%(x['tx'],x['ts'],x['u'],x['a'],x['r'],x['d'])
print('ROWS',len(R),'APPROVE',len(A),'BLOCK',len(B))
print('== nonstandard lines',len(bad))
for l in bad[:25]: print('  !',repr(l[:300]))
if not R: sys.exit()
print('first',R[0]['l'],'| last',R[-1]['l'])
ids=[x['tx'] for x in R]
print('== id dupes',[k for k,v in collections.Counter(ids).items() if v>1][:10],'| id gaps/out-of-order',[(a,b) for a,b in zip(ids,ids[1:]) if b!=a+1][:10],'| time backwards',[f(b) for a,b in zip(R,R[1:]) if b['t']<a['t']][:5])
print('== amount not multiple of 500:',[f(x) for x in R if x['a']%500][:10])
print('== BLOCK lowest risk:'); [print('  ',f(x)) for x in sorted(B,key=lambda x:x['r'])[:10]]
print('== BLOCK lowest amount:'); [print('  ',f(x)) for x in sorted(B,key=lambda x:x['a'])[:10]]
print('== APPROVE highest risk:'); [print('  ',f(x)) for x in sorted(A,key=lambda x:-x['r'])[:10]]
print('== APPROVE highest amount:'); [print('  ',f(x)) for x in sorted(A,key=lambda x:-x['a'])[:10]]
fits=[]
for rt in range(1,102):
    lo=sorted([x for x in R if x['r']<rt],key=lambda x:x['a'])
    hiA=[x for x in A if x['r']>=rt]
    nb=0;na=sum(1 for x in lo if x['d']=='APPROVE');best=(na,0)
    for i,x in enumerate(lo):
        # cut BEFORE i means amount>=lo[i].a blocked
        if i==0 or lo[i]['a']!=lo[i-1]['a']:
            if nb+na<best[0] or i==0: best=(nb+na,x['a'])
        if x['d']=='BLOCK': nb+=1
        else: na-=1
    if nb<best[0]: best=(nb,10**12)
    fits.append((len(hiA)+best[0],rt,best[1]))
fits.sort()
print('== best 2-rule fits (mismatches, RISK>=rt, AMOUNT>=at):',fits[:6])
m,rt,at=fits[0]
print('== using BLOCK if RISK>=%d or AMOUNT>=%d'%(rt,at))
for x in R:
    exp='BLOCK' if x['r']>=rt or x['a']>=at else 'APPROVE'
    if exp!=x['d']: print('  MISMATCH expected',exp,'|',f(x))
near=[]
for x in R:
    if (rt-3<=x['r']<=rt+2 and x['a']<at) or (at*0.9<=x['a']<=at*1.1 and x['r']<rt): near.append(f(x))
print('== near thresholds:',len(near))
for n in near[:25]: print('  ',n)
U=collections.defaultdict(list)
for x in R: U[x['u']].append(x)
multi=[v for v in U.values() if len(v)>1]
print('== users with 2+ tx:',len(multi))
for v in sorted(multi,key=lambda v:-len(v))[:45]:
    print('  ',v[0]['u'],'sum=%d'%sum(x['a'] for x in v),' ; '.join('TX%d %s a=%d r=%d %s'%(x['tx'],x['ts'],x['a'],x['r'],x['d'][0]) for x in v))
```
