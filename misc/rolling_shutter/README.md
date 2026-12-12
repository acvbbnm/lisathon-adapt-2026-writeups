# Rolling Shutter writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | optics / signal-processing / fin, 209점 |
| 플래그 | `LISATHON{th3_str1p35_4r3_t1m3_n0t_sp4c3}` |
| 플랫폼 제출 결과 | 오답 처리 없음 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 풀이 당시 확인: 12/12 패킷 CRC 통과로 확인, 제출은 팀 |
| 풀이 기록 원본 | `work/rolling_shutter/` (notes.md = 시간순 기록, report.md = 보고서, scripts/ = 코드, cap/ 또는 out/ = 출력 원본) |

아래 본문은 풀이 직후 작성한 보고서(`work/rolling_shutter/report.md`)이다.

## 요약
화면 밖 상태 램프(GLINT 임플란트)가 약 2.9 kHz 칩 속도의 맨체스터 부호로 깜박인다. 사람 눈과 30 fps 프레임 평균으로는 "그냥 켜져 있는" 것으로 보이지만, 롤링 셔터 센서는 행마다 노출 시각이 약 54.5 us씩 달라서 깜박임이 가로 줄무늬로 찍힌다. 행 밝기를 시간축으로 펴서 복호했다. 걸린 시간: 약 5분 (10:16~10:21 KST), 재현 검증 포함 6분.

## 단계별 풀이
1. `glint_tx.c`: 패킷 25바이트(pre `55 55`, sync `D3 91`, seq, total, len, payload 16, CRC16-CCITT init 0xFFFF over seq..payload), MSB 먼저, 맨체스터(1 = 켜짐,꺼짐 / 0 = 꺼짐,켜짐), 쉬는 시간 없이 반복. 칩 길이는 미상, RC 발진기.
2. `IR_note.txt`: 카메라가 거꾸로 달려 ISP가 180도 돌려 저장한다. 그래서 **영상의 아래 행이 먼저 읽힌 행**이다. 조명은 60 Hz 전원 LED(120 Hz 플리커).
3. `rows.py`: 각 프레임을 시간평균 프레임으로 나눠 장면을 지우고, 램프 빛에 반응하는 화소만 골라 행마다 중앙값 하나로 줄인다(720 x 540 값).
4. `demains.py`: 주기 152.9행짜리 120 Hz 플리커(진폭이 램프 신호보다 큼)를 고조파 모델로 빼낸다. 이 주기에서 라인 타임 약 54.5 us, 프레임당 약 612라인(72라인은 블랭킹으로 안 보임)을 얻는다.
5. `decode.py`: 행 순서를 뒤집어 시간 순서로 만들고, 밝기 변화의 제곱에서 칩 클록(6.345 -> 6.315행, 0.5% 드리프트)과 프레임별 위상을 구해 프레임 사이 블랭킹을 건너 칩 번호를 이어 붙인다.
6. `packets.py`: 칩 쌍의 차로 비트를 만들고 `55 55 D3 91`을 찾는다. 40곳에서 발견, 모두 200비트 격자 위.
7. `assemble.py`: total = 12. 같은 seq의 반복분 14~15개를 합산(다수결)하면 블랭킹으로 빠진 비트가 서로 메워진다. 12패킷 모두 CRC 통과.

재현: `bash scripts/solve.sh CAM07_20261120_031240.mp4 /tmp/out /path/to/python` (ffmpeg, numpy, scipy 필요).

## 왜 통했나
- 롤링 셔터는 한 프레임 안에서 행을 차례로 노출한다. 그래서 프레임 한 장이 540개의 시간 표본이 되고, 표본 간격이 54.5 us라 2.9 kHz 깜박임도 칩당 6행 정도로 보인다.
- 프레임 사이 블랭킹(약 12%, 칩 11개)은 못 보지만, 메시지 주기(4800칩)와 프레임 주기가 맞물리지 않아 반복할 때마다 다른 부분이 빠진다. 24초 동안 14~15번 반복되므로 모든 비트가 10번 이상 관측된다.
- 맨체스터는 비트마다 가운데에서 반드시 뒤집히므로 클록을 데이터에서 직접 뽑을 수 있고, 칩 쌍의 차를 쓰면 느린 밝기 변화(플리커 잔여, 지나가는 사람)가 상쇄된다.
- CRC가 있어 방향, 패리티, 극성, 라인 수 같은 모호한 선택을 전부 객관적으로 판정할 수 있다.

