# Break Glass writeup

| 항목 | 내용 |
|---|---|
| 분야 / 점수 | med / crypto-forensics, 492점 |
| 플래그 | `LISATHON{0ld_b4ckups_m4k3_g00d_kn0wn_pl41nt3xt}` |
| 플랫폼 제출 결과 | 오답 처리 없음 (팀원 확인, 12-12 10:54 KST: 제출한 플래그 중 오답 처리된 것이 없음). 풀이 당시 확인: 제출은 팀 |
| 풀이 기록 원본 | `work/break_glass/` (notes.md, scripts/, cap/) |

## 핵심 원리
랜섬웨어(.lk9)의 키스트림은 64비트 LCG(`state = A*state + C mod 2^64`)의 상위 16비트를 스텝마다 2바이트씩 내보낸 것이다. A, C는 빌드 공통이고 초기 state만 파일마다 다르다. 백업에 남은 옛 버전 파일이 알려진 평문(known plaintext)이 되고, 상위 비트만 내보내는 LCG는 곱수를 몰라도 Stern 공격(격자)으로 A가 복구된다. 원장은 추가 전용 로그라 옛 버전이 현재 파일의 앞부분과 같으므로, 키스트림을 이어 만들어 백업에 없는 꼬리 부분을 복호화한다.

## 주어진 것
`share/` (잠긴 파일 13개), `backup/` (journal.wal + 청크 91개), `TRIAGE_NOTE.md` (락커 구조), `NBK_FORMAT.md` (백업 포맷). 목표는 잠긴 `ward7/breakglass_ledger.log`의 **현재** 버전에 적힌 마스터 오버라이드 문구.

## 풀이 단계
1. **WAL 파싱** (`scripts/wal.py`): 스냅샷 1(11-12), 2(11-13)는 commit, 스냅샷 3(11-14)은 commit 없이 잘려 있고 원장 레코드가 없다. 원장은 스냅샷 1(25,550바이트), 2(25,923바이트)에만 있다.
2. **복원** (`scripts/restore.py`): 고아 청크 0개. 현재 원장의 청크는 백업에 없다. 잠긴 현재 원장은 27,462바이트로 스냅샷 2보다 1,539바이트 길고, 백업본에는 문구 관련 줄이 없다. 따라서 백업은 답이 아니라 알려진 평문이다.
3. **키스트림 구조**: 평문을 아는 구간에서 h_k = (잠긴 본문 XOR 평문)의 2바이트 = state의 상위 16비트. 연속 상태의 차 D_k는 `D_{k+1} = A*D_k (mod 2^64)`를 만족해 C가 사라진다.
4. **A 복구: Stern 공격** (`scripts/findA.py`): `pharmacy/cabinet_sync.hl7`(스냅샷 2 평문 길이 = 잠긴 파일 길이)의 출력 차분으로 격자를 만들어 LLL로 Σλ_i V_i = 0 인 작은 정수 λ를 찾으면, 다항식 Σλ_i x^i 가 x=A에서 0 (mod 2^64)이다. 다항식 18개의 공통 근을 하위 비트부터 올려 찾았다. fpylll 설치가 실패해 sympy의 `DomainMatrix.lll()`을 썼다.
   - 결과: `A = 0x4a22025dad23b855` (후보 1개, 약 9초)
5. **검증** (`scripts/check.py`, `state.py`): 다른 파일 5개(cabinet_sync, roster_nov.xlsx, ct_head.pdf, handover_notes.docx, mar_2026-11-13.csv)의 수천 스텝이 모순 없이 맞았다. C는 유일하게 정하지 않았다(차분 합으로 상태를 생성하므로 필요 없음).
6. **현재 원장 복호화** (`scripts/ledger.py`): 스냅샷 2 본문(헤더 78바이트 뒤)이 현재 파일의 같은 위치와 같다고 가정 → 오프셋 78부터 12,922스텝의 키스트림이 전부 LCG와 일치해 가정이 확인됐다. 키스트림을 연장해 꼬리를, 역방향(A의 역원)으로 헤더를 복호화했다.
   - 217번째 줄: `2026-11-15T14:09:15+09:00 | dr.lee.mk | MRN 27405162 | PACU | master override phrase rotated to LISATHON{0ld_b4ckups_m4k3_g00d_kn0wn_pl41nt3xt} | OTP 638-848-486`

