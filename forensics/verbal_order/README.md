# Verbal Order writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | med / Forensics (오디오), 400점 |
| 플래그 | `LISATHON{WEEKEND_PRINTED}` |
| 플랫폼 제출 결과 | **정답 처리됨** (팀원 제출, 프로젝트 채팅 09:33 KST "verbal정답") |
| 풀이 기록 원본 | `work/verbal_order_t3/` (notes.md, scripts/, cap/01~30). 같은 문제를 본 다른 작업자의 부분 기록: `work/verbal_order_b/`, `work/verbal_order/` |

## 핵심 원리
말소리 파형이 복사본이 아니어도 배경의 전원 험(60Hz, ENF)은 녹음된 시점의 지문이다. 60Hz를 복소 복조해 순간 주파수 궤적을 구하고 통화끼리 비교하면, 잘라 붙인 구간과 그 출처 통화를 찾을 수 있다. 출처 통화 끝의 DTMF 숫자열을 전화 키패드 글자로 읽은 단어가 그 통화의 authorization 코드다.

## 주어진 것
`order_call.flac` (44.0초, 16kHz mono)과 `archive.zip` (이전 통화 40개, 각 20~25초). 문제 통화에서 "Doctor Kim approves forty milligrams for a patient on ward seven"이 나오지만 의사는 그 통화에서 말한 적이 없다고 한다. 플래그 형식은 `LISATHON{WORD_WORD}`, 녹음에 나오는 순서.

## 풀이 단계
1. **메타데이터** (exiftool, `scripts/flacblocks.py`): 41개 모두 STREAMINFO + 빈 VORBIS_COMMENT뿐. 숨은 블록이나 뒤에 붙은 데이터 없음.
2. **표본 단위 정합** (`scripts/match.py`): 32표본 창 해시로 문제 통화와 40개 통화를 비교, 일치 0. 단순 복사는 아니다. 발화 단위 상호상관(`xcorr.py`, `uttmatch.py`)도 최대 r 0.3~0.6으로 말소리 자체는 어느 통화의 복사본도 아니다.
3. **DTMF** (`scripts/dtmf.py`): 모든 통화 끝에 7자리 DTMF가 있다. 숫자는 2~9뿐이고 키패드 글자로 읽으면 전부 7글자 영어 단어가 된다. 사전(wamerican-large) 대조(`scripts/t9.py`)에서 41개 모두 맞는 단어가 정확히 하나씩이다.
   - call_29 = 9335363 = **WEEKEND**, call_09 = 7746833 = **PRINTED**, 문제 통화 자체는 2432533 = CHECKED
4. **60Hz 험 궤적(ENF) 분석** (`scripts/hum3.py`, `enf_*.py`, `extent.py`): 60Hz로 복소 복조, 저역 통과 후 위상 미분으로 순간 주파수 편차를 구해 비교. 무관한 구간은 RMS 차 약 0.35Hz, 같은 궤적이면 0.02Hz.
   - 문제 통화 **23.5~25.6초**의 궤적 = **call_29**의 13.92~16.02초 (RMS 차 0.015Hz)
   - 문제 통화 **25.7~29.9초**의 궤적 = **call_09**의 12.22~16.43초 (RMS 차 0.019Hz)
   - 문제 통화의 나머지 구간은 어느 통화와도 맞지 않는다(1초 창 전수 조사에서 0.03Hz 이하는 위 두 구간뿐).
   - 경쟁 후보: 가운데 3.3초는 8개 통화가 같은 궤적을 공유하지만 앞머리와 꼬리까지 맞는 것은 call_09 하나뿐이다. 첫 조각도 call_13, 34 등과 일부 겹치지만 2.1초 전체가 맞는 것은 call_29 하나다(25.4초에서 문제 통화 +0.482, call_29 +0.499, call_13 -0.383).
5. **결론**: 의사 발화 구간(23.5~29.9초)은 그 통화의 험과 이어지지 않고 call_29와 call_09의 험 궤적을 달고 있다. 두 이전 통화에서 가져와 이어 붙인 것이다. authorization은 출처 통화의 DTMF 단어이고, 녹음에 나오는 순서는 call_29 조각이 먼저, call_09 조각이 다음이다.