## 플래그와 검증
- `LISATHON{th3_str1p35_4r3_t1m3_n0t_sp4c3}` ("the stripes are time not space")
- mp4부터 2회 실행해 같은 메시지. 12/12 패킷 CRC 통과. 대조 실험: 행을 뒤집지 않으면 동기어 0개.
- 가짜 플래그 문자열은 없었다. 함정은 신호 쪽: 180도 회전, 120 Hz 플리커, 발진기 드리프트, 라인 수 별칭(612 대 618.3).

## 배운 점
- 영상 + "깜박임이 안 보인다" + CMOS 카메라면 롤링 셔터 채널부터 의심하고, 카메라 메모에서 회전/반전 여부를 먼저 본다.
- 전원 플리커는 방해물이지만 주파수를 아는 신호라 라인 타임을 재는 자로 쓸 수 있다.
- 재사용: `rows.py`(행 신호), `demains.py`(주기 간섭 제거), `decode.py`(드리프트 있는 클록을 프레임 사이로 추적).

## 부록: 풀이 스크립트 (원본 그대로)

**스크립트: `work/rolling_shutter/scripts/solve.sh`**

```bash
#!/bin/bash
# usage: solve.sh <video.mp4> <outdir> [python]   (needs ffmpeg, numpy, scipy)
set -e
V="$1"; O="$2"; PY="${3:-python3}"; H="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$O"
ffmpeg -v error -y -i "$V" -f rawvideo -pix_fmt gray "$O/gray.raw"
$PY -I "$H/rows.py" "$O/gray.raw" "$O"      # per-row lamp signal S.npy
$PY -I "$H/demains.py" "$O"                 # remove 120 Hz mains flicker -> L.npy
FLIP="${FLIP:-1}"                           # 1 = undo the 180-degree rotation (image row 539 is read first)
$PY -I "$H/decode.py" "$O" $FLIP            # chip clock tracking -> chips
$PY -I "$H/packets.py" "$O" $FLIP           # Manchester + sync search -> bits
$PY -I "$H/assemble.py" "$O" $FLIP          # fold repetitions, CRC, message
```

**스크립트: `work/rolling_shutter/scripts/rows.py`**

```python
# per-row lamp signal. pass1: loose mask median of frame/mean. pass2: per-pixel gain g, use well-modulated pixels.
import numpy as np, sys, warnings
warnings.simplefilter('ignore')
raw=sys.argv[1]; out=sys.argv[2]
v=np.memmap(raw,dtype=np.uint8,mode='r',shape=(720,540,960))
V=np.asarray(v,dtype=np.float32)
m=V.mean(0)
R=V/np.maximum(m,1)-1            # relative deviation per pixel
ok=(m>12)&(m<220)
ok[:40,:320]=False; ok[505:,740:]=False   # OSD text
S1=np.zeros((720,540),np.float32)
for f in range(720):
    S1[f]=np.nanmedian(np.where(ok,R[f],np.nan),axis=1)
S1=np.nan_to_num(S1)
# per-pixel gain: regression of R[:,y,x] on S1[:,y]
num=np.einsum('fyx,fy->yx',R,S1); den=(S1**2).sum(0)[:,None]
g=num/np.maximum(den,1e-9)
np.save(out+'/g.npy',g)
gm=np.nanmedian(np.where(ok,g,np.nan),axis=1)
print('pass1 row std every 30:',np.round(S1.std(0)[::30],3))
# pass 2: robust: median over pixels of R/g for pixels with g>0.6 (relative to pass-1 row median scale)
mask=ok&(g>0.6)&(g<3)
print('mask cols per row every 30:',mask.sum(1)[::30], 'min',mask.sum(1).min())
S=np.zeros((720,540),np.float32)
for f in range(720):
    S[f]=np.nanmedian(np.where(mask,R[f]/g,np.nan),axis=1)
print('nan',np.isnan(S).sum())
np.save(out+'/S.npy',S)
# absolute modulation depth per row: median |g|*std
depth=np.nanmedian(np.where(mask,g,np.nan),axis=1)*S.std(0)
print('row std every 30:',np.round(S.std(0)[::30],3))
X=S-S.mean(1,keepdims=True)
P=(np.abs(np.fft.rfft(X*np.hanning(540),n=8192,axis=1))**2).mean(0)
fr=np.fft.rfftfreq(8192)
import scipy.signal as ss
pk,_=ss.find_peaks(P,distance=20)
pk=pk[np.argsort(P[pk])[::-1][:12]]
for k in sorted(pk): print('f=%.5f cyc/row period=%.2f rows P=%.1f'%(fr[k],1/max(fr[k],1e-9),P[k]))
```

