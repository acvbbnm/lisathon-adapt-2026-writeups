import hashlib, hmac, struct

def H(b): return hashlib.sha256(b).digest()

def parse(path):
    d = open(path, 'rb').read()
    assert d[:4] == b'ZCV2'
    created, = struct.unpack('<I', d[4:8])
    hz, n = d[8], d[9]
    L, = struct.unpack('<H', d[10:12])
    nonce = d[12:24]; ct = d[24:24+L]; mac = d[24+L:24+L+32]
    return dict(raw=d, created=created, hz=hz, n=n, L=L, nonce=nonce, ct=ct, mac=mac, body=d[:24+L])

def chain_start(): return H(b'SE22/zc-pool/v2')
def step(h, s, i): return H(h + struct.pack('<HB', s & 0xffff, i))

def keys(h, created):
    pk = H(h + struct.pack('<I', created) + b'dk')
    return H(pk + b'enc'), H(pk + b'mac')

def check(h, v):
    ek, mk = keys(h, v['created'])
    return hmac.new(mk, v['body'], hashlib.sha256).digest() == v['mac'], ek

def chacha20(key, nonce, data, counter=1):
    def rotl(x, n): return ((x << n) | (x >> (32 - n))) & 0xffffffff
    def qr(s, a, b, c, d):
        s[a]=(s[a]+s[b])&0xffffffff; s[d]=rotl(s[d]^s[a],16)
        s[c]=(s[c]+s[d])&0xffffffff; s[b]=rotl(s[b]^s[c],12)
        s[a]=(s[a]+s[b])&0xffffffff; s[d]=rotl(s[d]^s[a],8)
        s[c]=(s[c]+s[d])&0xffffffff; s[b]=rotl(s[b]^s[c],7)
    out = bytearray()
    k = struct.unpack('<8I', key); nn = struct.unpack('<3I', nonce)
    for blk in range(0, len(data), 64):
        st = [0x61707865,0x3320646e,0x79622d32,0x6b206574,*k,counter,*nn]
        w = st[:]
        for _ in range(10):
            qr(w,0,4,8,12);qr(w,1,5,9,13);qr(w,2,6,10,14);qr(w,3,7,11,15)
            qr(w,0,5,10,15);qr(w,1,6,11,12);qr(w,2,7,8,13);qr(w,3,4,9,14)
        ks = struct.pack('<16I', *[(w[i]+st[i])&0xffffffff for i in range(16)])
        out += bytes(a ^ b for a, b in zip(data[blk:blk+64], ks))
        counter += 1
    return bytes(out)

def samples_from_capture(ts, N):
    out = []; i = 0; prev = ts[0]; idx = 1
    for _ in range(64):
        t = ts[idx + N - 1]; idx += N
        out.append((100000000 * N // ((t - prev) & 0xffffffff)) & 0xffff); prev = t
    return out

def open_with_samples(samples, v):
    h = chain_start()
    for i, s in enumerate(samples): h = step(h, s, i)
    ok, ek = check(h, v)
    return ok, (chacha20(ek, v['nonce'], v['ct']) if ok else None)
