import sys, json
sys.path.insert(0,'/w')
from common import *
from fpylll import IntegerMatrix, LLL, BKZ
toks,keys=load('/h'); Q=keys['CPO-LEGACY-01']
L=[t for t in toks if t['iss']=='CPO-LEGACY-01']
S=[(int(t['sig'][:64],16),int(t['sig'][64:],16),z(t)) for t in L]
def ok(d):
    d%=n
    if d==0: return False
    P=mul(d,G); return P==Q
def attack(T,U,kbits,m):
    # k_i = T_i d + U_i mod n, |k_i| < 2^kbits ; scale to integers
    B=2**kbits
    T=T[:m]; U=U[:m]
    M=IntegerMatrix(m+2,m+2)
    for i in range(m): M[i,i]=n*n
    for i in range(m): M[m,i]=T[i]*n; M[m+1,i]=U[i]*n
    M[m,m]=B; M[m+1,m+1]=B*n
    if m>30: BKZ.reduction(M,BKZ.Param(20))
    else: LLL.reduction(M)
    for row in M:
        for sign in (1,-1):
            cand=sign*row[m]//B
            for d in (cand%n,(-cand)%n):
                if ok(d): return d
    return None
def go(mode,l):
    T=[];U=[]
    for r,s,zz in S:
        si=pow(s,-1,n)
        t=r*si%n; u=zz*si%n
        if mode=='lsb':
            inv=pow(2**l,-1,n); t=t*inv%n; u=u*inv%n
        T.append(t); U.append(u)
    kb=256-l
    if mode=='msb_shared':
        # k_i - k_0 small
        T=[(T[i]-T[0])%n for i in range(1,len(T))]; U=[(U[i]-U[0])%n for i in range(1,len(U))]
    m=min(len(T), max(4,int(256/max(l,1)*1.3)+2))
    return attack(T,U,kb,m)
for l in [128,96,64,48,40,32,24,20,16,14,12,10,8]:
    for mode in ['msb','lsb','msb_shared']:
        d=go(mode,l)
        print(mode,l,bool(d),flush=True)
        if d:
            print('D',hex(d)); open('/w/d.txt','w').write(hex(d)); sys.exit()