**스크립트: `work/rolling_shutter/scripts/demains.py`**

```python
import numpy as np, sys
out=sys.argv[1]
S=np.load(out+'/S.npy').astype(float)
r=np.arange(540); F=np.arange(720)
f0=0.006540
c=((S-S.mean(1,keepdims=True))*np.exp(-2j*np.pi*f0*r)).sum(1)
ph=np.unwrap(np.angle(c))/(2*np.pi)
# refine: fit linear phase vs frame, then global harmonic LS fit; search f0 finely
def fit(f0,ph_lin,H=5):
    P=f0*r[None,:]+ph_lin[:,None]
    cols=[np.ones(P.size)]
    for h in range(1,H+1):
        cols+= [np.cos(2*np.pi*h*P).ravel(), np.sin(2*np.pi*h*P).ravel()]
    A=np.stack(cols,1)
    y=S.ravel()
    co,res,_,_=np.linalg.lstsq(A,y,rcond=None)
    return co,(A@co).reshape(S.shape)
best=None
for f in np.linspace(0.00645,0.00662,35):
    c=((S-S.mean(1,keepdims=True))*np.exp(-2j*np.pi*f*r)).sum(1)
    ph=np.unwrap(np.angle(c))/(2*np.pi)
    pl=np.polyval(np.polyfit(F,ph,2),F)
    co,M=fit(f,pl)
    e=((S-M)**2).mean()
    if best is None or e<best[0]: best=(e,f,pl,co,M)
e,f,pl,co,M=best
print('f_row %.6f period %.3f rows; resid var %.6f (orig %.6f)'%(f,1/f,e,S.var()))
print('harmonic amps',np.round(np.hypot(co[1::2],co[2::2]),4))
print('phase slope per frame %.6f'%((pl[-1]-pl[0])/719))
L=S-M
np.save(out+'/L.npy',L)
# show a frame
for fr in (100,101):
    x=L[fr]
    print('frame',fr,''.join('#' if a>0 else '.' for a in x))
# run-length histogram of sign runs
runs=[]
for fr in range(720):
    s=np.sign(L[fr]); ch=np.where(np.diff(s)!=0)[0]
    runs+=list(np.diff(ch))
h=np.bincount(np.array(runs),minlength=60)[:60]
print('run-length hist:',list(enumerate(h)))
print('L std',L.std(), 'percentiles',np.percentile(L,[1,5,25,50,75,95,99]).round(3))
```

**스크립트: `work/rolling_shutter/scripts/decode.py`**

