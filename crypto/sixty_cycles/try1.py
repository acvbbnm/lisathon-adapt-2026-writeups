import sys; sys.path.insert(0, 'scripts')
import model, zcv, numpy as np
ts, fs = model.load()
v = zcv.parse('files/sixty_cycles/maint.zcv')
seen = set(); base = 1794848300.0
for mode in ['linear', 'step']:
    for shift in [-1.0, -0.5, 0.0, 0.5]:
        for T0 in np.arange(52.5, 55.0, 0.005):
            x, b = model.windows(ts, fs, base + T0, mode, shift=shift)
            seq = tuple(int(np.floor(xx)) for xx in x)
            if seq in seen: continue
            seen.add(seq)
            ok, pt = zcv.open_with_samples(seq, v)
            if ok:
                print('FOUND', mode, shift, T0, seq, pt); sys.exit()
print('distinct', len(seen))