## 재현
```
pip install sympy
bash scripts/solve.sh evidence.zip <빈 폴더>
```

## 검증
- 복호화한 원장 헤더가 `entries=0219`이고 실제 항목 219줄, 마지막 줄 시각 일치, 비ASCII 바이트 0개.
- s_0 구간의 양 끝값으로 각각 복호화한 결과가 바이트 단위로 같다(모호성 없음).
- 교체 줄은 스냅샷 2 이후에 추가된 꼬리에만 있고 원장 전체에 하나뿐이다. LISATHON 문자열은 1건.
- solve.sh로 처음부터 다시 돌려 같은 플래그 확인 (`cap/04_rerun.txt`).

## 풀이 스크립트 (원본 그대로)

**스크립트: `work/break_glass/scripts/solve.sh`**

```bash
#!/bin/bash
# Break Glass end-to-end. usage: solve.sh <evidence.zip> <empty work dir>
# needs: python3 + sympy (pip install sympy). Scripts live next to this file; evidence is only read as data.
set -e
S="$(cd "$(dirname "$0")" && pwd)"; ZIP="$1"; T="$2"
mkdir -p "$T/ev" "$T/out"
unzip -q -o "$ZIP" -d "$T/ev"
EV="$T/ev/evidence"
python3 -I "$S/wal.py" "$EV" | tail -12                                   # 1. journal: snapshot 3 has no commit and no ledger record
python3 -I "$S/restore.py" "$EV" "$T/out"                                 # 2. restore committed snapshots, list orphan chunks
A=$(python3 -I "$S/findA.py" "$EV" "$T/out" pharmacy/cabinet_sync.hl7 snap2 40 10 | tee /dev/stderr | grep -o "0x[0-9a-f]*" | tail -1)   # 3. Stern lattice attack -> multiplier A
python3 -I "$S/check.py" "$EV" "$T/out" "$A"                              # 4. A is consistent with 5 other known-plaintext files
python3 -I "$S/ledger.py" "$EV" "$T/out" "$A" "$T/out/ledger_current.log" | tail -8   # 5. extend keystream, decrypt current ledger
grep -a -o "LISATHON{[^}]*}" "$T/out/ledger_current.log"
```

**스크립트: `work/break_glass/scripts/ks.py`**

```python
# keystream helpers
import struct, os
def locked(ev, path):
    d = open(f'{ev}/share/{path}.lk9','rb').read()
    assert d[:4]==b'LK9\x01'; n=struct.unpack_from('<Q',d,4)[0]; body=d[12:]; assert len(body)==n
    return body
def hs(body, plain, start=0):
    # 16-bit outputs h_k = top16(state after step k+1), from even offset `start`
    assert start%2==0
    n=min(len(body),len(plain)); out=[]
    for i in range(start, n-1, 2):
        out.append(((body[i]^plain[i])<<8)|(body[i+1]^plain[i+1]))
    return out
```

**스크립트: `work/break_glass/scripts/wal.py`**

```python
import sys, struct, zlib, hashlib, os, json
ev = sys.argv[1]
d = open(ev+'/backup/journal.wal','rb').read()
print('len', len(d), d[:8])
p = 8; recs=[]
while p < len(d):
    if d[p] != 0xB7:
        print('bad magic at', p, d[p:p+16].hex()); 
        # resync
        q = d.find(b'\xb7', p+1); print(' next b7 at', q); 
        if q<0: break
        p=q; continue
    if p+6 > len(d): print('trunc hdr at', p); break
    t = d[p+1]; ln = struct.unpack_from('<I', d, p+2)[0]
    pay = d[p+6:p+6+ln]
    if p+6+ln+4 > len(d): print('truncated rec at', p, 'type', t, 'len', ln, 'have', len(d)-p-6, pay[:80]); recs.append((p,t,pay,False)); break
    crc = struct.unpack_from('<I', d, p+6+ln)[0]
    ok = zlib.crc32(pay)==crc
    recs.append((p,t,pay,ok))
    p += 6+ln+4
import time
for (p,t,pay,ok) in recs:
    if t==1:
        sid,ut = struct.unpack_from('<II',pay); print(p,'BEGIN',sid,ut,time.strftime('%Y-%m-%d %H:%M:%S',time.gmtime(ut)),ok)
    elif t==3:
        print(p,'COMMIT',struct.unpack_from('<I',pay)[0],ok)
    elif t==2:
        pl = struct.unpack_from('<H',pay)[0]; path=pay[2:2+pl]
        try:
            size,mt,cc = struct.unpack_from('<QII',pay,2+pl)
            ids=[pay[2+pl+16+10*i:2+pl+26+10*i].hex() for i in range(cc)]
            have=sum(os.path.exists(f'{ev}/backup/store/{i[:2]}/{i}.chk') for i in ids)
            print(p,'FILE',path,size,time.strftime('%m-%d %H:%M:%S',time.gmtime(mt)),cc,'have',have,ok, 'extra', len(pay)-(2+pl+16+10*cc))
        except Exception as e: print(p,'FILE?',path,len(pay),e,ok)
    else: print(p,'type',t,len(pay),ok,pay[:60])
```

