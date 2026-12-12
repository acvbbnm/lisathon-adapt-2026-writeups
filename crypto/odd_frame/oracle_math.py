"""LSB oracle, low-bits-first recovery.

Query k (k>=1): record = c * (2^-k)^e mod N  ->  server decrypts m_k = m * 2^-k mod N
                = (m + t_k*N) / 2^k  with  t_k = -m * N^-1 mod 2^k  (depends only on m mod 2^k)
                and since t_k < 2^k, m < N this is already < N (no extra reduction).
LSB(m_k) = bit k of (m + t_k*N)  ->  gives bit k of m.
Query 0: record = c * (-1)^e = N - c  ->  decrypts to N - m, LSB = 1 ^ bit0(m) (N odd).
(Avoids resubmitting the original record.)
"""


def record_for(k, c, N, e):
    if k == 0:
        return (-c) % N
    s = pow(pow(2, -k, N), e, N)
    return (c * s) % N


def next_low(k, low, N, lsb):
    """low = m mod 2^k (known). lsb = LSB of decrypted query k. Returns m mod 2^(k+1)."""
    if k == 0:
        return 1 ^ lsb
    mod = 1 << k
    t = (-low * pow(N, -1, mod)) % mod
    for cand in (low, low | mod):
        if ((cand + t * N) >> k) & 1 == lsb:
            return cand
    raise AssertionError("unreachable")


