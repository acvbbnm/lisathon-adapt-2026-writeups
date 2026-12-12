import socket, sys, time
HOST, PORT = "ctf.schlisa.org", 32551
def send(msg: str, timeout=10):
    data = b"\x0b" + msg.encode("latin-1") + b"\x1c\x0d"
    with socket.create_connection((HOST, PORT), timeout=timeout) as s:
        s.sendall(data)
        buf = b""
        while not buf.endswith(b"\x1c\x0d"):
            c = s.recv(4096)
            if not c: break
            buf += c
    time.sleep(0.6)
    return buf.strip(b"\x0b\x1c\x0d").decode("latin-1")
def adt(pid3, extra="", nte="", ctrl="C1", typ="ADT^A08"):
    segs = [f"MSH|^~\\&|LAB|SEH|MEDBRIDGE|SEH|20261212093000||{typ}|{ctrl}|P|2.5",
            "EVN|A08|20261212093000",
            f"PID|1||{pid3}||Test^Patient"]
    if extra: segs += extra.split("\r") if isinstance(extra,str) else extra
    if nte: segs.append(f"NTE|1||{nte}")
    return "\r".join(segs) + "\r"
