# 1회 접속: 배너를 읽기만 하고 아무것도 보내지 않고 끊는다
import socket, sys, time
s = socket.create_connection(("54.180.3.100", 32501), timeout=10)
s.settimeout(3)
buf = b""
t0 = time.time()
while time.time() - t0 < 8:
    try:
        d = s.recv(4096)
        if not d: break
        buf += d
    except socket.timeout:
        break
s.close()
open("banner_raw.bin", "wb").write(buf)
sys.stdout.buffer.write(buf)
