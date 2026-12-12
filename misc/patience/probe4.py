# 1회 접속: 유효한 PoW + PIN 자리에 'info'/'help' (6자리 PIN 아님). PoW 인코딩 확인과 숨은 명령 탐색용
import socket, sys, time, re, hashlib
def rd(s, wait=4):
    s.settimeout(wait); buf=b""
    while True:
        try:
            d=s.recv(4096)
            if not d: return buf, True
            buf+=d
            if buf.rstrip().endswith(b"<nonce> <pin>"): return buf, False
        except socket.timeout: return buf, False
def pow_solve(prefix,bits):
    n=0
    while True:
        if int.from_bytes(hashlib.sha256((prefix+str(n)).encode()).digest(),"big")>>(256-bits)==0: return n
        n+=1
out=open("cap/04_pow_info.txt","wb")
def log(b):
    if isinstance(b,str): b=b.encode()
    out.write(b); out.flush(); sys.stdout.buffer.write(b); sys.stdout.flush()
s=socket.create_connection(("54.180.3.100",32501),timeout=10)
log(time.strftime("%Y-%m-%dT%H:%M:%SZ\n",time.gmtime()))
buf,closed=rd(s); log(b"<<BANNER>>\n"+buf)
bits=int(re.search(rb"pow_bits=(\d+)",buf).group(1))
for word in ["info","help"]:
    if closed: log("\n<<CLOSED>>\n"); break
    prefix=re.findall(rb"pow_prefix=([0-9a-f]+)",buf)[-1].decode()
    t=time.time(); n=pow_solve(prefix,bits)
    log(f"\n# prefix={prefix} nonce={n} ({time.time()-t:.1f}s)\n>> {n} {word}\n")
    s.sendall(f"{n} {word}\n".encode())
    buf,closed=rd(s,6); log(buf)
s.close(); out.close()
