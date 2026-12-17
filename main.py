#!/usr/bin/env python3
"""Night Shift Operator — retro-futuristic mission patch card.

Pure-stdlib Python 3.13 (zlib + struct PNG writer, no packages, no
network, no disk fonts). Renders one original 1024x1024 patch: a lone
robot operator keeping watch at its console under a big crescent moon,
and writes it to MAKEFUN_OUTPUT_DIR/entry.png ("." when unset).
"""

import os
import struct
import zlib

W = H = 1024
MID = 512

PAL = {
    "deep": (10, 15, 36),     # canvas beyond the patch
    "sky": (16, 27, 58),      # sky inside the ring
    "dots": (25, 39, 76),     # halftone dots
    "cream": (242, 227, 198), # ring, moon, lettering
    "amber": (232, 163, 61),  # accents and console edge
    "hot": (255, 200, 94),    # glowing visor core
    "pale": (255, 233, 168),  # visor highlight
    "steel": (58, 74, 110),   # floor line
    "ink": (8, 11, 26),       # operator + console silhouettes
}

buf = bytearray(W * H * 3)


def put(x, y, rgb):
    if 0 <= x < W and 0 <= y < H:
        k = (y * W + x) * 3
        buf[k:k + 3] = bytes(rgb)


def fill_circle(cx, cy, r, rgb):
    for yy in range(cy - r, cy + r + 1):
        dy = yy - cy
        half = int((r * r - dy * dy) ** 0.5)
        for xx in range(cx - half, cx + half + 1):
            put(xx, yy, rgb)


def fill_ellipse(cx, cy, rx, ry, rgb):
    for yy in range(cy - ry, cy + ry + 1):
        dy = (yy - cy) / ry
        half = int(rx * (1 - dy * dy) ** 0.5)
        for xx in range(cx - half, cx + half + 1):
            put(xx, yy, rgb)


def fill_rect(x0, y0, x1, y1, rgb):
    for yy in range(max(0, y0), min(H, y1 + 1)):
        for xx in range(max(0, x0), min(W, x1 + 1)):
            put(xx, yy, rgb)


def fill_poly(points, rgb):
    top = min(p[1] for p in points)
    bot = max(p[1] for p in points)
    n = len(points)
    for yy in range(top, bot + 1):
        hits = []
        for i in range(n):
            ax, ay = points[i]
            bx, by = points[(i + 1) % n]
            if (ay <= yy < by) or (by <= yy < ay):
                hits.append(ax + (yy - ay) * (bx - ax) / (by - ay))
        hits.sort()
        for j in range(0, len(hits) - 1, 2):
            for xx in range(int(hits[j]), int(hits[j + 1]) + 1):
                put(xx, yy, rgb)


def stroke(x0, y0, x1, y1, w, rgb):
    n = max(abs(x1 - x0), abs(y1 - y0), 1)
    for s in range(n + 1):
        t = s / n
        fill_circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), w, rgb)


