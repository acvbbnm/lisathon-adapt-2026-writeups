# CANDrive writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | Automotive / mob, 400점 |
| 플래그 | 문자열 없음. 플래그는 답을 낸 뒤 대회 서비스가 표시했고 팀원이 그 자리에서 직접 입력했다. 플랫폼은 이미 푼 문제의 플래그를 다시 보여 주지 않아 나중에 옮겨 적을 수 없었다 (팀원 확인, 12-12 10:57 KST) |
| 플랫폼 제출 결과 | 정답 처리됨 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 팀원이 10:17 KST에 시뮬레이터 창의 플래그 표시를 확인 |
| 풀이 기록 원본 | `work/candrive/` (notes.md = 시간순 기록, report.md = 보고서, scripts/ = 코드, cap/ 또는 out/ = 출력 원본) |

아래 본문은 풀이 직후 작성한 보고서(`work/candrive/report.md`)이다.

## 요약
운전 입력 ECU(페달+조향)가 빠진 시뮬레이터 차량에, 참조 기록(.trc)에서 역공학한 CAN 프레임을 can0로 직접 흘려 넣어 START -> CP1 -> CP2 -> CP3 -> DESTINATION을 주행하는 문제. 핵심은 사라진 ECU의 프레임 3종(ID, 신호 위치, 롤링 카운터, 체크섬, 20 ms 주기)을 그대로 재현하는 것. 09:40 시작, 09:59 차량 구동 확인, 10:17 플래그 확인(KST). 약 37분.

## 단계별 풀이
1. 관찰: `~/reference/*.trc` 6개(PCAN-View 1.1 형식)와 현재 can0 버스를 `scripts/a.py`로 비교했다. 참조에는 있고 현재 버스에는 없는 ID가 0B1, 0C4, 0D2 세 개였다(모두 20 ms 주기, DLC 8). 이것이 빠진 운전 입력 ECU의 프레임이다.
2. 추론(기록끼리 비교):
   - 공통: b0 상위 니블이 0~F로 도는 롤링 카운터, b7 = (ID 하위 바이트 + b0~b6의 합) & 0xFF.
     예: `0B1 C0 00 00 00 00 00 00 71` -> 0xB1 + 0xC0 = 0x171 -> 0x71.
   - 0C4(가속): idle에서 b1=0, acceleration에서 b1이 0 -> 0x50(80)으로 증가. b1 = 스로틀.
   - 0B1(제동): braking에서 b1이 0 -> 0x2D(45), 이때 b0 하위 니블이 1. b1 = 브레이크 압력, 하위 니블 = 브레이크 스위치.
   - 0D2(조향): left_turn에서 b1b2 = 0x0096(+150), right_turn에서 0xFF6A(-150). 부호 있는 16비트 빅엔디언, 좌가 양수.
   - 기록에서 값은 한 번에 뛰지 않고 프레임당 1~2씩 변한다(조향 2, 스로틀 약 1.6, 브레이크 약 0.9).
3. 실행: `scripts/drive.py`가 세 프레임을 20 ms마다 계속 보낸다(카운터, 체크섬 포함, 값은 기울기 제한을 두고 변화). 키보드로 목표값을 바꾼다(숫자 = 스로틀, a/d/q/e/c = 조향, SPACE = 브레이크).
   - 검증: 스로틀 40으로 5초 주행하는 구간 모드 `python3 drive.py r 40,0,0,5 0,0,45,2`에서 시뮬레이터가 "Throttle command accepted - vehicle moving"을 표시했고 1E0의 속도 값이 0 -> 718로 올랐다.
   - 스로틀 16은 정지 상태에서 거의 움직이지 않아 40으로 출발했다.
4. 주행: 미니맵 기준으로 북쪽 직진(CP1), 첫 교차로 좌회전(CP2), 다음 교차로 우회전(CP3), 직진 후 녹색 구역에서 브레이크로 정지. 팀원이 조종석 화면을 보며 키보드로 운전했다.

재현 명령(팀 셸 터미널):
```
python3 a.py        # 분석: 참조 기록과 현재 버스 비교
python3 drive.py    # 키보드 운전: 5 출발, q/e 좌/우 끝, c 중앙, SPACE 정지
```

