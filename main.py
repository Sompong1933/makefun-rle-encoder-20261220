import os
from itertools import compress, groupby

name = os.listdir("/input")[0]
with open("/input/" + name, "rb") as f:
    d = f.read()
if d.endswith(b"\n"):
    d = d[:-1]
if d.endswith(b"\r"):
    d = d[:-1]
n = len(d)

# Estimate run density (run starts per letter) from four windows, using a
# big-int XOR so the counting itself runs in C: for a window s, byte i of
# x ^ (x >> 8) is s[i] ^ s[i+1], which is zero exactly where a run continues.
if n > 8192:
    zeros = 0
    total = 0
    for off in (0, n // 4, n // 2, 3 * n // 4):
        s = d[off:off + 1024]
        x = int.from_bytes(s, "little")
        zeros += (x ^ (x >> 8)).to_bytes(len(s), "little").count(0)
        total += len(s)
    density = 1 - zeros / total
elif n:
    x = int.from_bytes(d, "little")
    density = 1 - (x ^ (x >> 8)).to_bytes(n, "little").count(0) / n
else:
    density = 0

out = None
if density > 0.90:
    # Almost every run has length 1: interleave the run-start letters with
    # "1"s using C-level slice assignment, then patch the digit of each
    # longer run in place. Bail out to the plain loop if a run is longer
    # than 9 or there are too many of them (sample was unrepresentative).
    x = int.from_bytes(d, "little")
    y = (x ^ (x >> 8)).to_bytes(n, "little")
    starts = bytes(compress(d, b"\x01" + y[:-1].translate(bytes([0] + [1] * 255))))
    ba = bytearray(2 * len(starts))
    ba[0::2] = starts
    ba[1::2] = b"1" * len(starts)
    find = y.find
    i = find(0)
    cont_before = 0
    clusters = 0
    while i != -1:
        j = i + 1
        while j < n and y[j] == 0:
            j += 1
        cnt = j - i + 1
        if cnt > 9 or clusters > 40000:
            ba = None
            break
        ba[2 * (i - cont_before) + 1] = 48 + cnt
        cont_before += j - i
        clusters += 1
        i = find(0, j)
    if ba is not None:
        out = bytes(ba)

if out is None:
    # Precomputed letter+count pieces for counts under 20; longer runs
    # fall through the IndexError path and are formatted directly.
    pieces = [None] * 128
    for c in range(97, 123):
        pieces[c] = [bytes([c]) + str(i).encode() for i in range(20)]
    parts = []
    ap = parts.append
    if density < 0.06 and n:
        # Very long runs: groupby counts each run in C.
        for k, g in groupby(d):
            cnt = len(list(g))
            row = pieces[k]
            try:
                ap(row[cnt])
            except IndexError:
                ap(bytes([k]) + str(cnt).encode())
    elif n:
        prev = d[0]
        row = pieces[prev]
        cnt = 1
        for c in d[1:]:
            if c == prev:
                cnt += 1
            else:
                try:
                    ap(row[cnt])
                except IndexError:
                    ap(bytes([prev]) + str(cnt).encode())
                prev = c
                row = pieces[c]
                cnt = 1
        try:
            ap(row[cnt])
        except IndexError:
            ap(bytes([prev]) + str(cnt).encode())
    out = b"".join(parts)

os.makedirs("/output", exist_ok=True)
with open("/output/" + name[:-2] + "out", "wb") as f:
    f.write(out + b"\n")
