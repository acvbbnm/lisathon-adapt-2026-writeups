# Patience 풀이: 접속 1회, README 공식으로 PIN 계산, PoW 1회, 제출 1회.
# pin = int.from_bytes(sha256(bytes.fromhex(seed) + b"ADAPT-UNLOCK-v1"), "big") % 1000000, 6자리 0패딩
import socket, sys, time, re, hashlib

HOST, PORT = "54.180.3.100", 32501

def rd(s, wait=4):
    s.settimeout(wait); buf = b""
    while True:
        try:
            d = s.recv(4096)
            if not d: return buf, True
            buf += d
            if buf.rstrip().endswith(b"<nonce> <pin>"): return buf, False
        except socket.timeout: return buf, False

def pow_solve(prefix, bits):
    n = 0
    while True:
        if int.from_bytes(hashlib.sha256((prefix + str(n)).encode()).digest(), "big") >> (256 - bits) == 0:
            return n
        n += 1

def pin_from_seed(seed_hex):
    d = hashlib.sha256(bytes.fromhex(seed_hex) + b"ADAPT-UNLOCK-v1").digest()
    return f"{int.from_bytes(d, 'big') % 1000000:06d}"

out = open("cap/05_submit.txt", "wb")
def log(b):
    if isinstance(b, str): b = b.encode()
    out.write(b); out.flush(); sys.stdout.buffer.write(b); sys.stdout.flush()

s = socket.create_connection((HOST, PORT), timeout=10)
log(time.strftime("%Y-%m-%dT%H:%M:%SZ\n", time.gmtime()))
buf, closed = rd(s); log(b"<<BANNER>>\n" + buf)
seed = re.search(rb"session_seed=([0-9a-f]{32})", buf).group(1).decode()
bits = int(re.search(rb"pow_bits=(\d+)", buf).group(1))
prefix = re.findall(rb"pow_prefix=([0-9a-f]+)", buf)[-1].decode()
pin = pin_from_seed(seed)
t = time.time(); n = pow_solve(prefix, bits)
log(f"\n# seed={seed} pin={pin} prefix={prefix} nonce={n} pow {time.time()-t:.1f}s\n>> {n} {pin}\n")
s.sendall(f"{n} {pin}\n".encode())
buf, closed = rd(s, 8); log(buf)
s.close(); out.close()
