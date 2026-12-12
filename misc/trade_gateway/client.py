"""LISA Trade Gateway / Shuttle Control client.
usage: py -3.13 client.py [port] [word] [offset_ms]
offset_ms is added to the stage-2 send delay (calibration).
"""
import hashlib, re, socket, sys, time

sys.stdout.reconfigure(encoding="utf-8")
HOST = "ctf.schlisa.org"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 32513
WORD = sys.argv[2] if len(sys.argv) > 2 else "LISA_COMMIT"
OFFSET = float(sys.argv[3]) / 1000 if len(sys.argv) > 3 else 0.0
TARGET = 1.5
now = time.perf_counter


def fib_mod(n, m=10**9):
    a, b = 0, 1
    for _ in range(n):
        a, b = b, (a + b) % m
    return a


t_c = now()
s = socket.create_connection((HOST, PORT), timeout=10)
rtt = now() - t_c
s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
print(f"[connect rtt {rtt*1000:.1f} ms]")

buf = b""
log = []
chunk_t = []  # (time, bytes) of every chunk
stage = 1
answer = None
sent_t = None
t2 = None


def send(line):
    data = (line + "\n").encode()
    s.sendall(data)
    print(f"[{now()-t_c:8.3f}] >> {line}")


s.settimeout(15)
while True:
    try:
        data = s.recv(4096)
    except socket.timeout:
        print("[timeout]")
        break
    t = now()
    if not data:
        print("[closed]")
        break
    if stage == 2 and t2 is None:
        t2 = t  # first byte after stage-1 answer = start of stage-2 prompt
    buf += data
    while b"\n" in buf or (stage == 2 and buf.rstrip().endswith(b"GO!")):
        if b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
        else:
            line, buf = buf, b""
        text = line.decode(errors="replace").rstrip("\r")
        print(f"[{t-t_c:8.3f}] << {text}")
        log.append(text)
        if stage == 1:
            m = re.match(r"\s*N\s*=\s*(\d+)", text)
            if m:
                answer = fib_mod(int(m.group(1)))
                send(str(answer))
                stage = 2
        elif stage == 2 and text.rstrip().endswith("GO!"):
            target = t2 + TARGET - rtt + OFFSET
            while now() < target - 0.002:
                time.sleep(0.0005)
            while now() < target:
                pass
            send(WORD)
            print(f"  [local delay from t2 {(now()-t2)*1000:.1f} ms, rtt {rtt*1000:.1f}]")
            stage = 3
        elif stage == 3:
            m = re.match(r"\s*Nonce\s*=\s*([0-9a-fA-F]{16})", text)
            if m:
                h = hashlib.sha256((m.group(1) + str(answer)).encode("ascii")).hexdigest()
                send(h)
                stage = 4
s.close()
print("\n==== FLAG-like strings ====")
for t in log:
    for f in re.findall(r"LISATHON\{[^}]*\}", t):
        print(f)