**스크립트: `work/break_glass/scripts/restore.py`**

```python
import sys, struct, zlib, hashlib, os, glob
ev = sys.argv[1]; out = sys.argv[2]
d = open(ev+'/backup/journal.wal','rb').read()
p=8; snap=None; files=[]; ref=set()
while p+6 <= len(d):
    t=d[p+1]; ln=struct.unpack_from('<I',d,p+2)[0]; pay=d[p+6:p+6+ln]
    if t==1: snap=struct.unpack_from('<I',pay)[0]
    if t==2:
        pl=struct.unpack_from('<H',pay)[0]; path=pay[2:2+pl].decode()
        size,mt,cc=struct.unpack_from('<QII',pay,2+pl)
        ids=[pay[2+pl+16+10*i:2+pl+26+10*i] for i in range(cc)]
        ids=[i.hex() for i in ids if len(i)==10]
        files.append((snap,path,size,mt,cc,ids)); ref.update(ids)
    p+=6+ln+4
def chunk(i):
    f=f'{ev}/backup/store/{i[:2]}/{i}.chk'
    if not os.path.exists(f): return None
    raw=zlib.decompress(open(f,'rb').read())
    assert hashlib.sha256(raw).hexdigest()[:20]==i, i
    return raw
for snap,path,size,mt,cc,ids in files:
    parts=[chunk(i) for i in ids]
    if None in parts or len(ids)!=cc: print('INCOMPLETE',snap,path,[i for i,c in zip(ids,parts) if c is None], len(ids),cc); continue
    data=b''.join(parts); assert len(data)==size,(path,len(data),size)
    o=f'{out}/snap{snap}/{path}'; os.makedirs(os.path.dirname(o),exist_ok=True); open(o,'wb').write(data)
allc=sorted(os.path.basename(f)[:-4] for f in glob.glob(ev+'/backup/store/*/*.chk'))
orph=[i for i in allc if i not in ref]
print('chunks',len(allc),'referenced',len(ref),'orphans',len(orph))
os.makedirs(out+'/orphans',exist_ok=True)
for i in orph:
    try:
        raw=chunk(i)
    except Exception as e:
        print('ERR',i,e); continue
    open(f'{out}/orphans/{i}.bin','wb').write(raw)
    print(i,len(raw),raw[:70])
```

**스크립트: `work/break_glass/scripts/check.py`**

```python
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ks import locked, hs
from state import recover, M
ev,out=sys.argv[1],sys.argv[2]; A=int(sys.argv[3],16)
for snap,path in [('snap2','pharmacy/cabinet_sync.hl7'),('snap2','ward7/roster_nov.xlsx'),('snap2','radiology/protocols/ct_head.pdf'),('snap2','ward7/handover_notes.docx'),('snap2','ward7/mar_2026-11-13.csv')]:
    P=open(f'{out}/{snap}/{path}','rb').read(); B=locked(ev,path)
    try:
        lo,hi,D0=recover(hs(B,P),A)
    except Exception as e: print(path,'FAIL',e); continue
    C=(lo+D0-A*lo)%M; C2=(hi+D0-A*hi)%M
    print(path,'n=',len(P)//2,'s0 range width',hi-lo,'C lo/hi',hex(C),hex(C2))
```

**스크립트: `work/break_glass/scripts/findA.py`**

