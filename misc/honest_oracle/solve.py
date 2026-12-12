import socket, sys, time, re, hashlib
HOST, PORT = "54.180.3.100", 32502
HANDSHAKE = sys.argv[1] if len(sys.argv) > 1 else "HELLO ADAPT/3 realm=production"
EOL = b"\r\n" if len(sys.argv) > 2 and sys.argv[2] == "crlf" else b"\n"
def rd(s, t=4):
    s.settimeout(t); buf=b""; end=time.time()+t
    while time.time()<end:
        try:
            d=s.recv(4096)
            if not d: buf+=b"<<EOF>>"; break
            buf+=d
            if buf.endswith(b"\n"):
                s.settimeout(0.8)
        except socket.timeout: break
    print(repr(buf)); return buf.decode(errors="replace")
def send(s, line):
    print("== sent", repr(line)); s.sendall(line.encode()+EOL); return rd(s)
s=socket.create_connection((HOST,PORT),timeout=10)
rd(s,5)
r=send(s, HANDSHAKE)
m=re.search(r"realm=(\w+)", r); seed=re.search(r"seed=([0-9a-fA-F]+)", r)
realm = m.group(1) if m else None
print("realm:", realm, "seed:", seed and seed.group(1))
info=send(s, "GET info")
if realm != "production" or not seed:
    print("!! not production, stopping"); send(s,"QUIT"); sys.exit(1)
# README (handout/README.txt): code = sha256(bytes.fromhex(seed) + b"PROD").hexdigest()[:8]
code=hashlib.sha256(bytes.fromhex(seed.group(1))+b"PROD").hexdigest()[:8]
print("code:", code)
send(s, "UNLOCK "+code)
send(s, "GET flag")
send(s, "QUIT")
