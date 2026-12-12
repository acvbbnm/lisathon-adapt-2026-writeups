#!/usr/bin/env python3
"""Dispatch-protocol client (Shuttle Control / Trade Gateway).

usage: py -3.13 client.py HOST PORT COMMIT_WORD [--offset SEC] [--target SEC]

Stage 1: "N = <int>"  -> F(N) mod 1e9
Stage 2: prompt ending in GO!  -> send COMMIT_WORD so it arrives ~target s after
         the server started sending the stage-2 prompt (server clock).
Stage 3: "Nonce = <16 hex>" -> sha256(nonce + str(ans1))
"""
import argparse
import hashlib
import re
import select
import socket
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MOD = 10**9


def fib_mod(n, m=MOD):
    def fd(k):
        if k == 0:
            return (0, 1)
        a, b = fd(k >> 1)
        c = (a * ((2 * b - a) % m)) % m
        d = (a * a + b * b) % m
        return (d, (c + d) % m) if k & 1 else (c, d)
    return fd(n)[0]


class Conn:
    def __init__(self, host, port):
        t = time.perf_counter()
        self.s = socket.create_connection((host, port), timeout=10)
        self.connect_rtt = time.perf_counter() - t
        self.s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.s.setblocking(False)
        self.buf = b""
        self.t_start = time.perf_counter()
        self.chunks = []  # (time, bytes)
        self.closed = False

    def now(self):
        return time.perf_counter() - self.t_start

    def pump(self, timeout):
        """Receive whatever arrives within timeout. Returns arrival time of first chunk or None."""
        r, _, _ = select.select([self.s], [], [], max(0.0, timeout))
        if not r:
            return None
        t = time.perf_counter()
        try:
            data = self.s.recv(65536)
        except BlockingIOError:
            return None
        if not data:
            self.closed = True
            print(f"[{self.now():8.4f}] <connection closed>")
            return None
        self.chunks.append((t, data))
        self.buf += data
        txt = data.decode("utf-8", errors="replace")
        print(f"[{t - self.t_start:8.4f}] << {txt!r}")
        return t

    def wait_for(self, pattern, timeout):
        """Wait until buf matches regex; returns match. First-chunk-time is tracked by caller."""
        end = time.perf_counter() + timeout
        while True:
            m = re.search(pattern, self.buf)
            if m:
                return m
            rem = end - time.perf_counter()
            if rem <= 0 or self.closed:
                return None
            self.pump(rem)

    def send(self, line):
        data = (line + "\n").encode()
        t = time.perf_counter()
        self.s.sendall(data)
        print(f"[{t - self.t_start:8.4f}] >> {line!r}")
        return t


def drain(c, secs):
    end = time.perf_counter() + secs
    while not c.closed and time.perf_counter() < end:
        c.pump(end - time.perf_counter())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("host")
    ap.add_argument("port", type=int)
    ap.add_argument("word")
    ap.add_argument("--target", type=float, default=1.5)
    ap.add_argument("--offset", type=float, default=None,
                    help="seconds to subtract from target (default: connect RTT)")
    a = ap.parse_args()

    c = Conn(a.host, a.port)
    off = c.connect_rtt if a.offset is None else a.offset
    print(f"connect RTT = {c.connect_rtt*1000:.1f} ms, send offset = {off*1000:.1f} ms")

    # Stage 1
    m = c.wait_for(rb"N\s*=\s*(\d+)", 10)
    if not m:
        print("no N"); drain(c, 2); return 1
    n = int(m.group(1))
    ans = fib_mod(n)
    c.buf = c.buf[m.end():]
    n_chunks = len(c.chunks)
    t_ans = c.send(str(ans))
    print(f"N={n} F(N) mod 1e9 = {ans}")

    # Stage 2: t0 = arrival of the first byte after our answer
    t0 = None
    end = time.perf_counter() + 5
    while t0 is None and time.perf_counter() < end and not c.closed:
        c.pump(end - time.perf_counter())
        if len(c.chunks) > n_chunks:
            t0 = c.chunks[n_chunks][0]
    if t0 is None:
        print("no stage-2 data"); return 1
    print(f"t0 = {t0 - c.t_start:.4f} (after answer {(t0 - t_ans)*1000:.1f} ms)")
    t_send = t0 + a.target - off
    # keep receiving until shortly before send time
    while time.perf_counter() < t_send - 0.02 and not c.closed:
        c.pump(t_send - 0.02 - time.perf_counter())
    if c.closed:
        return 1
    while time.perf_counter() < t_send:
        pass
    ts = c.send(a.word)
    print(f"sent {(ts - t0)*1000:.1f} ms after t0; GO! seen: {b'GO!' in c.buf}")

    # Stage 3
    m = c.wait_for(rb"Nonce\s*=\s*([0-9a-fA-F]{16})", 5)
    if not m:
        drain(c, 2); return 1
    nonce = m.group(1).decode()
    h = hashlib.sha256((nonce + str(ans)).encode()).hexdigest()
    c.buf = c.buf[m.end():]
    c.send(h)
    drain(c, 5)
    print("=== full transcript ===")
    print(b"".join(d for _, d in c.chunks).decode("utf-8", errors="replace"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
