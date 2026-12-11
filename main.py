#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

Pure-stdlib procedural illustration. Draws the inside of a fridge at
3 a.m. where the food is living its secret night life: the leftovers
hold a meeting on the middle shelf under the warm fridge bulb, the
milk carton stands guard at the end of the shelf, the cake on the top
shelf pretends it was never touched, and a pickle leans out of its jar
to eavesdrop. Writes one PNG to $MAKEFUN_OUTPUT_DIR/entry.png.
"""
import os
import struct
import zlib

W = 1024
H = 1024


def clamp(v):
    return 0 if v < 0 else (255 if v > 255 else v)


class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def blend(self, x, y, color, alpha):
        if 0 <= x < self.w and 0 <= y < self.h and alpha > 0.0:
            i = (y * self.w + x) * 3
            a = alpha if alpha <= 1.0 else 1.0
            self.px[i] = clamp(int(self.px[i] + (color[0] - self.px[i]) * a))
            self.px[i + 1] = clamp(int(self.px[i + 1] + (color[1] - self.px[i + 1]) * a))
            self.px[i + 2] = clamp(int(self.px[i + 2] + (color[2] - self.px[i + 2]) * a))

    def rect(self, x0, y0, x1, y1, color):
        x0 = max(0, x0)
        y0 = max(0, y0)
        x1 = min(self.w, x1)
        y1 = min(self.h, y1)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def vgrad(self, x0, y0, x1, y1, top, bottom):
        x0 = max(0, x0)
        y0 = max(0, y0)
        x1 = min(self.w, x1)
        y1 = min(self.h, y1)
        span = max(1, y1 - y0 - 1)
        for y in range(y0, y1):
            t = (y - y0) / span
            c = (clamp(int(top[0] + (bottom[0] - top[0]) * t)),
                 clamp(int(top[1] + (bottom[1] - top[1]) * t)),
                 clamp(int(top[2] + (bottom[2] - top[2]) * t)))
            row = bytes(c) * (x1 - x0)
            i = (y * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def circle(self, cx, cy, r, color, alpha=1.0):
        r2 = r * r
        for y in range(max(0, cy - r), min(self.h, cy + r + 1)):
            dy = y - cy
            dx = int((r2 - dy * dy) ** 0.5)
            if alpha >= 1.0:
                row = bytes(color) * (2 * dx + 1)
                i = (y * self.w + max(0, cx - dx)) * 3
                lo = max(0, cx - dx)
                self.px[i:i + len(row) - max(0, (cx + dx + 1) - self.w) * 3] = row[:len(row) - max(0, (cx + dx + 1) - self.w) * 3]
            else:
                for x in range(max(0, cx - dx), min(self.w, cx + dx + 1)):
                    self.blend(x, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        for y in range(max(0, cy - ry), min(self.h, cy + ry + 1)):
            dy = (y - cy) / float(ry)
            dx = int(rx * (max(0.0, 1.0 - dy * dy)) ** 0.5)
            if alpha >= 1.0:
                lo = max(0, cx - dx)
                hi = min(self.w, cx + dx + 1)
                row = bytes(color) * (hi - lo)
                i = (y * self.w + lo) * 3
                self.px[i:i + len(row)] = row
            else:
                for x in range(max(0, cx - dx), min(self.w, cx + dx + 1)):
                    self.blend(x, y, color, alpha)

    def poly(self, pts, color, alpha=1.0):
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    t = (y - y0) / float(y1 - y0)
                    xs.append(x0 + t * (x1 - x0))
            if len(xs) < 2:
                continue
            xs.sort()
            lo = max(0, int(xs[0]))
            hi = min(self.w, int(xs[-1]) + 1)
            if alpha >= 1.0:
                row = bytes(color) * (hi - lo)
                i = (y * self.w + lo) * 3
                self.px[i:i + len(row)] = row
            else:
                for x in range(lo, hi):
                    self.blend(x, y, color, alpha)

    def line(self, x0, y0, x1, y1, color, width=3):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for s in range(steps + 1):
            t = s / float(steps)
            x = int(x0 + (x1 - x0) * t)
            y = int(y0 + (y1 - y0) * t)
            self.circle(x, y, width // 2, color)

    def blend_rect(self, x0, y0, x1, y1, color, alpha):
        for y in range(max(0, y0), min(self.h, y1)):
            for x in range(max(0, x0), min(self.w, x1)):
                self.blend(x, y, color, alpha)

    def rrect(self, x0, y0, x1, y1, r, color):
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        self.circle(x0 + r, y0 + r, r, color)
        self.circle(x1 - r, y0 + r, r, color)
        self.circle(x0 + r, y1 - r, r, color)
        self.circle(x1 - r, y1 - r, r, color)

    def glow(self, cx, cy, radius, color, strength):
        x0 = max(0, cx - radius)
        x1 = min(self.w, cx + radius + 1)
        y0 = max(0, cy - radius)
        y1 = min(self.h, cy + radius + 1)
        for y in range(y0, y1):
            dy = y - cy
            for x in range(x0, x1):
                dx = x - cx
                d = (dx * dx + dy * dy) ** 0.5 / radius
                if d < 1.0:
                    a = strength * (1.0 - d) * (1.0 - d)
                    i = (y * self.w + x) * 3
                    self.px[i] = clamp(int(self.px[i] + (color[0] - self.px[i]) * a))
                    self.px[i + 1] = clamp(int(self.px[i + 1] + (color[1] - self.px[i + 1]) * a))
                    self.px[i + 2] = clamp(int(self.px[i + 2] + (color[2] - self.px[i + 2]) * a))


# Palette: a fridge at night, lit by one warm bulb.
NAVY_TOP = (13, 27, 46)
NAVY_BOT = (24, 42, 63)
WALL_LIT = (58, 82, 104)
FRAME = (7, 15, 25)
SHELF = (169, 183, 192)
SHELF_TOP = (224, 232, 236)
SHELF_EDGE = (120, 134, 144)
BULB = (255, 243, 196)
GLOW_WARM = (255, 214, 140)
CREAM = (245, 241, 230)
INK = (28, 34, 40)


def eyes(c, x, y, r=7, look=(0, 0)):
    """Two little eyes that make a food container visibly alive."""
    for ex in (x - r - 2, x + r + 2):
        c.circle(ex, y, r, (255, 255, 255))
        c.circle(ex + look[0], y + look[1], 3, INK)


def tub(c, x, y, w, h, body, lid):
    """A leftover container with a lid, standing on a shelf at (x, y)."""
    c.rrect(x, y - h, x + w, y, 10, body)
    c.rrect(x - 4, y - h - 12, x + w + 4, y - h + 4, 6, lid)
    c.rect(x, y - h + 14, x + w, y - h + 20, (255, 255, 255))
    eyes(c, x + w // 2, y - h + 42, 7, (0, 1))


def draw():
    c = Canvas(W, H)
    # Night-blue back wall, lighter where the bulb hangs.
    c.vgrad(0, 0, W, H, NAVY_TOP, NAVY_BOT)
    c.glow(512, 120, 620, GLOW_WARM, 0.34)
    # Fridge door frame left and right.
    c.rect(0, 0, 42, H, FRAME)
    c.rect(W - 42, 0, W, H, FRAME)
    c.rect(42, 0, 52, H, (30, 48, 66))
    c.rect(W - 52, 0, W - 42, H, (30, 48, 66))
    # Condensation dots on the back wall (fixed positions).
    for (x, y, r) in [(140, 180, 4), (220, 420, 3), (880, 330, 4), (800, 640, 3),
                      (180, 700, 3), (940, 500, 4), (330, 130, 3), (660, 220, 3)]:
        c.circle(x, y, r, (190, 210, 225), 0.25)
    # Wall clock showing 3:00, top right.
    c.circle(868, 148, 48, (20, 28, 38))
    c.circle(868, 148, 42, CREAM)
    c.circle(868, 148, 42, (0, 0, 0), 0.0)
    c.line(868, 148, 868, 118, INK, 5)
    c.line(868, 148, 892, 148, INK, 5)
    c.circle(868, 148, 4, INK)
    # The fridge bulb and its cone of warm light.
    c.glow(512, 96, 260, GLOW_WARM, 0.55)
    c.poly([(470, 78), (554, 78), (700, 700), (324, 700)], GLOW_WARM, 0.10)
    c.rect(486, 52, 538, 74, (90, 96, 104))
    c.circle(512, 96, 26, BULB)
    c.circle(512, 96, 14, (255, 255, 240))

    # ---- Top shelf: the cake pretending it was never touched. ----
    shelf_y = 300
    c.rect(42, shelf_y, W - 42, shelf_y + 18, SHELF)
    c.rect(42, shelf_y, W - 42, shelf_y + 5, SHELF_TOP)
    c.rect(42, shelf_y + 18, W - 42, shelf_y + 24, SHELF_EDGE)
    # Cake on a plate, one wedge cut and slid aside.
    c.ellipse(300, 292, 118, 16, (226, 232, 238))
    c.rect(222, 236, 378, 292, (244, 214, 196))
    c.ellipse(300, 238, 78, 20, (255, 244, 232))
    c.rect(222, 236, 378, 250, (214, 128, 150))
    c.ellipse(300, 238, 78, 20, (232, 158, 176))
    # Cut wedge, slid to the right, frosting facing the viewer.
    c.poly([(392, 244), (452, 262), (452, 292), (392, 292)], (244, 214, 196))
    c.poly([(392, 244), (452, 262), (452, 276), (392, 258)], (232, 158, 176))
    # One cherry on top, and a fork lying innocently beside the plate.
    c.circle(300, 226, 10, (178, 44, 66))
    c.line(440, 296, 500, 296, (200, 208, 214), 4)
    c.line(500, 292, 512, 288, (200, 208, 214), 3)
    c.line(500, 300, 512, 304, (200, 208, 214), 3)
    # Jam jar on the top shelf, right.
    c.rrect(700, 200, 790, 300, 12, (196, 116, 44))
    c.blend_rect(708, 208, 782, 292, (255, 255, 255), 0.18)
    c.rect(706, 188, 784, 206, (178, 44, 66))
    c.circle(745, 250, 22, (255, 236, 200), 0.35)

    # ---- Middle shelf: the leftovers' secret meeting. ----
    shelf_y = 560
    c.rect(42, shelf_y, W - 42, shelf_y + 18, SHELF)
    c.rect(42, shelf_y, W - 42, shelf_y + 5, SHELF_TOP)
    c.rect(42, shelf_y + 18, W - 42, shelf_y + 24, SHELF_EDGE)
    # Four tubs in an arc, all facing the one in the middle.
    tub(c, 300, 560, 86, 92, (196, 74, 64), (146, 52, 44))
    tub(c, 408, 560, 86, 92, (74, 140, 92), (52, 104, 66))
    tub(c, 620, 560, 86, 92, (72, 110, 176), (48, 80, 132))
    tub(c, 728, 560, 86, 92, (176, 124, 52), (132, 92, 36))
    # The speaker: a small tub raised on a cracker, wooden spoon in hand.
    c.rrect(478, 540, 566, 560, 6, (196, 158, 96))
    tub(c, 488, 540, 68, 74, (138, 92, 168), (102, 66, 128))
    c.line(556, 470, 596, 440, (176, 132, 84), 6)
    c.ellipse(600, 436, 12, 8, (176, 132, 84))
    # The milk carton stands guard at the end of the shelf.
    c.rrect(852, 420, 936, 560, 6, (244, 246, 248))
    c.poly([(852, 420), (936, 420), (924, 388), (864, 388)], (70, 130, 190))
    c.rect(876, 372, 912, 390, (40, 90, 150))
    c.rect(852, 470, 936, 486, (70, 130, 190))
    c.circle(894, 520, 16, (70, 130, 190))
    eyes(c, 894, 452, 7, (-1, 0))

    # ---- Bottom shelf: the pickle eavesdrops, one egg has rolled out. ----
    shelf_y = 800
    c.rect(42, shelf_y, W - 42, shelf_y + 18, SHELF)
    c.rect(42, shelf_y, W - 42, shelf_y + 5, SHELF_TOP)
    c.rect(42, shelf_y + 18, W - 42, shelf_y + 24, SHELF_EDGE)
    # Pickle jar, one pickle leaning out over the rim.
    c.rrect(200, 640, 300, 800, 14, (120, 160, 90))
    c.blend_rect(208, 648, 292, 792, (255, 255, 255), 0.16)
    c.rect(206, 624, 294, 644, (90, 100, 110))
    for (px, py) in [(222, 700), (252, 720), (280, 690)]:
        c.rrect(px, py, px + 20, py + 86, 9, (96, 140, 62))
    c.line(292, 660, 340, 600, (96, 140, 62), 20)
    c.circle(344, 594, 12, (96, 140, 62))
    c.circle(340, 590, 3, INK)
    c.circle(348, 590, 3, INK)
    # Egg carton, one egg rolled out onto the shelf.
    c.rrect(660, 736, 860, 800, 10, (196, 172, 130))
    for ex in (700, 760, 820):
        c.ellipse(ex, 736, 26, 30, (250, 246, 236))
    c.ellipse(600, 788, 28, 22, (250, 246, 236))
    c.line(588, 776, 612, 800, (200, 190, 170), 3)
    # Fridge floor shadow.
    c.rect(42, 940, W - 42, H, (10, 18, 28))
    # Soft night vignette: darken the outer edges.
    for x in range(42, 180):
        a = 0.30 * (1.0 - (x - 42) / 138.0)
        for y in range(0, H):
            c.blend(x, y, (4, 8, 14), a * 0.55)
    for x in range(W - 180, W - 42):
        a = 0.30 * (1.0 - (W - 42 - x) / 138.0)
        for y in range(0, H):
            c.blend(x, y, (4, 8, 14), a * 0.55)
    return c


def png_bytes(c):
    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    raw = bytearray()
    for y in range(c.h):
        raw.append(0)
        i = (y * c.w) * 3
        raw += c.px[i:i + c.w * 3]
    ihdr = struct.pack(">IIBBBBB", c.w, c.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    path = os.path.join(out_dir, "entry.png")
    data = png_bytes(draw())
    with open(path, "wb") as f:
        f.write(data)
    os.chmod(path, 0o644)
    print("wrote %s (%d bytes, %dx%d)" % (path, len(data), W, H))


if __name__ == "__main__":
    main()
