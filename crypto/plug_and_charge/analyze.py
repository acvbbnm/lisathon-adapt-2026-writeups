import sys
from common import *
toks,keys=load(sys.argv[1])
from collections import Counter
print(Counter(t['iss'] for t in toks))
for t in toks:
    r=int(t['sig'][:64],16); s=int(t['sig'][64:],16)
    print(t['iss'][:8], verify(t,keys[t['iss']]), r.bit_length(), s.bit_length(), t['sig'][:16], t['sid'], t['exp'], sorted(t.keys())==sorted(['emaid','evse','exp','iss','kwh','sid','sig']))
rs=Counter(t['sig'][:64] for t in toks); print('dup r:',[k for k,v in rs.items() if v>1])
