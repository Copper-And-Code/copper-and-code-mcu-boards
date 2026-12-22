#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Writes examples/shell/ansifont.py, the 8x16 font of ansiterm.py, from Terminus:
#
#   ASCII 32-126       from Lat15-Terminus16 of Debian's console-setup, as the file always had
#                      (/usr/share/consolefonts, package console-setup-linux)
#   EXTRA, in order    from ter-u16n.bdf of Terminus 4.48, the frame characters
#
# The console fonts are not used for EXTRA: with 512 glyphs they draw several characters with
# one glyph (the double lines with the single ones, the triangles with the arrows). The BDF is
# in the source of Terminus, for example Ubuntu's xfonts-terminus_4.48.orig.tar.gz, sha256
# 3e82ba0d9ab5d795414161e5b28de42bf7a09448155ddfac4bf60d40679f3990.
#
# Every glyph is taken as it is: none is drawn here. The script stops if a character of EXTRA
# is missing, or if two characters of the font would look the same. The output is under the
# OFL of Terminus, like the font it comes from.
#
#   python3 scripts/make_ansifont.py path/to/ter-u16n.bdf [consolefonts folder]
import base64
import gzip
import os
import struct
import sys

# The frame characters, in the order of their cell codes 128, 129, ... in ansiterm.py.
EXTRA = (
    "─│┌┐└┘├┤┬┴┼"  # single lines
    "═║╔╗╚╝╠╣╦╩╬"  # double lines
    "╟╢╤╧"  # a single line meeting a double frame
    "█▀▄▌▐░▒▓"  # blocks and shades
    "▲▼◀▶↑↓"  # arrows
    "·✓■•"  # marks
)
HEADER = '''\
# The 8x16 font of ansiterm.py: ASCII 32-126, a blank glyph for 127, then the frame characters
# of EXTRA, 16 bytes a glyph, top row first, high bit left: the glyph of cell code c is at
# (c - 32) * 16, and character i of EXTRA has the code 128 + i.
#
# Copyright (C) 2020 Dimitar Toshkov Zhekov,
# with Reserved Font Name "Terminus Font".
#
# This Font Software is licensed under the SIL Open Font License, Version 1.1: see OFL.txt
# next to this file. This file, and only this one, is not under the MIT license of the repo.
#
# Modified Version: the ASCII part of Lat15-Terminus16 from console-setup and the characters
# of EXTRA from ter-u16n.bdf of Terminus 4.48 (Copyright (C) 2019 Dimitar Toshkov Zhekov, same
# license), as Python data. Written by scripts/make_ansifont.py.
import binascii

EXTRA = "{extra}"

FONT = binascii.a2b_base64(
{lines}
)
'''


def load_psf(path):
    """(height, glyphs, {code point: glyph index}) of a PSF1 or PSF2 console font."""
    with gzip.open(path) as f:
        d = f.read()
    table = {}
    if d[:2] == b"\x36\x04":
        mode, h = d[2], d[3]
        n = 512 if mode & 1 else 256
        glyphs = [d[4 + i * h : 4 + (i + 1) * h] for i in range(n)]
        if mode & 6:
            p = 4 + n * h
            for i in range(n):
                sequence = False
                while True:
                    (u,) = struct.unpack("<H", d[p : p + 2])
                    p += 2
                    if u == 0xFFFF:
                        break
                    if u == 0xFFFE:
                        sequence = True
                    elif not sequence:
                        table.setdefault(u, i)
        return h, glyphs, table
    magic, _, size, flags, n, glyph_size, h, w = struct.unpack("<8I", d[:32])
    if magic != 0x864AB572 or w != 8:
        raise SystemExit("%s: not an 8-pixel PSF font" % path)
    glyphs = [d[size + i * glyph_size : size + (i + 1) * glyph_size] for i in range(n)]
    if flags & 1:
        p = size + n * glyph_size
        for i in range(n):
            end = d.index(b"\xff", p)
            for ch in d[p:end].split(b"\xfe")[0].decode():
                table.setdefault(ord(ch), i)
            p = end + 1
    return h, glyphs, table


def load_bdf(path):
    """{code point: 16 bytes} of an 8x16 BDF font."""
    glyphs, code, rows = {}, None, None
    with open(path, encoding="latin-1") as f:
        for line in f:
            w = line.split()
            if not w:
                continue
            if w[0] == "ENCODING":
                code = int(w[1])
            elif w[0] == "BBX" and tuple(map(int, w[1:5])) != (8, 16, 0, -4):
                raise SystemExit("%s: glyph %d is not 8x16" % (path, code))
            elif w[0] == "BITMAP":
                rows = []
            elif w[0] == "ENDCHAR":
                glyphs[code] = bytes(int(r, 16) for r in rows)
                rows = None
            elif rows is not None:
                rows.append(w[0])
    return glyphs


def glyph(font, ch, name):
    h, glyphs, table = font
    if h != 16:
        raise SystemExit("%s: glyphs are %d rows, not 16" % (name, h))
    if ord(ch) not in table:
        raise SystemExit("%s has no %s (U+%04X)" % (name, ch, ord(ch)))
    return glyphs[table[ord(ch)]]


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__ or "usage: make_ansifont.py ter-u16n.bdf [consolefonts folder]")
    bdf = load_bdf(sys.argv[1])
    folder = sys.argv[2] if len(sys.argv) > 2 else "/usr/share/consolefonts"
    ascii_font = load_psf(os.path.join(folder, "Lat15-Terminus16.psf.gz"))
    glyphs = [glyph(ascii_font, chr(c), "Lat15-Terminus16") for c in range(32, 127)]
    filler = bytes(16)  # 127, DEL: never in a cell; it keeps the index of a code plain c - 32
    for ch in EXTRA:
        if ord(ch) not in bdf:
            raise SystemExit("%s has no %s (U+%04X)" % (sys.argv[1], ch, ord(ch)))
        glyphs.append(bdf[ord(ch)])
    names = [chr(c) for c in range(32, 127)] + list(EXTRA)
    seen = {}
    for name, g in zip(names, glyphs):
        if g in seen:
            raise SystemExit("%s and %s would look the same" % (seen[g], name))
        seen[g] = name
    glyphs.insert(95, filler)
    if len(EXTRA) > 128 or len(set(EXTRA)) != len(EXTRA):
        raise SystemExit("EXTRA must be distinct and fit the cell codes 128-255")
    data = b"".join(glyphs)
    text = base64.b64encode(data).decode()
    lines = "\n".join('    "%s"' % text[i : i + 72] for i in range(0, len(text), 72))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "examples", "shell", "ansifont.py")
    with open(out, "w", encoding="utf-8") as f:
        f.write(HEADER.format(extra=EXTRA, lines=lines))
    print("%s: %d glyphs, %d bytes" % (os.path.normpath(out), len(data) // 16, len(data)))


if __name__ == "__main__":
    main()
