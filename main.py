"""Run-length decoder: /input/<id>.in -> /output/<id>.out (decoded + LF).

No regex (importing re costs more than decoding); only os, already loaded.
Large inputs: two bytes.translate passes split letters from counts, count
tokens hit a dict prefilled for 1..99 (int() only for >=100, cached), and
runs up to 32 are precomputed chunks. Small inputs use a direct byte loop
and skip building tables. See README.md for benchmarks.
"""
import os

name = os.listdir("/input")[0]
fd = os.open("/input/" + name, os.O_RDONLY)
data = os.read(fd, 1048576)  # input is at most 100000 * 8 + 1 bytes
os.close(fd)

if len(data) < 129:
    out = []
    letter = count = 0
    for byte in data:
        if byte > 96:  # a-z starts a new pair
            if count:
                out.append(bytes((letter,)) * count)
            letter, count = byte, 0
        elif byte > 47:  # 0-9 extends the count; LF ignored
            count = count * 10 + byte - 48
    if count:
        out.append(bytes((letter,)) * count)
else:
    class Counts(dict):
        def __missing__(self, token):
            value = int(token)
            self[token] = value
            return value

    letters = data.translate(None, b"0123456789\n")
    counts = map(
        Counts((str(i).encode(), i) for i in range(1, 100)).__getitem__,
        data.translate(
            bytes.maketrans(b"abcdefghijklmnopqrstuvwxyz", b" " * 26)
        ).split(),
    )
    alphabet = b"abcdefghijklmnopqrstuvwxyz"
    # chunks[letter][n] for n <= 32 (only 26 rows built, padded to index
    # by letter byte); chunks[letter][1] multiplies out larger counts.
    chunks = [[]] * 97 + [
        [alphabet[i:i + 1] * n for n in range(33)] for i in range(26)
    ]
    out = [
        chunks[letter][count] if count < 33 else chunks[letter][1] * count
        for letter, count in zip(letters, counts)
    ]

out.append(b"\n")
fd = os.open("/output/" + name[:-3] + ".out",
             os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o666)
os.write(fd, b"".join(out))
os.close(fd)
