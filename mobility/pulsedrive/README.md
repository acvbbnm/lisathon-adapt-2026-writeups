# PulseDrive writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | mob (round 2, 팀 셸), 289점 |
| 플래그 | 문자열 없음. 플래그는 답을 낸 뒤 대회 서비스가 표시했고 팀원이 그 자리에서 직접 입력했다. 플랫폼은 이미 푼 문제의 플래그를 다시 보여 주지 않아 나중에 옮겨 적을 수 없었다 (팀원 확인, 12-12 10:57 KST) |
| 플랫폼 제출 결과 | 정답 처리됨 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 아래 6단계의 제출 명령을 전달한 직후(09:54 KST) 팀원이 끝났다고 알렸다 |
| 풀이 기록 원본 | `work/pulsedrive/` (notes.md, scripts/an.py, cap/01~04, data/heart_rate_oneline.txt) |

풀이 스레드가 팀원에게 전달한 제출 명령은 아래 6단계의 것(0x4B0, 시작 비트 0, 14비트, little, 0.03125, 시작 8.1, 끝 14.0, 지연 10)이다. 전달 직후 팀원이 끝났다고 알렸다. `submit_flag`의 출력 원문은 풀이 기록에 남지 않아, 이 값이 글자 그대로 입력됐는지는 기록으로 확인되지 않는다.

## 핵심 원리
CAN 리버싱과 신호 상관 분석. 반복 재생되는 실차 C-CAN 녹화에서 속도 신호의 ID, 비트 배치, 스케일을 찾고(대시보드 값과 대조), 감속 구간과 심박 반응 사이의 지연을 상관으로 구한다.

## 주어진 것
팀 셸(터미널 + 텔레메트리 대시보드), `can0`, `~/data/heart_rate.csv`, 도구 `can_stats` / `extract_signal` / `correlate` / `submit_flag`. 클라우드 스레드는 셸에 접속할 수 없어 팀원이 명령을 붙여 넣고 출력을 돌려줬다. 시간 기준은 루프 사이 약 2초 무음 뒤 첫 프레임이 t=0.

## 풀이 단계
1. **도구 도움말 확인** (`cap/01_help.txt`): 제출 인자는 `--can-id --start-bit --length --endian --signed --scale --offset --event-start --event-end --lag`. 서비스가 디코더와 이벤트/지연의 정오를 따로 알려 준다.
2. **짧은 캡처 통계** (`cap/02_short_stats.txt`): 45개 ID, 약 2,090프레임/초. ID 구성(0x316, 0x329, 0x260, 0x2B0, 0x220, 0x43F, 0x440, 0x4B0, 0x4F0~4F2, 0x545 …)이 현대·기아 C-CAN과 같다. 속도 후보: 0x4B0 휠 속도(14비트 LE, 0.03125), 0x316 바이트6, 0x440 바이트5, 0x4F1.
3. **전체 루프 녹화와 분석** (`scripts/an.py`, `cap/03_survey.txt`):
   ```
   timeout 295 candump -L can0 > ~/pd/full.log
   can_stats ~/pd/full.log
   python3 ~/pd/an.py ~/pd/full.log
   ```
   루프 길이 140.000초, 무음 2.0초. **0x4B0 FL(LE, 시작 비트 0, 14비트, ×0.03125)의 최고값 30.0 km/h가 대시보드 MAX 30과 일치**하고 52초의 6.1도 대시보드 그래프와 일치한다. 0x316 b6은 정수 해상도로 같은 모양, 0x440 b5와 0x4F1은 속도가 아니다.
4. **이벤트 시각** (`cap/04_event_lag.txt`):
   ```
   extract_signal full.log --id 0x4B0 --start-bit 0 --length 14 --endian little --scale 0.03125 > speed.csv
   ```
   정점 30.000 km/h @ 8.06~8.12초, 10.0~12.5초 급감속(약 9 km/h/s), 13.90초에 0.5 이하, 16.40초에 정확히 0.
5. **지연**:
   ```
   correlate --signal speed.csv --hr ~/data/heart_rate.csv --feature decel --cycle 1
   ```
   lag 10초에서 최고(r=0.472), 9초는 0.444, 11초는 0.458. 심박은 16.4~17.4초 사이에 오르기 시작해(77→81) 20.55~21.63초에 최고 132.
6. **제출** (팀원에게 전달한 명령):
   ```
   submit_flag --can-id 0x4B0 --start-bit 0 --length 14 --endian little --scale 0.03125 --event-start 8.1 --event-end 14.0 --lag 10
   ```
   이 값이 기대는 가정: 검증기의 속도 = FL 바퀴, "감속 시작" = 속도 정점 8.1초, "정지" = 0.5 km/h 이하 13.9초, 지연 = correlate 최고 lag 10. 틀린 항목이 있으면 서비스가 알려 주는 대로 대안(시작 10.0 / 끝 14.7, 15.5, 16.4 / lag 9)으로 고칠 계획이었는데, 이 명령 뒤에 팀원이 바로 끝났다고 알려 대안은 쓰지 않았다.

