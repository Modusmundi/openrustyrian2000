#!/usr/bin/env python3
"""usage: savediff.py A B -- compare two tyrian.sav files: decrypted plaintext of the 2502-byte block
(byte offsets, both values), its 4 checksum bytes, and the unencrypted T2K high-score tail."""
import sys
KEY = [15, 50, 89, 240, 147, 34, 86, 9, 32, 208]
N = 2498
def dec(b):
    return bytes([b[x] ^ KEY[(x + 1) % 10] ^ (b[x - 1] if x > 0 else 0) for x in range(N)])
a, b = open(sys.argv[1], "rb").read(), open(sys.argv[2], "rb").read()
pa, pb = dec(a), dec(b)
d = [(i, pa[i], pb[i]) for i in range(N) if pa[i] != pb[i]]
print("plaintext:", d if d else "identical")
print("checksums:", list(a[N:N + 4]), list(b[N:N + 4]))
t = [(i, a[i], b[i]) for i in range(2502, min(len(a), len(b))) if a[i] != b[i]]
print("t2k tail:", t[:20] if t else "identical", f"({len(t)} bytes)" if t else "")
