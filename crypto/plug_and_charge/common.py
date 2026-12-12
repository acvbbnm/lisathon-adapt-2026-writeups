import json, hashlib
p=0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
a=p-3
b=0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b
n=0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
G=(0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296,0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5)
def add(P,Q):
    if P is None: return Q
    if Q is None: return P
    if P[0]==Q[0] and (P[1]+Q[1])%p==0: return None
    if P==Q: l=(3*P[0]*P[0]+a)*pow(2*P[1],-1,p)%p
    else: l=(Q[1]-P[1])*pow(Q[0]-P[0],-1,p)%p
    x=(l*l-P[0]-Q[0])%p
    return (x,(l*(P[0]-x)-P[1])%p)
def mul(k,P):
    R=None
    while k:
        if k&1: R=add(R,P)
        P=add(P,P); k>>=1
    return R
def msg(t):
    return "\n".join(["v2g.auth.v1",f"iss={t['iss']}",f"evse={t['evse']}",f"emaid={t['emaid']}",f"kwh={t['kwh']}",f"exp={t['exp']}",f"sid={t['sid']}"]).encode()
def z(t): return int.from_bytes(hashlib.sha256(msg(t)).digest(),'big')%n
def pub(h): h=bytes.fromhex(h); return (int.from_bytes(h[1:33],'big'),int.from_bytes(h[33:],'big'))
def verify(t,Q):
    r=int(t['sig'][:64],16); s=int(t['sig'][64:],16)
    if not(0<r<n and 0<s<n): return False
    w=pow(s,-1,n); R=add(mul(z(t)*w%n,G),mul(r*w%n,Q))
    return R is not None and R[0]%n==r
def load(d):
    toks=[json.loads(l) for l in open(d+'/tokens.jsonl') if l.strip()]
    keys={k:pub(v) for k,v in json.load(open(d+'/cpo_pubkeys.json')).items()}
    return toks,keys
