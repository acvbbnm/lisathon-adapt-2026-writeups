#!/usr/bin/env python3
"""Cube Root of Trust: forge an OTA1 container for the lax e=3 PKCS#1 v1.5 verifier.

Usage: py -3.13 -I scripts/forge.py <pubkey.pem-text> <out.ota> [name] [data]

The verifier accepts em = 00 01 || FF* || 00 || DigestInfo || <anything>.
Zero FF bytes are allowed, so the fixed part is only 3 + 51 = 54 bytes at the top
of a 256-byte block. With e = 3 and no modular reduction (s^3 < n), we take
s = ceil(cbrt(T)) where T = 00 01 00 || DigestInfo || 00...00. The error s^3 - T
is about 3*s^2 ~ 2^1370, far below the 202 free low bytes (2^1616), so the top
54 bytes of s^3 stay exactly as wanted.
"""
import hashlib
import struct
import sys

from cryptography.hazmat.primitives import serialization

DIGEST_INFO_PREFIX = bytes.fromhex("3031300d060960864801650304020105000420")


def icbrt(x):
    """Integer cube root, floor."""
    lo, hi = 0, 1 << ((x.bit_length() + 2) // 3 + 1)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if mid ** 3 <= x:
            lo = mid
        else:
            hi = mid - 1
    return lo


def build_signed(name, data):
    return (b"OTA1" + struct.pack(">H", len(name)) + name
            + struct.pack(">I", len(data)) + data)


def lax_verify(n, e, k, signed, sig):
    """Re-implementation of updater.py verify() for a local check."""
    em = pow(int.from_bytes(sig, "big"), e, n).to_bytes(k, "big")
    di = DIGEST_INFO_PREFIX + hashlib.sha256(signed).digest()
    if em[:2] != b"\x00\x01":
        return False
    i = 2
    while i < len(em) and em[i] == 0xFF:
        i += 1
    if i >= len(em) or em[i] != 0:
        return False
    return em[i + 1:i + 1 + len(di)] == di


def main():
    pub = serialization.load_pem_public_key(open(sys.argv[1], "rb").read())
    n, e = pub.public_numbers().n, pub.public_numbers().e
    assert e == 3, e
    k = (pub.key_size + 7) // 8
    name = sys.argv[3].encode() if len(sys.argv) > 3 else b"firmware.bin"
    data = sys.argv[4].encode() if len(sys.argv) > 4 else b"cat /flag"

    signed = build_signed(name, data)
    di = DIGEST_INFO_PREFIX + hashlib.sha256(signed).digest()
    prefix = b"\x00\x01\x00" + di
    T = int.from_bytes(prefix + b"\x00" * (k - len(prefix)), "big")
    s = icbrt(T)
    if s ** 3 < T:
        s += 1
    c = s ** 3
    assert c < n, "s^3 >= n, reduction would occur"
    em = c.to_bytes(k, "big")
    assert em[:len(prefix)] == prefix, "prefix not preserved"
    sig = s.to_bytes(k, "big")
    assert lax_verify(n, e, k, signed, sig), "local verify failed"

    blob = signed + struct.pack(">H", len(sig)) + sig
    open(sys.argv[2], "wb").write(blob)
    print("name   :", name)
    print("data   :", data)
    print("em[:60]:", em[:60].hex())
    print("sig len:", len(sig), "blob len:", len(blob))


if __name__ == "__main__":
    main()