```python
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ks import locked, hs
from sympy.polys.matrices import DomainMatrix
from sympy import ZZ
ev, out = sys.argv[1], sys.argv[2]
path = sys.argv[3]; snap = sys.argv[4]
n = int(sys.argv[5]); t = int(sys.argv[6]); off=int(sys.argv[7]) if len(sys.argv)>7 else 0
P = open(f'{out}/{snap}/{path}','rb').read(); B = locked(ev, path)
print(path, len(P), len(B))
h = hs(B, P)
def center(x):
    x %= 1<<16
    return x-(1<<16) if x>=1<<15 else x
Y = [center(h[i+1]-h[i]) for i in range(len(h)-1)]
def polys(off):
    K = 1<<20
    rows=[]
    for i in range(n):
        rows.append([K*Y[off+i+k] for k in range(t)] + [1 if j==i else 0 for j in range(n)])
    M = DomainMatrix(rows,(n,n+t),ZZ).lll().to_Matrix().tolist()
    res=[]
    for r in M:
        if all(x==0 for x in r[:t]) and any(r[t:]):
            res.append([int(x) for x in r[t:]])
    return res
ps=[]
for o in (off, off+200, off+500):
    p=polys(o); print('offset',o,'vectors',len(p),'max coef',max(max(abs(c) for c in q) for q in p[:6]))
    ps += p[:6]
M64=(1<<64)-1
def ev_(q,a,mod):
    r=0
    for c in reversed(q): r=(r*a+c)%mod
    return r
cands=[1]  # A odd
for k in range(1,64):
    mod=1<<(k+1); nc=[]
    for a in cands:
        for b in (a, a|(1<<k)):
            if all(ev_(q,b,mod)==0 for q in ps): nc.append(b)
    cands=nc
    if len(cands)>5000: print('explode at bit',k,len(cands)); break
    if not cands: print('no candidates at bit',k); break
print('candidates',len(cands)); print([hex(a) for a in cands[:20]])
```

**스크립트: `work/break_glass/scripts/state.py`**

```python
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ks import locked, hs
from sympy.polys.matrices import DomainMatrix
from sympy import ZZ
M = 1<<64
def center(x, bits=16):
    x %= 1<<bits
    return x-(1<<bits) if x>=1<<(bits-1) else x
def recover(h, A, k=14):
    """h: consecutive 16-bit outputs (top16 of states s_0..). Returns (s0_lo, s0_hi, D0): range of full s_0 and exact D_0=s_1-s_0."""
    Y = [center(h[i+1]-h[i]) for i in range(k)]
    T = [(y<<48) for y in Y]
    # lattice: (1,A,...,A^(k-1)) and M*e_i ; embedding CVP
    pw = [pow(A,i,M) for i in range(k)]
    W = 1<<48
    rows = [pw+[0]] + [[M if j==i else 0 for j in range(k)]+[0] for i in range(1,k)] + [T+[W]]
    R = DomainMatrix(rows,(k+1,k+1),ZZ).lll().to_Matrix().tolist()
    D0=None
    for r in R:
        r=[int(x) for x in r]
        if abs(r[-1])==W:
            sg = 1 if r[-1]==W else -1
            # r = sg*(T - v)  -> v0 = T0 - sg*r0
            D0 = (T[0]-sg*r[0])%M
            if all(abs(x)<(1<<49) for x in r[:-1]): break
    assert D0 is not None
    # verify on whole stream + interval for low 48 bits of s_0
    lo, hi = 0, (1<<48)
    S=0; D=D0; base=h[0]<<48
    for i in range(len(h)):
        r = (base + S - (h[i]<<48)) % M
        if r < (1<<48): hi = min(hi, (1<<48)-r)
        elif r > M-(1<<48): lo = max(lo, M-r)
        else: raise ValueError(f'inconsistent at output {i}')
        S=(S+D)%M; D=(D*A)%M
    assert lo<hi, (lo,hi)
    return base+lo, base+hi-1, D0
def gen(s0, D0, A, back, fwd):
    """states s_{-back} .. s_{fwd-1} given s_0 and D_0"""
    Ainv = pow(A,-1,M)
    out=[s0]; s=s0; D=D0
    pre=[]; sb=s0; Db=D0
    for _ in range(back):
        Db=(Db*Ainv)%M; sb=(sb-Db)%M; pre.append(sb)
    for _ in range(fwd-1):
        s=(s+D)%M; D=(D*A)%M; out.append(s)
    return pre[::-1]+out
```