```python
# usage: decode.py outdir [flip=1] [Ntot=612.0]
import numpy as np, sys
out=sys.argv[1]; flip=int(sys.argv[2]) if len(sys.argv)>2 else 1
L=np.load(out+'/L.npy')
X=L[:,::-1] if flip else L
NF=720; F=np.arange(NF); j=np.arange(539)+0.5
Y=np.diff(X,axis=1)**2; Y=Y-Y.mean(1,keepdims=True)
# 1) smooth chip period Pc(f): block estimates -> quadratic fit
bc=[];bp=[]
for b in range(0,NF,40):
    best=max(((np.abs((Y[b:b+40]*np.exp(-2j*np.pi*j/p)).sum(1)).mean()),p) for p in np.arange(6.25,6.42,0.001))
    bc.append(b+20); bp.append(best[1])
Pc=np.polyval(np.polyfit(bc,bp,3),F)
print('Pc(f): start %.4f mid %.4f end %.4f rows'%(Pc[0],Pc[360],Pc[-1]))
# 2) per-frame chip phase
c=(Y*np.exp(-2j*np.pi*j[None,:]/Pc[:,None])).sum(1)
th=np.angle(c)/(2*np.pi)          # chip coordinate u(j)=j/Pc+th, boundaries at integers
# 3) unwrap chip index across frames; fit Ntot
def track(Nt):
    K=np.zeros(NF); res=np.zeros(NF)
    for f in range(NF-1):
        pm=0.5*(Pc[f]+Pc[f+1])
        pred=K[f]+th[f]+Nt/pm          # predicted u at start of next frame
        K[f+1]=np.round(pred-th[f+1]); res[f+1]=pred-th[f+1]-K[f+1]
    return K.astype(int),res
if len(sys.argv)>3: Nt=float(sys.argv[3])
else:
    # 120 Hz flicker period 152.9 rows -> ~612 lines/frame; 605.7 and 618.3 are one-chip aliases
    cand=[(np.abs(track(n)[1]).mean(),n) for n in np.arange(609.5,614.5,0.05)]
    cand.sort(); print('best Ntot candidates',[(round(a,4),round(b,2)) for a,b in cand[:5]])
    Nt=cand[0][1]
K,res=track(Nt)
print('Ntot=%.2f rows/frame -> line time %.3f us; residual mean %.4f std %.4f max %.3f'%(Nt,1001/30000/Nt*1e6,res.mean(),res.std(),np.abs(res).max()))
# 4) chip soft values
tot=K[-1]+int(540/Pc[-1])+3
num=np.zeros(tot); den=np.zeros(tot)
jj=np.arange(540)
for f in range(NF):
    u=(jj+0.5)/Pc[f]+th[f]
    k=np.floor(u).astype(int); fr=u-k
    w=((fr>0.25)&(fr<0.75)).astype(float)       # centre of chip only (exposure blur at edges)
    np.add.at(num,K[f]+k,w*X[f]); np.add.at(den,K[f]+k,w)
have=den>=2
chip=np.where(have,num/np.maximum(den,1),0.0)
print('chips total',tot,'observed',have.sum(),'(%.1f%%)'%(100*have.mean()))
np.savez(out+'/chips_%d.npz'%flip,chip=chip,have=have,K=K,Pc=Pc,th=th,Nt=Nt)
```

**스크립트: `work/rolling_shutter/scripts/packets.py`**

```python
# usage: packets.py outdir flip
import numpy as np, sys
out=sys.argv[1]; flip=int(sys.argv[2])
z=np.load(out+'/chips_%d.npz'%flip); chip=z['chip']; have=z['have']
def crc16(bs):
    c=0xFFFF
    for b in bs:
        c^=b<<8
        for _ in range(8): c=((c<<1)^0x1021)&0xFFFF if c&0x8000 else (c<<1)&0xFFFF
    return c
assert crc16(b'123456789')==0x29B1
hdr=[int(b) for byte in (0x55,0x55,0xD3,0x91) for b in format(byte,'08b')]
hs=np.array([1 if b else -1 for b in hdr],float)
for par in (0,1):
    n=(len(chip)-par)//2
    a=chip[par:par+2*n:2]; b=chip[par+1:par+2*n:2]
    ok=have[par:par+2*n:2]&have[par+1:par+2*n:2]
    soft=np.where(ok,a-b,0.0)              # >0 => bit 1 (lit,dark)
    sc=np.std(soft[ok])
    # sync search over both polarities
    corr=np.correlate(soft/sc,hs,'valid'); cnt=np.correlate(ok.astype(float),np.ones(32),'valid')
    for pol in (1,-1):
        hits=np.where((pol*corr>0.8*32*0.9)&(cnt==32))[0]
        strong=np.where((np.sign(soft)[None,:]==0))[0]
        # exact hard match
        hard=(pol*soft>0).astype(int)
        ex=[i for i in np.where(cnt==32)[0] if list(hard[i:i+32])==hdr]
        print('parity',par,'pol',pol,'exact sync hits',len(ex),'mod200 hist',np.bincount(np.array(ex)%200,minlength=200).argsort()[::-1][:3] if ex else None, 'first',ex[:8])
        if len(ex)<5: continue
        d=np.diff(ex); print('   spacing hist',sorted(set(d.tolist()))[:12])
        np.savez(out+'/bits_%d.npz'%flip,soft=pol*soft,ok=ok,ex=np.array(ex))
```

**스크립트: `work/rolling_shutter/scripts/assemble.py`**

