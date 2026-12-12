import sys, hashlib, itertools, calendar, time
from common import *
toks,keys=load(sys.argv[1]); Q=keys['CPO-LEGACY-01']
L=[t for t in toks if t['iss']=='CPO-LEGACY-01']
S=[(int(t['sig'][:64],16),int(t['sig'][64:],16),z(t),t) for t in L]
def chk(d):
    d%=n
    return d and mul(d,G)==Q
found=None
# candidate k guesses from message fields
for r,s,zz,t in S:
    ts=calendar.timegm(time.strptime(t['exp'],'%Y-%m-%dT%H:%M:%SZ'))
    cands={'z':zz,'sid':int(t['sid'],16),'exp':ts,'kwh':t['kwh'],'sha_sid':int(hashlib.sha256(t['sid'].encode()).hexdigest(),16),'sha_sid_raw':int(hashlib.sha256(bytes.fromhex(t['sid'])).hexdigest(),16)}
    for nm,k in cands.items():
        d=(s*k-zz)*pow(r,-1,n)%n
        if chk(d): print('FOUND k=',nm,hex(d)); found=d
    break
# k_j = k_i + delta for small delta, any pair
for (r1,s1,z1,_),(r2,s2,z2,_) in itertools.permutations(S,2):
    for delta in range(-3,4):
        # s1 k = z1 + r1 d ; s2 (k+delta) = z2 + r2 d
        # k = (z1 + r1 d)/s1 ; s2 (z1+r1 d)/s1 + s2 delta = z2 + r2 d
        A=(s2*r1*pow(s1,-1,n)-r2)%n; B=(z2-s2*z1*pow(s1,-1,n)-s2*delta)%n
        if A==0: continue
        d=B*pow(A,-1,n)%n
        if mul(d,G)[0]==Q[0]: print('FOUND delta',delta,hex(d)); found=d; break
    if found: break
print('done',found)
