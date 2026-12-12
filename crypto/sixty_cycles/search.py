import sys, struct, hashlib, math, time
sys.path.insert(0, 'scripts')
import model, zcv, numpy as np
ts, fs = model.load()
v = zcv.parse('files/sixty_cycles/maint.zcv')
H = lambda b: hashlib.sha256(b).digest()
cr = struct.pack('<I', v['created']); body = v['body']; MAC = v['mac']
def leaf(h):
    pk = H(h + cr + b'dk'); mk = H(pk + b'mac')
    k = mk + b'\0'*32
    inner = H(bytes(a ^ 0x36 for a in k) + body)
    return H(bytes(a ^ 0x5c for a in k) + inner) == MAC
delta = float(sys.argv[1]) if len(sys.argv) > 1 else 0.08
done = set()  # (tuple of candidate sets) dedupe
nleaf = 0; t = time.time()
h0 = zcv.chain_start()
def dfs(h, i, C, pre):
    global nleaf
    if i == 64:
        nleaf += 1
        if leaf(h):
            print('FOUND', pre); seq = pre
            ok, pt = zcv.open_with_samples(seq, v); print(ok, pt); open('found.txt','w').write(repr(seq)+'\n'+repr(pt)+'\n'); sys.exit(0)
        return
    for s in C[i]:
        dfs(H(h + struct.pack('<HB', s, i)), i+1, C, pre + [s])
base = 1794848300.0
for mode in ['linear', 'step']:
    for shift in [0.0, -0.5, -1.0, 0.5]:
        for T0 in np.arange(53.0, 54.2, 0.01):
            x, b = model.windows(ts, fs, base + T0, mode, shift=shift)
            C = tuple(tuple(sorted({int(math.floor(xx - delta)), int(math.floor(xx + delta))})) for xx in x)
            if C in done: continue
            done.add(C)
            dfs(h0, 0, C, [])
        print(mode, shift, 'sets', len(done), 'leaves', nleaf, round(time.time()-t,1), flush=True)
print('not found')