## 검증
- 디코더: 대시보드의 MAX 30과 그래프 값(52초에 6.1)이 추출한 신호와 일치.
- 최종 통과: 팀원이 제출 직후 끝났다고 알렸고 오답 처리된 제출이 없음을 확인했다. `submit_flag` 출력 원문은 기록에 없다.

## 풀이 스크립트와 출력 (원본 그대로)

**스크립트: `work/pulsedrive/scripts/an.py`**

```python
import sys, os, re, numpy as np
f = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser('~/pd/full.log')
T = []; I = []; D = []
rx = re.compile(r'\((\d+\.\d+)\)\s+\S+\s+([0-9A-Fa-f]+)#([0-9A-Fa-f]*)\s*$')
for line in open(f, errors='replace'):
    m = rx.match(line)
    if not m or len(m.group(3)) % 2: continue
    T.append(float(m.group(1))); I.append(int(m.group(2), 16)); D.append(bytes.fromhex(m.group(3)).ljust(8, b'\0')[:8])
T = np.array(T); I = np.array(I)
LE = np.frombuffer(b''.join(D), '<u8'); BE = np.frombuffer(b''.join(D), '>u8')
g = np.where(np.diff(T) > 1.0)[0]
print('frames=%d span=%.1fs gaps:' % (len(T), T[-1] - T[0]), [(round(float(T[k] - T[0]), 2), round(float(T[k + 1] - T[k]), 3)) for k in g])
if len(g) >= 2: a, b = g[0] + 1, g[1] + 1; print('complete loop: dur=%.3fs frames=%d' % (T[b - 1] - T[a], b - a))
elif len(g) == 1: a, b = g[0] + 1, len(T); print('WARNING: loop not complete yet, partial %.1fs' % (T[-1] - T[a]))
else: a, b = 0, len(T); print('WARNING: no silence found yet')
t = T[a:b] - T[a]; I = I[a:b]; LE = LE[a:b]; BE = BE[a:b]
def fld(i, e, s, L):
    k = I == i; m = np.uint64((1 << L) - 1)
    if e == 'L': v = (LE[k] >> np.uint64(s)) & m
    else: p = (s // 8) * 8 + 7 - s % 8; v = (BE[k] >> np.uint64(64 - p - L)) & m
    return t[k], v.astype(np.int64)
def show(name, i, e, s, L, sc, step=2.0, end=1e9):
    tt, v = fld(i, e, s, L)
    if not len(v): print(name, 'none'); return
    gr = np.arange(0, min(t[-1], end), step); ix = np.clip(np.searchsorted(tt, gr), 0, len(v) - 1)
    print('%s [every %gs] min=%g max=%g: %s' % (name, step, v.min() * sc, v.max() * sc, ' '.join('%g' % round(x * sc, 1) for x in v[ix])))
print('--- known Hyundai/Kia candidates')
show('4B0 FL L0/14 x0.03125', 0x4B0, 'L', 0, 14, 0.03125)
show('4B0 RR L48/14 x0.03125', 0x4B0, 'L', 48, 14, 0.03125)
show('316 b6 x1', 0x316, 'L', 48, 8, 1)
show('440 b5 x1', 0x440, 'L', 40, 8, 1)
show('4F1 L8/9 x0.5', 0x4F1, 'L', 8, 9, 0.5)
show('FINE 0-40s 4B0 FL', 0x4B0, 'L', 0, 14, 0.03125, 0.25, 40)
show('FINE 0-40s 316 b6', 0x316, 'L', 48, 8, 1, 0.5, 40)
print('--- generic smooth fields (id endian startbit len min max distinct rough frac_at_min)')
R = []
for i in np.unique(I):
    k = I == i
    if k.sum() < 200: continue
    best = []
    for e in 'LB':
        for L in (8, 10, 12, 14, 16):
            for p in range(0, 65 - L):
                s = p if e == 'L' else (p // 8) * 8 + 7 - p % 8
                if e == 'B' and L == 8 and p % 8 == 0: continue
                _, v = fld(i, e, s, L)
                r = v.max() - v.min(); nd = len(np.unique(v))
                if nd < 16: continue
                rough = np.abs(np.diff(v)).mean() / r * (len(v) / (t[-1] + 1e-9))
                best.append((rough, i, e, s, L, v.min(), v.max(), nd, (v == v.min()).mean()))
    best.sort(key=lambda r: (round(r[0], 2), -r[7])); R += best[:4]
R.sort(key=lambda r: (round(r[0], 2), -r[7]))
for r in R[:40]: print('%03X %s %2d %2d  %5d %5d %5d  %.4f %.2f' % (r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[0], r[8]))
```

**출력 원본: `work/pulsedrive/cap/03_survey.txt`**

