# SPDX-License-Identifier: MIT
# Host test of the frame characters of examples/shell/ansiterm.py: UTF-8, the VT100 line
# drawing set, the cell codes, the pixels of a glyph, and ASCII unchanged. Runs on the unix
# port with LVGL:
#   cd tests/host && micropython-lvgl -X heapsize=16M test_ansiterm.py
import os
import sys

sys.path.insert(0, os.getcwd() + "/../../examples/shell")
import display_driver  # noqa: E402  the stand-in in this folder

display_driver.WIDTH, display_driver.HEIGHT = 20 * 8, 4 * 16
import ansiterm  # noqa: E402
from ansifont import EXTRA, FONT  # noqa: E402

t = ansiterm.Terminal()
assert (t.cols, t.rows) == (20, 4)
assert len(FONT) == (96 + len(EXTRA)) * 16, len(FONT)  # ASCII 32-126, a blank 127, EXTRA
assert FONT[95 * 16 : 96 * 16] == bytes(16)
assert len(EXTRA) == len(set(EXTRA)) and len(EXTRA) <= 128
# every glyph its own: a font that draws two characters alike (the double lines with the
# single ones, as the 512-glyph console fonts do) would pass every other check here
glyphs = [FONT[i * 16 : i * 16 + 16] for i in range(len(FONT) // 16) if i != 95]
assert len(set(glyphs)) == len(glyphs), "two characters share a glyph"


def show(data):
    """Clears the screen, writes data at the top left; the codes of the first row."""
    t.text(b"\x1b(B\x1b[0m\x1b[2J\x1b[H")
    t.text(data)
    return list(t.chars[: t.cols])


def row(n=0):
    return list(t.chars[n * t.cols : (n + 1) * t.cols])


Q, SP = 63, 32

# every frame character by UTF-8: its cell code is 128 + its place in EXTRA
for i, ch in enumerate(EXTRA):
    codes = show(ch + "x")
    assert codes[:2] == [128 + i, ord("x")], (ch, codes[:3])
    assert t.x == 2, (ch, t.x)  # one column each
assert ansiterm.UNICODE[ord("─")] == 128 and ansiterm.UNICODE[ord("•")] == 128 + len(EXTRA) - 1

# a frame, as a full-screen program writes it
show("┌──┐\r\n│ab│\r\n└──┘")
L = ansiterm.UNICODE
assert row(0)[:4] == [L[ord("┌")], L[ord("─")], L[ord("─")], L[ord("┐")]]
assert row(1)[:4] == [L[ord("│")], ord("a"), ord("b"), L[ord("│")]]
assert row(2)[:4] == [L[ord("└")], L[ord("─")], L[ord("─")], L[ord("┘")]]

# a character split between two writes
show(b"\xe2")
t.text(b"\x94\x80z")
assert row()[:2] == [L[ord("─")], ord("z")]

# characters the font does not have: one "?" each, whatever their length
assert show("é€😀A")[:5] == [Q, Q, Q, ord("A"), SP], row()[:5]
# cut short: one "?", and the byte that cut it counts
assert show(b"\xe2\x94A")[:2] == [Q, ord("A")]
assert show(b"\xe2\x94\x1b[1;5Hx")[:5] == [Q, SP, SP, SP, ord("x")]
assert show(b"\xc3\xc3\xa9B")[:3] == [Q, Q, ord("B")]
# a stray continuation byte is dropped, as before
assert show(b"a\x80b")[:3] == [ord("a"), ord("b"), SP]

# the VT100 line drawing set: ESC ( 0 on, ESC ( B off
codes = show(b"\x1b(0lqqk\x1b(Blq")
assert codes[:6] == [L[ord("┌")], L[ord("─")], L[ord("─")], L[ord("┐")], ord("l"), ord("q")], codes[:7]
dec = show(b"\x1b(0ajklmnqtuvwx~_`fz\x1b(B")
expected = [L[ord(ch)] for ch in "▒┘┐┌└┼─├┤┴┬│·"] + [SP, Q, Q, Q]
assert dec[:17] == expected, (dec[:17], expected)
assert show(b"\x1b(0ABC 12")[:6] == [65, 66, 67, SP, 49, 50]  # below 0x5F: as ASCII
assert show(b"\x1b)0q")[0] == ord("q")  # ESC ) names G1, which is not used
show(b"\x1b(0")
t.text(b"\x1bcq")  # a reset leaves the set
assert row()[0] == ord("q")
t.text(b"\x1b(B")

# the pixels of a glyph: ┌ in colour 3 on colour 4, cell (2, 1)
t.text(b"\x1b[0m\x1b[2J\x1b[2;3H\x1b[33;44m")
t.text("┌")
t.text(b"\x1b[0m\x1b[4;1H")  # the cursor away from the cell
glyph = FONT[(L[ord("┌")] - 32) * 16 :][:16]  # the index of a cell code is c - 32
fg, bg = t.pal[3], t.pal[4]
for gy in range(16):
    for gx in range(8):
        px, py = 2 * 8 + gx, 1 * 16 + gy
        i = 2 * (py * t.w + px)
        got = t.fb[i] | t.fb[i + 1] << 8
        want = fg if glyph[gy] & (0x80 >> gx) else bg
        assert got == want, ("pixel", gx, gy, hex(got), hex(want))
assert any(glyph) and not all(b == 0xFF for b in glyph)

# ASCII: text, colours and wrap as before
codes = show(b"\x1b[31mhello\x1b[0m world, this line wraps")
assert bytes(row(0)).decode() == "hello world, this li" and bytes(row(1)).decode().rstrip() == "ne wraps"
assert t.fgs[0] == 1 and t.fgs[5] == ansiterm.FG

# the alternate screen keeps the frame characters of the main one
show("╔═╗")
t.text(b"\x1b[?1049hX\x1b[?1049l")
assert row()[:3] == [L[ord("╔")], L[ord("═")], L[ord("╗")]]

print("test_ansiterm: OK")