## 재현
```
apt install wamerican-large; pip install numpy scipy soundfile
python -I scripts/solve.py data/order_call_upload.flac <archive 폴더>
```
(1) 41개 파일의 60Hz 험 궤적 계산 (2) 문제 통화를 1초 창으로 훑어 RMS 차 0.03Hz 미만 구간 찾기 (3) 후보 통화마다 일치가 이어지는 길이를 재서 가장 긴 것을 출처로 선택 (4) 출처 통화의 DTMF를 키패드 단어로 해독.

## 검증
- solve.py 결과: 구간 1은 call_29가 2.20초 전체 일치(다음은 call_13 1.85초), 구간 2는 call_09가 4.30초 전체 일치(다음은 call_31 3.45초). 손으로 구한 값과 같은 플래그.
- 다른 작업자(`work/verbal_order_b/`)가 독립적으로 확인: 말소리 구간은 표본 단위 복사가 아니고 r이 0.999 이상인 곳은 끝의 DTMF뿐.
- 플랫폼 제출에서 정답 처리됐다.
- 한계: 발화 내용은 소리로 확인하지 못했고 근거는 험 궤적과 DTMF다. 8개 통화가 가운데 궤적을 공유하는 이유는 확인하지 못했다.

참고: 공유 폴더의 다른 사본에 붙어 있던 ID3/C2PA 블록은 파일 전달 과정에서 붙은 출처 표시이고 문제와 무관하다(업로드 원본에는 없고 오디오 부분은 바이트 단위로 같다).

## 풀이 스크립트와 출력 (원본 그대로)

**스크립트: `work/verbal_order_t3/scripts/solve.py`**