```text
# 09:52 KST, python3 ~/pd/an.py ~/pd/full.log (팀원이 붙여 준 원문에서 옮김)
frames=608782 span=295.0s gaps: [(42.92, 2.0), (184.92, 2.0)]
complete loop: dur=140.000s frames=292877
--- known Hyundai/Kia candidates
4B0 FL L0/14 x0.03125 [every 2s] min=0 max=30: 10.2 11.4 18.8 25.4 30 26.6 9.2 0.3 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1.4 4.5 6.1 5.2 5.2 5 5 4.4 3 0.8 0 0 0 0 0 0 0.9 0.2 0 0 0.3 0 0 0 0 0 0 0 0 0 0.1 6.1 11.9 14.1 14.4 13.5 14.9 15.5 13.1 8.2 11.5 13.6 14.5 13.3 10.6 11 12.4
4B0 RR L48/14 x0.03125 [every 2s] min=0 max=30.6875: 10.3 11.6 18.6 25.2 30.2 26.8 9.1 0.3 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1.2 4.6 6.3 5.3 5.1 4.7 4.5 3.6 2.5 0.6 0 0 0 0 0 0 0.7 0.2 0 0 0.3 0 0 0 0 0 0 0 0 0 0.1 5.1 10.3 13.3 15 14.8 16.4 15.5 12.9 9.3 13.1 14.6 14.9 13.4 10.5 10.8 12.9
316 b6 x1 [every 2s] min=0 max=29: 13 10 16 23 28 27 13 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 3 6 5 5 4 4 3 2 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 3 9 12 14 15 16 15 13 9 13 13 14 13 11 10 12
440 b5 x1 : 속도 아님(0~252 불규칙)
4F1 L8/9 x0.5 : 12.5 상수(속도 아님)
FINE 0-40s 4B0 FL [every 0.25s] min=0 max=30: 10.2 9 8.8 8.9 9.9 10.2 10.6 11 11.4 11.8 12.6 13.3 14.1 15.1 16.3 17.4 18.8 20 21.4 22.6 23.1 23.7 24.2 24.7 25.4 26.1 26.7 27.2 28.1 28.9 29.5 29.6 30 29.8 29.8 29.6 29.2 28.8 28.2 27.5 26.6 25 23.2 20.9 18.4 16 13.6 11.3 9.2 6.9 4.7 3.5 2.4 1.6 1.1 0.7 0.3 0.2 0.2 0.1 0.1 0.1 0 (이후 40 s까지 0)
FINE 0-40s 316 b6 [every 0.5s] min=0 max=29: 13 10 9 9 10 11 12 14 16 18 21 22 23 25 26 27 28 29 29 28 27 25 22 18 13 9 5 2 0 (이후 0)
generic 상위: 370, 18F, 43F, 0A0, 4F0, 316 L37/16(RPM 계열), 4F2, 440, 1F1, 4B0 L16/14, 4B0 L0/10 ... (원문은 스레드 메시지)
```

**출력 원본: `work/pulsedrive/cap/04_event_lag.txt`**

```text
# 09:53 KST, extract_signal + correlate + 정밀 시각 (팀원이 붙여 준 원문에서 옮김)
$ extract_signal full.log --id 0x4B0 --start-bit 0 --length 14 --endian little --scale 0.03125 > speed.csv
cycle=1 (count 7001, t 0.0~139.9934), cycle 2 (5405, 부분)
t_s,value,cycle
0.0000,10.25,1
0.0204,10.1562,1
$ correlate --signal speed.csv --hr ~/data/heart_rate.csv --feature decel --cycle 1
 lag  corr:  5 -0.108 | 6 0.013 | 7 0.183 | 8 0.345 | 9 0.444 | 10 0.472 | 11 0.458 | 12 0.435 | 13 0.415 | 14 0.414 | 15 0.404 ... 30 0.253 (음수 lag는 -0.22 안팎)
highest correlation at lag 10 s (r = 0.472)
$ correlate ... --feature value --cycle 1
highest correlation at lag 30 s (r = 0.682)   # 단조 증가, 의미 없음
cycle 1 peak v=30.000 first at t=8.060 last at t=8.120
first v<=29.9 at t=8.081
first v<=29.5 at t=8.740
first v<=29 at t=9.140
first v<=28 at t=9.621
first v<=25 at t=10.280
first v<=20 at t=10.860
first v<=10 at t=11.920
first v<=5 at t=12.500
first v<=2 at t=13.160
first v<=1 at t=13.540
first v<=0.5 at t=13.900
first v<=0.2 at t=14.300
first v<=0.1 at t=14.720
first v<=0.04 at t=15.460
first v<=0 at t=16.400
10 Hz 값(5.0~16.9 s): 7.0:28.09 7.5:29.28 8.0:29.97 8.1:30.00 8.5:29.75 9.0:29.25 9.5:28.25 10.0:26.62 10.5:23.22 11.0:18.56 11.5:13.78 12.0:9.16 12.5:4.91 13.0:2.47 13.5:1.22 14.0:0.34 14.5:0.16 15.0:0.06 15.5:0.03 16.0:0.03 16.4:0.00
```