```python
# usage: assemble.py outdir flip
import numpy as np, sys
from collections import Counter
out=sys.argv[1]; flip=int(sys.argv[2])
z=np.load(out+'/bits_%d.npz'%flip); soft=z['soft']; ok=z['ok']; ex=z['ex']
def crc16(bs):
    c=0xFFFF
    for b in bs:
        c^=b<<8
        for _ in range(8): c=((c<<1)^0x1021)&0xFFFF if c&0x8000 else (c<<1)&0xFFFF
    return c
off=Counter((ex%200).tolist()).most_common(1)[0][0]
npk=(len(soft)-off)//200
S=soft[off:off+npk*200].reshape(npk,200); O=ok[off:off+npk*200].reshape(npk,200)
def byte(sv,i): return int(''.join('1' if x>0 else '0' for x in sv[8*i:8*i+8]),2)
# per-packet header fields where fully observed
tot=Counter(); 
for m in range(npk):
    if O[m,40:48].all(): tot[byte(S[m],5)]+=1
print('packets in clip',npk,'bit offset',off,'total-field votes',tot.most_common(4))
total=tot.most_common(1)[0][0]
seqs=[byte(S[m],4) if O[m,32:40].all() else None for m in range(npk)]
print('seq sequence:',seqs[:40])
# phase of the message cycle: m ≡ seq (mod total)
ph=Counter(((m-s)%total) for m,s in enumerate(seqs) if s is not None and s<total).most_common(3)
print('cycle phase votes',ph); ph=ph[0][0]
msg=b''; allok=True
for s in range(total):
    idx=[m for m in range(npk) if (m-ph)%total==s]
    acc=S[idx].sum(0); n=O[idx].sum(0)
    bs=bytes(byte(acc,i) for i in range(25))
    good=crc16(bs[4:23])==(bs[23]<<8|bs[24])
    # single-copy CRC passes among fully observed copies / bit agreement
    hard=(S[idx]>0); maj=(acc>0)
    dis=((hard!=maj)&O[idx]).sum(); nobs=O[idx].sum()
    print('seq %d: copies %d, min obs/bit %d, hdr %s seq=%d total=%d len=%d crc %s, disagreeing bits %d/%d, payload %r'%(s,len(idx),n.min(),bs[:4].hex(),bs[4],bs[5],bs[6],'OK' if good else 'BAD',dis,nobs,bs[7:7+bs[6]]))
    allok&=good; msg+=bs[7:7+bs[6]]
print('ALL CRC OK' if allok else 'SOME CRC BAD')
print('MESSAGE:',msg)
open(out+'/message_%d.txt'%flip,'wb').write(msg)
```

**출력 원본: `work/rolling_shutter/cap/01_solve_full.txt`**