## 왜 통했나
CAN 버스에는 송신자 인증이 없다. 수신 ECU는 ID, 주기, 카운터, 체크섬이 맞으면 누가 보냈는지 따지지 않고 받아들인다. 여기서 카운터와 체크섬은 전송 오류와 끊김을 잡기 위한 것이지 비밀 값이 아니어서, 기록 몇 초만 보면 규칙을 알아내 그대로 만들 수 있다. 그래서 빠진 ECU를 흉내 내는 프레임을 계속 흘려보내면 차량은 실제 운전 입력으로 처리한다. 실차에서 이를 막는 수단은 메시지 인증(SecOC 등)이다.

## 플래그와 검증
- 플래그는 서버가 경로 전체를 검증한 뒤 시뮬레이터 창에 표시됐다(10:17 KST 팀원 확인). 문자열은 이 폴더에 아직 기록되지 않았다.
- 프레임 생성 검증: 가짜 소켓 시험에서 drive.py가 만든 프레임이 참조 기록의 표본 5개와 바이트 단위로 일치.
- 주행은 사람이 직접 한 1회 완주다.

## 배운 점
- "ECU가 빠졌다, 기록이 있다" 유형은 먼저 참조에만 있는 ID를 찾고, 기록끼리 비교해 신호 바이트를 찾고, 카운터와 체크섬 후보(XOR, 합, ID 포함 합, CRC-8)를 자동 대입한다. `a.py`를 그대로 다시 쓸 수 있다.
- 값이 작으면 반응이 안 보일 수 있다. 수용 여부는 차량의 움직임이 아니라 버스의 에코 신호(여기서는 260 조향 에코, 350 제동 에코, 1E0 속도)로 먼저 확인한다.
- 버스에 속도(1E0)와 요레이트(260)가 있어서 거리/방향 기준 자동 주행도 가능하다(`auto.py`, 실제 셸에서는 미사용, 오프라인 모의 시험만).

## 부록: 풀이 스크립트 (원본 그대로)

**스크립트: `work/candrive/scripts/a.py`**

```python
import glob,os,socket,struct,time,collections as C
def load(p):
    r=[]
    try:
        import can
        for m in can.LogReader(p): r.append((m.timestamp,m.arbitration_id,bytes(m.data)))
    except Exception: r=[]
    if r: return r
    for l in open(p,errors='replace'):
        t=l.split()
        if not t or t[0].startswith(';'): continue
        try:
            d=[]
            while len(t)>3 and len(t[-1])==2:
                d.insert(0,int(t[-1],16)); t.pop()
            t.pop()
            while t[-1] in('Rx','Tx','-'): t.pop()
            r.append((float([x for x in t if '.' in x][0])/1000,int(t[-1],16),bytes(d)))
        except Exception: pass
    return r
def crc(d,poly,init,xo):
    c=init
    for b in d:
        c^=b
        for _ in range(8): c=((c<<1)^poly)&255 if c&128 else (c<<1)&255
    return c^xo
def cks(i,ds):
    n=len(ds[0]); out=[]
    F={'xor':lambda r:__import__('functools').reduce(lambda a,b:a^b,r,0),'sum':lambda r:sum(r)&255,
       'notsum':lambda r:~sum(r)&255,'negsum':lambda r:-sum(r)&255,'crc1D_FF_FF':lambda r:crc(r,0x1D,255,255),
       'crc1D_0':lambda r:crc(r,0x1D,0,0),'crc07_0':lambda r:crc(r,7,0,0),'crc2F_FF_FF':lambda r:crc(r,0x2F,255,255)}
    P={'':b'','idlo+':bytes([i&255]),'id2+':bytes([i>>8&255,i&255])}
    for k in range(n):
        if len(set(d[k] for d in ds))<3: continue
        for fn,f in F.items():
            for pn,p in P.items():
                if all(len(d)==n and f(p+d[:k]+d[k+1:])==d[k] for d in ds): out.append('b%d=%s%s'%(k,pn,fn))
    if out: print('     CHECKSUM:',' '.join(out))
def ana(name,fr,focus):
    by=C.defaultdict(list)
    for t,i,d in fr: by[i].append((t,d))
    print('==',name,'frames',len(fr),'dur %.2fs'%(fr[-1][0]-fr[0][0] if fr else 0))
    for i in sorted(by):
        L=by[i]; ds=[d for _,d in L]
        per=sorted(b[0]-a[0] for a,b in zip(L,L[1:]))
        n=max(len(d) for d in ds); cols=[]
        for k in range(n):
            v=[d[k] for d in ds if len(d)>k]; m=max(1,len(v)-1)
            if len(set(v))==1: cols.append('%02X'%v[0]); continue
            z=list(zip(v,v[1:])); tag=''
            if sum((b-a)&255==1 for a,b in z)/m>.9: tag=' CTR'
            elif sum((b-a)&15==1 for a,b in z)/m>.9: tag=' ctrLo'
            elif sum(((b>>4)-(a>>4))&15==1 for a,b in z)/m>.9: tag=' ctrHi'
            cols.append('[%02X..%02X u%d %02X>%02X%s]'%(min(v),max(v),len(set(v)),v[0],v[-1],tag))
        print(' %03X n=%d per=%.1fms dlc=%d | '%(i,len(L),per[len(per)//2]*1000 if per else 0,n)+' '.join(cols))
        try: cks(i,ds)
        except Exception as e: print('     cks err',e)
        if i in focus:
            print('     first:',' '.join(d.hex() for d in ds[:12]))
            st=max(1,len(ds)//20); print('     every%d:'%st,' '.join(d.hex() for d in ds[::st][:22]))
def live(sec):
    r=[]
    try:
        s=socket.socket(socket.AF_CAN,socket.SOCK_RAW,socket.CAN_RAW); s.bind(('can0',)); s.settimeout(.5); t0=time.time()
        while time.time()-t0<sec:
            try: f=s.recv(16)
            except socket.timeout: continue
            i,n,d=struct.unpack('<IB3x8s',f); r.append((time.time(),i&0x1FFFFFFF,d[:n]))
    except Exception as e: print('live err',e)
    return r
ref={os.path.basename(p):load(p) for p in sorted(glob.glob(os.path.expanduser('~/reference/*.trc')))}
lv=live(3); lid={i for _,i,_ in lv}; rid={i for f in ref.values() for _,i,_ in f}
focus=(rid-lid) or rid
print('REF ids:',' '.join('%03X'%i for i in sorted(rid))); print('LIVE ids:',' '.join('%03X'%i for i in sorted(lid)))
print('ONLY IN REF (driver ECU?):',' '.join('%03X'%i for i in sorted(rid-lid)))
ana('LIVE can0 3s',lv,lid if len(lid)<=8 else set())
for k,f in ref.items(): ana(k,f,focus)
```

