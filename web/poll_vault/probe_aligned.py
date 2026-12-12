"""가설: 봇이 정각 경계(분/30초/10초)의 .000ms에 코드를 받는다. 최근 경계 몇 개만 확인(스윕 아님)."""
import time, sys
from pollvault import code_for_ms, token
now = int(time.time())
step = int(sys.argv[1]) if len(sys.argv) > 1 else 30
cands = [(now // step - k) * step * 1000 for k in range(0, 8)]
for ms in cands:
    c = code_for_ms(ms)
    st, body = token(c)
    print(time.strftime("%H:%M:%S", time.gmtime(ms / 1000)), c, st, body, flush=True)
    time.sleep(0.5)
