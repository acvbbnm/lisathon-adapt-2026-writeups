import random, sys
sys.path.insert(0, '.')
from oracle_math import record_for, next_low

def is_prime(n):
    if n < 2: return False
    for p in (2,3,5,7,11,13,17,19,23,29):
        if n % p == 0: return n == p
    d, r = n-1, 0
    while d % 2 == 0: d//=2; r+=1
    for _ in range(20):
        a = random.randrange(2, n-1); x = pow(a, d, n)
        if x in (1, n-1): continue
        for _ in range(r-1):
            x = x*x % n
            if x == n-1: break
        else: return False
    return True

def prime(bits):
    while True:
        p = random.getrandbits(bits) | (1 << bits-1) | 1
        if is_prime(p): return p

e = 65537
for trial in range(20):
    while True:
        p, q = prime(1024), prime(1024)
        phi = (p-1)*(q-1)
        if phi % e: break
    N = p*q; d = pow(e, -1, phi)
    m = random.randrange(N)
    c = pow(m, e, N)
    low = 0; queries = set()
    for k in range(52):
        r = record_for(k, c, N, e)
        assert r != c
        queries.add(r)
        lsb = pow(r, d, N) & 1
        low = next_low(k, low, N, lsb)
    assert low == m & ((1<<52)-1), (trial, low, m & ((1<<52)-1))
print("OK 20 trials, 52 queries each, original record never resent")