```text
pass1 row std every 30: [0.065 0.058 0.049 0.056 0.061 0.057 0.053 0.052 0.049 0.057 0.055 0.05
 0.046 0.048 0.052 0.049 0.044 0.04 ]
mask cols per row every 30: [570 580 857 886 899 890 900 658 911 913 902 887 578 891 906 910 914 703] min 534
nan 0
row std every 30: [0.065 0.058 0.05  0.06  0.064 0.06  0.058 0.061 0.051 0.054 0.054 0.056
 0.054 0.051 0.049 0.048 0.046 0.05 ]
f=0.00659 cyc/row period=151.70 rows P=70.0
f=0.01306 cyc/row period=76.56 rows P=6.0
f=0.02002 cyc/row period=49.95 rows P=0.6
f=0.02979 cyc/row period=33.57 rows P=0.5
f=0.03955 cyc/row period=25.28 rows P=1.7
f=0.04419 cyc/row period=22.63 rows P=0.6
f=0.04944 cyc/row period=20.23 rows P=0.9
f=0.05225 cyc/row period=19.14 rows P=0.9
f=0.05920 cyc/row period=16.89 rows P=1.5
f=0.06799 cyc/row period=14.71 rows P=1.0
f=0.07898 cyc/row period=12.66 rows P=1.2
f=0.08972 cyc/row period=11.15 rows P=0.5
f_row 0.006540 period 152.905 rows; resid var 0.001234 (orig 0.003045)
harmonic amps [0.0579 0.0166 0.0003 0.0005 0.0001]
phase slope per frame -0.002681
L std 0.035127037037975276 percentiles [-0.078 -0.058 -0.026  0.001  0.024  0.058  0.076]
Pc(f): start 6.3454 mid 6.3263 end 6.3148 rows
best Ntot candidates [(np.float64(0.0075), np.float64(612.0)), (np.float64(0.0083), np.float64(611.95)), (np.float64(0.0118), np.float64(612.05)), (np.float64(0.0137), np.float64(611.9)), (np.float64(0.0187), np.float64(612.1))]
Ntot=612.00 rows/frame -> line time 54.521 us; residual mean 0.0028 std 0.0091 max 0.032
chips total 69628 observed 61469 (88.3%)
parity 0 pol 1 exact sync hits 0 mod200 hist None first []
parity 0 pol -1 exact sync hits 0 mod200 hist None first []
parity 1 pol 1 exact sync hits 40 mod200 hist [ 37 199 197] first [np.int64(437), np.int64(1837), np.int64(3237), np.int64(4637), np.int64(5837), np.int64(6037), np.int64(7237), np.int64(7437)]
   spacing hist [200, 1200, 1400]
parity 1 pol -1 exact sync hits 0 mod200 hist None first []
packets in clip 173 bit offset 37 total-field votes [(12, 124), (14, 1)]
seq sequence: [2, 3, None, None, 6, 7, 8, 9, 10, None, None, 1, 2, 3, 4, 5, None, None, 8, 9, 10, 11, 0, None, None, 3, 4, 5, 6, 7, None, None, 10, 11, 0, 1, 2, None, 4, 5]
cycle phase votes [(10, 126)]
seq 0: copies 14, min obs/bit 10, hdr 5555d391 seq=0 total=12 len=16 crc OK, disagreeing bits 5/2432, payload b'GLINT/2.3 node=H'
seq 1: copies 14, min obs/bit 10, hdr 5555d391 seq=1 total=12 len=16 crc OK, disagreeing bits 2/2445, payload b'SM-B2-07 site=By'
seq 2: copies 15, min obs/bit 11, hdr 5555d391 seq=2 total=12 len=16 crc OK, disagreeing bits 2/2627, payload b'eolbit Savings B'
seq 3: copies 15, min obs/bit 11, hdr 5555d391 seq=3 total=12 len=16 crc OK, disagreeing bits 9/2612, payload b'ank DC-2 | cerem'
seq 4: copies 15, min obs/bit 10, hdr 5555d391 seq=4 total=12 len=16 crc OK, disagreeing bits 2/2608, payload b'ony 2026-11-19 Z'
seq 5: copies 15, min obs/bit 10, hdr 5555d391 seq=5 total=12 len=16 crc OK, disagreeing bits 9/2615, payload b'MK KCV 4C1F0A | '
seq 6: copies 15, min obs/bit 10, hdr 5555d391 seq=6 total=12 len=16 crc OK, disagreeing bits 8/2624, payload b'courier token LI'
seq 7: copies 14, min obs/bit 10, hdr 5555d391 seq=7 total=12 len=16 crc OK, disagreeing bits 6/2447, payload b'SATHON{th3_str1p'
seq 8: copies 14, min obs/bit 10, hdr 5555d391 seq=8 total=12 len=16 crc OK, disagreeing bits 3/2438, payload b'35_4r3_t1m3_n0t_'
seq 9: copies 14, min obs/bit 11, hdr 5555d391 seq=9 total=12 len=16 crc OK, disagreeing bits 4/2445, payload b'sp4c3} | next wi'
seq 10: copies 14, min obs/bit 11, hdr 5555d391 seq=10 total=12 len=16 crc OK, disagreeing bits 3/2443, payload b'ndow 2026-12-01 '
seq 11: copies 14, min obs/bit 10, hdr 5555d391 seq=11 total=12 len=11 crc OK, disagreeing bits 3/2448, payload b'02:00 | EOT'
ALL CRC OK
MESSAGE: b'GLINT/2.3 node=HSM-B2-07 site=Byeolbit Savings Bank DC-2 | ceremony 2026-11-19 ZMK KCV 4C1F0A | courier token LISATHON{th3_str1p35_4r3_t1m3_n0t_sp4c3} | next window 2026-12-01 02:00 | EOT'
```
