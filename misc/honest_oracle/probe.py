import socket, sys, time
HOST, PORT = "54.180.3.100", 32502
def rd(s, t):
    s.settimeout(t); buf=b""
    end=time.time()+t
    while time.time()<end:
        try:
            d=s.recv(4096)
            if not d: buf+=b"<<EOF>>"; break
            buf+=d
        except socket.timeout: break
    return buf
s=socket.create_connection((HOST,PORT),timeout=10)
print("== banner (no input) ==")
print(repr(rd(s,5)))
for line in sys.argv[1:]:
    s.sendall(line.encode()+b"\n"); print("== sent", repr(line))
    print(repr(rd(s,4)))
s.close()