**스크립트: `work/candrive/scripts/drive.py`**

```python
import os,socket,struct,sys,time,select,termios,tty,threading
E=os.environ.get
RT={'t':float(E('TR',2)),'b':float(E('BR',2)),'s':float(E('SR',3))}
MS=int(E('MS',150)); MT=int(E('MT',80)); BK=int(E('BK',45))
s=socket.socket(socket.AF_CAN,socket.SOCK_RAW,socket.CAN_RAW); s.bind(('can0',))
tg={'t':0,'b':0,'s':0}; cu={'t':0.,'b':0.,'s':0.}; st={'v':0,'g':0,'rpm':0,'se':0}; run=[1]
T0=time.time(); LOG=open(os.path.expanduser('~/drive.log'),'a'); LOG.write('# start %s %s\n'%(time.strftime('%H:%M:%S'),' '.join(sys.argv[1:])))
def send(i,d):
    d=bytes(d); s.send(struct.pack('<IB3x8s',i,8,d+bytes([(i+sum(d))&255])))
def tx():
    nx=time.time(); n=0
    while run[0]:
        for k in cu: cu[k]+=max(-RT[k],min(RT[k],tg[k]-cu[k]))
        c=(n&15)<<4; n+=1
        t,b,a=int(round(cu['t'])),int(round(cu['b'])),int(round(cu['s']))&0xFFFF
        try: send(0xB1,[c|(1 if b else 0),b,0,0,0,0,0]); send(0xC4,[c,t,0,0,0,0,0]); send(0xD2,[c,a>>8,a&255,0,0,0,0])
        except OSError: pass
        nx+=.02; time.sleep(max(0,nx-time.time()))
def rx():
    i,n,d=struct.unpack('<IB3x8s',s.recv(16)); i&=0x7FF
    if i==0x1E0: st['v']=d[0]|d[1]<<8
    elif i==0x144: st['rpm']=(d[0]<<8|d[1])//4; st['g']=d[4]
    elif i==0x260: st['se']=struct.unpack('>h',d[:2])[0]
def show():
    sys.stdout.write('\r%6.1fs thr %2d brk %2d steer %+4d | v=%5.2f g=%d rpm=%4d echo=%+4d   '%(time.time()-T0,tg['t'],tg['b'],tg['s'],st['v']/100,st['g'],st['rpm'],st['se'])); sys.stdout.flush()
def log(): LOG.write('%.2f %d %d %d v=%d\n'%(time.time()-T0,tg['t'],tg['s'],tg['b'],st['v'])); LOG.flush()
def wait(sec,fd=None):
    end=time.time()+sec; ls=0
    while time.time()<end:
        r=select.select([s]+([fd] if fd is not None else []),[],[],.05)[0]
        if s in r: rx()
        if time.time()-ls>.2: show(); ls=time.time()
        if fd in r: return os.read(fd,8).decode(errors='replace')
def key(k):
    c=lambda v,lo,hi:max(lo,min(hi,v))
    if k in('w','\x1b[A'): tg['t']=c(tg['t']+4,0,MT); tg['b']=0
    elif k in('s','\x1b[B'): tg['t']=c(tg['t']-4,0,MT)
    elif k in('a','\x1b[D'): tg['s']=c(tg['s']+30,-MS,MS)
    elif k in('d','\x1b[C'): tg['s']=c(tg['s']-30,-MS,MS)
    elif k=='q': tg['s']=MS
    elif k=='e': tg['s']=-MS
    elif k=='c': tg['s']=0
    elif k in(' ','b'): tg['t']=0; tg['b']=BK
    elif k=='x': tg['t']=0; tg['b']=0
    elif k.isdigit(): tg['t']=c(int(k)*8,0,MT); tg['b']=0
    else: return k in('\x1b','\x03','Q')
    log()
threading.Thread(target=tx,daemon=True).start()
try:
    if len(sys.argv)>1 and sys.argv[1]=='r':
        for seg in sys.argv[2:]:
            t,a,b,sec=seg.split(','); tg['t'],tg['s'],tg['b']=int(t),int(a),int(b); log(); wait(float(sec))
    else:
        print('w/s throttle +-4 | 0-9 throttle=n*8 | a/d steer left/right 30 | q/e full left/right | c centre | SPACE brake | x coast | ESC quit')
        fd=sys.stdin.fileno(); old=termios.tcgetattr(fd); tty.setcbreak(fd)
        try:
            while True:
                k=wait(3600,fd)
                if k and any(key(x) for x in ([k] if k[0]=='\x1b' else k)): break
        finally: termios.tcsetattr(fd,termios.TCSADRAIN,old)
except KeyboardInterrupt: pass
tg['t']=0; tg['s']=0; tg['b']=BK; log(); wait(1.5); run[0]=0; time.sleep(.05); print('\nstopped')
```