**스크립트: `work/break_glass/scripts/ledger.py`**

```python
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ks import locked, hs
from state import recover, gen, M
ev,out,dst=sys.argv[1],sys.argv[2],sys.argv[4]; A=int(sys.argv[3],16)
path='ward7/breakglass_ledger.log'
P=open(f'{out}/snap2/{path}','rb').read(); B=locked(ev,path)
hl=P.index(b'\n')+1; start=hl+(hl%2)
print('old len',len(P),'locked len',len(B),'header len',hl,'known keystream from offset',start)
h=hs(B,P,start)
lo,hi,D0=recover(h,A)
print('known outputs',len(h),'all consistent; s0 window width',hi-lo)
res=[]
for s0 in (lo,hi):
    back=start//2; total=(len(B)+1)//2
    st=gen(s0,D0,A,back,total-back)
    ksb=bytearray()
    for s in st: ksb+=bytes([(s>>56)&255,(s>>48)&255])
    res.append(bytes(b^k for b,k in zip(B,ksb)))
print('lo/hi decrypt identical:',res[0]==res[1], [i for i in range(len(B)) if res[0][i]!=res[1][i]][:10])
pt=res[0]
print('prefix (after header) equals snap2 body:', pt[hl:len(P)]==P[hl:])
open(dst,'wb').write(pt)
print(pt[:hl].decode('utf-8','replace'))
print(pt[len(P)-110:].decode('utf-8','replace'))
```

**출력 원본: `work/break_glass/cap/04_rerun.txt`**

```text
INCOMPLETE 3 admin/downtime_procedure.pdf [] 5 6
chunks 91 referenced 91 orphans 0
pharmacy/cabinet_sync.hl7 20589 20589
offset 0 vectors 30 max coef 14
offset 200 vectors 30 max coef 12
offset 500 vectors 30 max coef 13
candidates 1
['0x4a22025dad23b855']
pharmacy/cabinet_sync.hl7 n= 10294 s0 range width 52225845494 C lo/hi 0xe07349e47871d231 0x7024ecda0f859179
ward7/roster_nov.xlsx n= 9895 s0 range width 31009062963 C lo/hi 0x3fa36e139157759 0xd93aefb2b918be9d
radiology/protocols/ct_head.pdf n= 7627 s0 range width 50825377185 C lo/hi 0x7175130149902a81 0x62eafe7dc501d9ad
ward7/handover_notes.docx n= 2670 s0 range width 295738715758 C lo/hi 0xa5656708138900a1 0x9b3f35de196eb489
ward7/mar_2026-11-13.csv n= 3134 s0 range width 170350298300 C lo/hi 0x140870538492bdd1 0xce1d81334d451021
2026-11-15T03:57:34+09:00 | dr.seo.jw   | MRN 68810474 | PACU  | pharmacy cabinet offline, manual override | OTP 917-048-135
2026-11-15T05:07:32+09:00 | dr.choi.yr  | MRN 82210966 | ER-3  | imaging needed before consent could be recorded | OTP 022-055-002
2026-11-15T08:55:09+09:00 | rn.jung.he  | MRN 14275753 | PACU  | post-op bleed, surgeon scrubbed in | OTP 546-229-423
2026-11-15T14:09:15+09:00 | dr.lee.mk   | MRN 27405162 | PACU  | master override phrase rotated to LISATHON{0ld_b4ckups_m4k3_g00d_kn0wn_pl41nt3xt} | OTP 638-848-486
2026-11-15T15:13:19+09:00 | dr.lee.mk   | MRN 01894083 | W7-04 | transfer in, no assigned clinician yet | OTP 724-152-461
2026-11-15T19:16:00+09:00 | rn.park.jh  | MRN 85659109 | W7-12 | code blue, chart locked by another session | OTP 892-681-800
2026-11-15T22:41:09+09:00 | dr.seo.jw   | MRN 35465670 | ER-3  | medication reconciliation during downtime | OTP 057-660-840

LISATHON{0ld_b4ckups_m4k3_g00d_kn0wn_pl41nt3xt}
```