def four_star(cx, cy, r, rgb):
    fill_poly([(cx, cy - r), (cx + r // 3, cy - r // 3), (cx + r, cy),
               (cx + r // 3, cy + r // 3), (cx, cy + r),
               (cx - r // 3, cy + r // 3), (cx - r, cy),
               (cx - r // 3, cy - r // 3)], rgb)


# 5x7 capitals as 7 row-bitmasks (bit 4 = leftmost column).
FONT = {
    "N": (0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11),
    "I": (0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "G": (0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0E),
    "H": (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "T": (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    "S": (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    "F": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    " ": (0, 0, 0, 0, 0, 0, 0),
}


def banner(text, cy, scale, rgb):
    total = len(text) * 6 * scale - scale
    x = MID - total // 2
    for ch in text:
        rows = FONT.get(ch, FONT[" "])
        for r, bits in enumerate(rows):
            for col in range(5):
                if bits & (1 << (4 - col)):
                    fill_rect(x + col * scale, cy + r * scale,
                              x + col * scale + scale - 1,
                              cy + r * scale + scale - 1, rgb)
        x += 6 * scale


def paint_sky():
    fill_rect(0, 0, W - 1, H - 1, PAL["deep"])
    fill_circle(MID, MID, 468, PAL["cream"])
    fill_circle(MID, MID, 450, PAL["amber"])
    fill_circle(MID, MID, 444, PAL["sky"])
    # halftone field, clipped to the inside of the patch, clear of the moon
    for gy in range(130, 560, 32):
        for gx in range(120, 910, 32):
            if (gx - MID) ** 2 + (gy - MID) ** 2 > 420 ** 2:
                continue
            if (gx - 350) ** 2 + (gy - 320) ** 2 < 150 ** 2:
                continue
            fill_circle(gx, gy, 3, PAL["dots"])
    # crescent moon, upper left
    fill_circle(350, 320, 110, PAL["cream"])
    fill_circle(392, 292, 96, PAL["sky"])
    # fixed star field
    for sx, sy in [(210, 205), (300, 150), (470, 140), (620, 165), (760, 205),
                   (830, 320), (180, 330), (700, 255), (560, 215), (850, 430),
                   (150, 470), (260, 555), (880, 555)]:
        fill_circle(sx, sy, 4, PAL["cream"])
    four_star(640, 195, 16, PAL["amber"])
    four_star(250, 245, 12, PAL["cream"])
    four_star(800, 355, 12, PAL["cream"])


def paint_operator():
    # floor shadow first, so the console sits ON it, not under it
    fill_ellipse(MID, 800, 210, 26, PAL["deep"])
    # antenna + the one tiny blinking light (soft halo first, then the bulb)
    stroke(MID, 452, MID, 402, 4, PAL["ink"])
    fill_circle(MID, 396, 24, PAL["amber"])
    fill_circle(MID, 396, 14, PAL["hot"])
    fill_circle(MID, 396, 8, PAL["pale"])
    fill_circle(MID, 396, 3, PAL["cream"])
    # head with rounded sides
    fill_rect(430, 452, 594, 552, PAL["ink"])
    fill_circle(430, 502, 50, PAL["ink"])
    fill_circle(594, 502, 50, PAL["ink"])
    # side ear discs so the capsule reads as a robot head, not a pill
    fill_circle(424, 502, 12, PAL["steel"])
    fill_circle(600, 502, 12, PAL["steel"])
    fill_circle(424, 502, 6, PAL["amber"])
    fill_circle(600, 502, 6, PAL["amber"])
    # the single glowing visor eye
    fill_rect(452, 486, 572, 516, PAL["amber"])
    fill_rect(460, 492, 564, 510, PAL["hot"])
    fill_rect(468, 496, 556, 506, PAL["pale"])
    # torso
    fill_poly([(452, 558), (572, 558), (592, 692), (432, 692)], PAL["ink"])
    for i, col in enumerate((PAL["amber"], PAL["cream"], PAL["amber"])):
        fill_circle(492 + i * 20, 600, 5, col)
    # arms down to the console
    stroke(460, 590, 408, 682, 12, PAL["ink"])
    stroke(564, 590, 616, 682, 12, PAL["ink"])


def paint_console():
    fill_poly([(372, 688), (652, 688), (676, 782), (348, 782)], PAL["ink"])
    stroke(372, 688, 652, 688, 3, PAL["amber"])
    fill_rect(448, 704, 576, 748, PAL["deep"])
    trace = [(454, 734), (474, 714), (494, 744), (514, 720),
             (534, 742), (552, 722), (570, 734)]
    for (ax, ay), (bx, by) in zip(trace, trace[1:]):
        stroke(ax, ay, bx, by, 2, PAL["hot"])
    for i in range(3):
        fill_circle(600 + i * 16, 730, 5,
                    PAL["amber"] if i != 1 else PAL["cream"])
    # floor line grounding the desk
    stroke(360, 792, 664, 792, 2, PAL["steel"])


def encode_png():
    raw = bytearray()
    row = W * 3
    for y in range(H):
        raw.append(0)
        raw += buf[y * row:(y + 1) * row]
    payload = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        head = struct.pack(">I", len(data)) + tag + data
        return head + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", payload) + chunk(b"IEND", b""))


def run():
    paint_sky()
    paint_operator()
    paint_console()
    banner("NIGHT SHIFT", 858, 4, PAL["cream"])
    four_star(322, 874, 10, PAL["amber"])
    four_star(702, 874, 10, PAL["amber"])
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", ".")
    os.makedirs(out, exist_ok=True)
    target = os.path.join(out, "entry.png")
    with open(target, "wb") as fh:
        fh.write(encode_png())
    print("wrote", target)


if __name__ == "__main__":
    run()