**출력 원본: `work/candrive/cap_01_analysis_summary.txt`**

```text
(09:55 KST, 팀원이 팀 셸에서 a.py 실행한 출력의 핵심. 전체 출력은 스레드 메시지에 있음)
REF ids: 0B1 0C4 0D2 144 1A4 1E0 260 2F0 350 3E8 4C1 5D2 6A0
LIVE ids: 144 1A4 1E0 260 2F0 350 3E8 4C1 5D2 6A0
ONLY IN REF (driver ECU?): 0B1 0C4 0D2
모든 0B1/0C4/0D2: per=20.0ms dlc=8, b0 상위 니블 카운터, CHECKSUM: b7=idlo+sum
idle        0B1 b000000000000061   0C4 30000000000000f4   0D2 c000000000000092
acceleration 0C4 b1: 00 -> 03 -> 2a -> 50 (유지) -> 3a -> 13 -> 00   예: 6050000000000074
braking     0B1 b0 하위 니블 1 + b1: 09 -> 1f -> 2d (유지)  예: b12d00000000008f ; 0C4 b1 14 -> 00
forward     0C4 b1 14..1c ; 0D2 b1b2 = fffc..0004 (미세 조향)
left_turn   0C4 b1 10 ; 0D2 b1b2 0000 -> 0007 -> 0037 -> 0067 -> 0096 (유지) -> 0000   예: e000670000000019
right_turn  0C4 b1 10 ; 0D2 b1b2 0000 -> ffe9 -> ffb9 -> ff89 -> ff6a (유지) -> 0000   예: 60ffe9000000001a
기타: 1E0 b0b1(LE)=속도 추정, 144 b0b1/4=RPM 추정(idle 0BE0=760), 260 b0b1=조향 에코, 350 b1=제동 에코, 5D2=VIN ASCII
홈에 README.txt(1709 B) 있음: 아직 안 읽음
```