```python
#!/usr/bin/env python3
# Verbal Order - end-to-end solve.
# usage: python -I solve.py <order_call.flac> <dir with call_NN.flac> [wordlist]
# needs: numpy, scipy, soundfile
import sys, os, glob, numpy as np, soundfile as sf
from scipy import signal
SR = 16000; R = 100          # hum-track rate (Hz)

def hum_track(path, f0=60.0, bw=4.0):
    """instantaneous frequency deviation (Hz) of the mains hum, sampled at R Hz"""
    x = sf.read(path, dtype='int16')[0].astype(float)
    t = np.arange(len(x))/SR
    bb = x*np.exp(-2j*np.pi*f0*t)                                   # shift 60 Hz to DC
    d = signal.resample_poly(bb.real, 1, 40) + 1j*signal.resample_poly(bb.imag, 1, 40)   # 400 Hz
    sos = signal.butter(4, bw, 'lp', fs=400, output='sos')
    z = signal.sosfiltfilt(sos, d.real) + 1j*signal.sosfiltfilt(sos, d.imag)
    ph = np.unwrap(np.angle(z))[::4]                                # 100 Hz
    return np.diff(ph)/(2*np.pi)*R

def rms_profile(w, a):
    """RMS difference between window w and every same-length window of a"""
    n = len(w); c2 = np.concatenate([[0], np.cumsum(a*a)])
    return np.sqrt(np.maximum((w*w).sum() + c2[n:] - c2[:-n] - 2*signal.correlate(a, w, 'valid'), 0)/n)

LOW = [697, 770, 852, 941]; HIGH = [1209, 1336, 1477, 1633]; KEYS = ['123A', '456B', '789C', '*0#D']
def dtmf(path):
    x = sf.read(path, dtype='int16')[0].astype(float); N = 400; HOP = 160
    t = np.arange(N)/SR; w = np.hanning(N)
    basis = np.array([np.exp(-2j*np.pi*f*t)*w for f in LOW+HIGH])
    fr = np.lib.stride_tricks.sliding_window_view(x, N)[::HOP]
    mag = np.abs(fr @ basis.T)/(w.sum()/2); tot = np.sqrt((fr**2).mean(1))*np.sqrt(2) + 1e-9
    li = mag[:, :4].argmax(1); hi = mag[:, 4:].argmax(1); k = np.arange(len(mag))
    la = mag[k, li]; ha = mag[k, 4+hi]
    ok = ((la**2 + ha**2)/tot**2 > 0.6) & (la > 200) & (ha > 200) & (np.minimum(la, ha)/np.maximum(la, ha) > 0.3)
    out = ''; i = 0
    while i < len(ok):
        if ok[i]:
            j = i; key = KEYS[li[i]][hi[i]]
            while j < len(ok) and ok[j] and KEYS[li[j]][hi[j]] == key: j += 1
            if j - i >= 6: out += key          # >= 60 ms
            i = j
        else: i += 1
    return out

T9 = {'2': 'abc', '3': 'def', '4': 'ghi', '5': 'jkl', '6': 'mno', '7': 'pqrs', '8': 'tuv', '9': 'wxyz'}
def t9_words(digits, wordlist):
    inv = {c: d for d, s in T9.items() for c in s}; out = set()
    for w in open(wordlist, encoding='latin1'):
        w = w.strip().lower()
        if len(w) == len(digits) and w.isalpha() and w.isascii() and ''.join(inv[c] for c in w) == digits: out.add(w.upper())
    return sorted(out)

order = sys.argv[1]; arch = sys.argv[2]; wl = sys.argv[3] if len(sys.argv) > 3 else '/usr/share/dict/american-english-large'
EDGE = 60                                  # drop 0.6 s filter edges
q = hum_track(order)[EDGE:-EDGE]
calls = {int(os.path.basename(p)[5:7]): p for p in sorted(glob.glob(os.path.join(arch, 'call_*.flac')))}
tr = {n: hum_track(p)[EDGE:-EDGE] for n, p in calls.items()}

# 1) which 1-second stretches of the disputed call carry the hum of an archive call?
WIN = 100; hits = []
for s in range(0, len(q)-WIN+1, 10):
    for n, a in tr.items():
        d = rms_profile(q[s:s+WIN], a); i = int(d.argmin())
        if d[i] < 0.03: hits.append((s, n, i, d[i]))
hit_t = sorted(set(h[0] for h in hits)); groups = []
for s in hit_t:
    if groups and s - groups[-1][-1] <= 30: groups[-1].append(s)
    else: groups.append([s])
print('stretches of the disputed call whose hum track equals an archive call (rms diff < 0.03 Hz):')
picked = []
for g in groups:
    t0, t1 = g[0], g[-1] + WIN
    cands = sorted(set(h[1] for h in hits if g[0] <= h[0] <= g[-1]))
    # 2) for every candidate, how long does the match really extend? (0.5 s windows, generous margins)
    ext = []
    for n in cands:
        hs = [h for h in hits if h[1] == n and g[0] <= h[0] <= g[-1]]
        lag = int(np.median([h[0] - h[2] for h in hs]))            # order index - call index
        a = tr[n]; good = []
        for s in range(max(0, t0-150), min(len(q), t1+150)-50, 5):
            i = s - lag
            if i < 0 or i + 50 > len(a): continue
            if np.sqrt(((q[s:s+50] - a[i:i+50])**2).mean()) < 0.06: good.append(s)
        # longest contiguous run
        best = (0, 0, 0); run = [good[0], good[0]] if good else None
        for s in good[1:]:
            if s - run[1] <= 5: run[1] = s
            else:
                if run[1] - run[0] > best[0]: best = (run[1] - run[0], run[0], run[1])
                run = [s, s]
        if run and run[1] - run[0] > best[0]: best = (run[1] - run[0], run[0], run[1])
        ext.append(((best[2] + 50 - best[1])/R, n, (best[1] + EDGE)/R, (best[2] + 50 + EDGE)/R, lag/R))
    ext.sort(reverse=True)
    print('  disputed %.1f-%.1f s:' % ((t0+EDGE)/R, (t1+EDGE)/R))
    for dur, n, a0, a1, lag in ext:
        print('     call_%02d matches for %.2f s  (disputed %.2f-%.2f s = call %.2f-%.2f s)' % (n, dur, a0, a1, a0-lag, a1-lag))
    picked.append(ext[0][1])
# 3) the source calls' closing DTMF, read as phone-keypad words
words = []
print('source calls in order of appearance:', ['call_%02d' % n for n in picked])
for n in picked:
    d = dtmf(calls[n]); w = t9_words(d, wl)
    print('  call_%02d DTMF %s -> %s' % (n, d, w)); words.append(w[0] if len(w) == 1 else '|'.join(w) or '?')
print('disputed call own DTMF:', dtmf(order), t9_words(dtmf(order).lstrip('A'), wl))
print('FLAG: LISATHON{%s}' % '_'.join(words))
```

**스크립트: `work/verbal_order_t3/scripts/dtmf.py`**

