# 1회 접속: 배너를 읽은 뒤 도움말형 명령만 보내 응답을 기록한다 (PIN은 보내지 않음)
import socket, sys, time
def rd(s, wait=3):
    s.settimeout(wait); buf=b""
    while True:
        try:
            d=s.recv(4096)
            if not d: return buf, True
            buf+=d
        except socket.timeout: return buf, False
s=socket.create_connection(("54.180.3.100",32501),timeout=10)
out=open("cap/03_getinfo.txt","wb")
def log(b): out.write(b); sys.stdout.buffer.write(b); sys.stdout.flush()
b,closed=rd(s); log(b"<<BANNER>>\n"+b)
for cmd in [b"GET info", b"GET help", b"GET readme", b"get info", b"INFO GET"]:
    if closed: log(b"\n<<CLOSED>>\n"); break
    s.sendall(cmd+b"\n"); log(b"\n>> "+cmd+b"\n")
    b,closed=rd(s); log(b)
s.close(); out.close()
