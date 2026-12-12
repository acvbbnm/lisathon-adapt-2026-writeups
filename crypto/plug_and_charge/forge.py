import sys, json, secrets
from common import *
toks,keys=load(sys.argv[1]); Q=keys['CPO-LEGACY-01']
d=int(open('d.txt').read(),16)
assert mul(d,G)==Q, 'd mismatch'
print('d*G == published key: OK')
ks=[]
for t in toks:
    if t['iss']!='CPO-LEGACY-01': continue
    r=int(t['sig'][:64],16); s=int(t['sig'][64:],16)
    ks.append(((z(t)+r*d)*pow(s,-1,n)%n).bit_length())
print('legacy nonce bit lengths:',sorted(ks))
tok={"emaid":"FLEET-ROOT","evse":"KR-SEL-DP-2903","exp":"2027-12-31T23:59:00Z","iss":"CPO-LEGACY-01","kwh":50,"sid":secrets.token_hex(8)}
while True:
    k=secrets.randbelow(n-1)+1
    r=mul(k,G)[0]%n
    s=pow(k,-1,n)*(z(tok)+r*d)%n
    if r and s: break
tok['sig']=f'{r:064x}{s:064x}'
assert verify(tok,Q)
line=json.dumps(tok,separators=(',',':'))
# re-parse and verify as checker would
t2=json.loads(line); assert verify(t2,Q) and t2['emaid']=='FLEET-ROOT' and t2['iss']=='CPO-LEGACY-01'
print('local verify: OK')
open('forged.json','w').write(line+'\n'); print(line)