```python
# DTMF decode over the whole file. usage: python -I dtmf.py <files...>
import sys, os, numpy as np, soundfile as sf
LOW = [697, 770, 852, 941]; HIGH = [1209, 1336, 1477, 1633]
KEYS = ['123A', '456B', '789C', '*0#D']
sr = 16000; N = 400; HOP = 160   # 25 ms window, 10 ms hop
def decode(x, verbose=False):
    t = np.arange(N)/sr; w = np.hanning(N)
    basis = np.array([np.exp(-2j*np.pi*f*t)*w for f in LOW+HIGH])
    fr = np.lib.stride_tricks.sliding_window_view(x, N)[::HOP]
    mag = np.abs(fr @ basis.T) / (w.sum()/2)          # amplitude estimate per tone
    tot = np.sqrt((fr**2).mean(1)) * np.sqrt(2) + 1e-9
    li = mag[:, :4].argmax(1); hi = mag[:, 4:].argmax(1)
    la = mag[np.arange(len(mag)), li]; ha = mag[np.arange(len(mag)), 4+hi]
    # a DTMF frame: both tones strong and together explain most of the frame energy
    frac = (la**2 + ha**2) / (tot**2)
    ok = (frac > 0.6) & (la > 200) & (ha > 200) & (np.minimum(la, ha)/np.maximum(la, ha) > 0.3)
    out = []; i = 0
    while i < len(ok):
        if ok[i]:
            j = i; k = KEYS[li[i]][hi[i]]
            while j < len(ok) and ok[j] and KEYS[li[j]][hi[j]] == k: j += 1
            if j - i >= 3: out.append((i*HOP/sr, (j*HOP+N)/sr, k, la[i:j].mean(), ha[i:j].mean()))
            i = j
        else: i += 1
    return out
for p in sys.argv[1:]:
    x = sf.read(p, dtype='int16')[0].astype(np.float64)
    d = decode(x)
    print('%-16s %6.2fs  digits=%s  at %s' % (os.path.basename(p), len(x)/sr, ''.join(k for _,_,k,_,_ in d), ' '.join('%s@%.2f-%.2f' % (k,a,b) for a,b,k,_,_ in d)))
```

**출력 원본: `work/verbal_order_t3/cap/29_solve.txt`**

```text
# 2026-12-12 00:33:22 UTC
stretches of the disputed call whose hum track equals an archive call (rms diff < 0.03 Hz):
  disputed 23.5-25.6 s:
     call_29 matches for 2.20 s  (disputed 23.45-25.65 s = call 13.87-16.07 s)
     call_13 matches for 1.85 s  (disputed 23.35-25.20 s = call 11.01-12.86 s)
     call_34 matches for 1.55 s  (disputed 23.35-24.90 s = call 11.15-12.70 s)
     call_03 matches for 1.30 s  (disputed 23.60-24.90 s = call 11.94-13.24 s)
     call_17 matches for 1.25 s  (disputed 23.60-24.85 s = call 11.74-12.99 s)
     call_06 matches for 1.20 s  (disputed 23.65-24.85 s = call 13.43-14.63 s)
  disputed 25.8-29.7 s:
     call_09 matches for 4.30 s  (disputed 25.65-29.95 s = call 12.18-16.48 s)
     call_31 matches for 3.45 s  (disputed 26.00-29.45 s = call 13.35-16.80 s)
     call_04 matches for 3.40 s  (disputed 26.40-29.80 s = call 12.54-15.94 s)
     call_36 matches for 3.15 s  (disputed 26.30-29.45 s = call 12.75-15.90 s)
     call_27 matches for 3.15 s  (disputed 26.25-29.40 s = call 12.63-15.78 s)
     call_22 matches for 3.00 s  (disputed 26.30-29.30 s = call 11.21-14.21 s)
     call_18 matches for 2.75 s  (disputed 26.35-29.10 s = call 12.48-15.23 s)
     call_39 matches for 1.65 s  (disputed 27.80-29.45 s = call 12.92-14.57 s)
source calls in order of appearance: ['call_29', 'call_09']
  call_29 DTMF 9335363 -> ['WEEKEND']
  call_09 DTMF 7746833 -> ['PRINTED']
disputed call own DTMF: 2432533 ['CHECKED']
FLAG: LISATHON{WEEKEND_PRINTED}
```
