#!/usr/bin/env python3
"""Generate the source artwork @capacitor/assets turns into every icon and splash size. Stdlib only.
Original design: a sun on School of Life green. Replace assets/*.png with real artwork any time."""
import math, struct, zlib
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "assets"
GREEN, SUN, CREAM = (31, 111, 74), (242, 169, 43), (250, 247, 240)

def png(path, size, pixel):
    rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size): row += bytes(pixel(x, y, size))
        rows.append(bytes(row))
    raw = zlib.compress(b"".join(rows), 9)
    def chunk(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)) + chunk(b"IDAT", raw) + chunk(b"IEND", b""))

def sun(bg, ring, scale):
    def px(x, y, n):
        dx, dy = x - n / 2, y - n / 2; r = math.hypot(dx, dy) / n
        if r < 0.18 * scale: return SUN
        if 0.24 * scale < r < 0.27 * scale: return SUN
        ang = math.atan2(dy, dx)
        if 0.31 * scale < r < 0.42 * scale and abs(((ang / (math.pi / 6)) + 0.5) % 1 - 0.5) < 0.12: return SUN   # 12 rays
        return bg
    return px

OUT.mkdir(exist_ok=True)
png(OUT / "icon-only.png", 1024, sun(GREEN, SUN, 1.15))
png(OUT / "icon-foreground.png", 1024, sun(GREEN, SUN, 0.8))
png(OUT / "icon-background.png", 1024, lambda x, y, n: GREEN)
png(OUT / "splash.png", 2732, sun(CREAM, SUN, 0.45))
png(OUT / "splash-dark.png", 2732, sun(GREEN, SUN, 0.45))
print("wrote", ", ".join(sorted(p.name for p in OUT.glob("*.png"))))
