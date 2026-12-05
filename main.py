#!/usr/bin/env python3
"""Draw the Cutest Puppy — a big-eyed cartoon puppy drawn entirely with code.

Pure Python standard library only: a small raster canvas (scanline fills,
alpha-blended ellipses/polygons) plus a minimal PNG encoder built on zlib.
Writes exactly one file: /output/entry.png (1024x1024, well under 1 MiB).
"""
import math
import os
import struct
import zlib

W, H = 1024, 1024


def clamp(v, lo=0, hi=255):
    return lo if v < lo else hi if v > hi else v


def lerp(a, b, t):
    return a + (b - a) * t


def mix(c1, c2, t):
    return (int(lerp(c1[0], c2[0], t)), int(lerp(c1[1], c2[1], t)),
            int(lerp(c1[2], c2[2], t)))


class Canvas:
    def __init__(self, w, h, bg=(255, 243, 214)):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)
        r, g, b = bg
        for i in range(0, len(self.px), 3):
            self.px[i], self.px[i + 1], self.px[i + 2] = r, g, b

    def blend(self, x, y, color, alpha):
        if x < 0 or y < 0 or x >= self.w or y >= self.h or alpha <= 0:
            return
        i = (y * self.w + x) * 3
        a = alpha
        self.px[i] = clamp(int(self.px[i] * (1 - a) + color[0] * a))
        self.px[i + 1] = clamp(int(self.px[i + 1] * (1 - a) + color[1] * a))
        self.px[i + 2] = clamp(int(self.px[i + 2] * (1 - a) + color[2] * a))

    def hspan(self, x0, x1, y, color, alpha=1.0):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, int(math.ceil(x0)))
        x1 = min(self.w - 1, int(math.floor(x1)))
        if x1 < x0:
            return
        if alpha >= 1.0:
            i = (y * self.w + x0) * 3
            r, g, b = color
            for _ in range(x1 - x0 + 1):
                self.px[i], self.px[i + 1], self.px[i + 2] = r, g, b
                i += 3
        else:
            for x in range(x0, x1 + 1):
                self.blend(x, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0, rot=0.0):
        """Filled ellipse, optionally rotated (radians)."""
        cosr, sinr = math.cos(rot), math.sin(rot)
        # bounding box of the rotated ellipse
        bx = math.sqrt((rx * cosr) ** 2 + (ry * sinr) ** 2)
        by = math.sqrt((rx * sinr) ** 2 + (ry * cosr) ** 2)
        y0, y1 = int(cy - by), int(cy + by)
        for y in range(y0, y1 + 1):
            dy = y - cy
            # x-extent of the rotated ellipse at this row
            # solve in rotated frame: (x')^2/rx^2 + (y')^2/ry^2 = 1
            # y' = -sin*dx + cos*dy ; x' = cos*dx + sin*dy
            # -> quadratic in dx; take its roots
            a = (cosr / rx) ** 2 + (sinr / ry) ** 2
            b = 2 * dy * cosr * sinr * (1 / rx ** 2 - 1 / ry ** 2)
            c = (dy ** 2) * ((sinr / rx) ** 2 + (cosr / ry) ** 2) - 1
            disc = b * b - 4 * a * c
            if disc < 0:
                continue
            sq = math.sqrt(disc)
            xa = (-b - sq) / (2 * a)
            xb = (-b + sq) / (2 * a)
            self.hspan(cx + xa, cx + xb, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def poly(self, pts, color, alpha=1.0):
        """Scanline-filled polygon (list of (x, y))."""
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(pts)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x0, y0p = pts[i]
                x1, y1p = pts[(i + 1) % n]
                if (y0p <= y < y1p) or (y1p <= y < y0p):
                    t = (y - y0p) / (y1p - y0p)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.hspan(xs[k], xs[k + 1], y, color, alpha)

    def thick_line(self, x0, y0, x1, y1, width, color, alpha=1.0):
        """A soft line drawn as a chain of circles."""
        dx, dy = x1 - x0, y1 - y0
        dist = math.hypot(dx, dy)
        steps = max(2, int(dist / max(1.0, width * 0.4)))
        r = width / 2.0
        for s in range(steps + 1):
            t = s / steps
            self.circle(x0 + dx * t, y0 + dy * t, r, color, alpha)

    def arc(self, cx, cy, r, a0, a1, width, color, alpha=1.0):
        steps = max(4, int(abs(a1 - a0) * r / 6))
        for s in range(steps + 1):
            t = s / steps
            a = a0 + (a1 - a0) * t
            self.circle(cx + r * math.cos(a), cy + r * math.sin(a),
                        width / 2.0, color, alpha)

    def vgrad(self, c_top, c_bot):
        for y in range(self.h):
            t = y / (self.h - 1)
            c = mix(c_top, c_bot, t)
            self.hspan(0, self.w - 1, y, c)

    def radial_glow(self, cx, cy, radius, color, peak=0.55):
        y0, y1 = int(cy - radius), int(cy + radius)
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            dy = (y - cy) / radius
            if abs(dy) >= 1:
                continue
            half = radius * math.sqrt(1 - dy * dy)
            x0 = int(cx - half)
            x1 = int(cx + half)
            for x in range(max(0, x0), min(self.w, x1 + 1)):
                dx = (x - cx) / radius
                d = math.sqrt(dx * dx + dy * dy)
                if d >= 1:
                    continue
                a = peak * (1 - d) * (1 - d)
                self.blend(x, y, color, a)

    def save_png(self, path):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)  # filter: none
            raw += self.px[y * stride:(y + 1) * stride]
        comp = zlib.compress(bytes(raw), 9)

        def chunk(tag, data):
            out = struct.pack(">I", len(data)) + tag + data
            out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
            return out

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", ihdr)
        png += chunk(b"IDAT", comp)
        png += chunk(b"IEND", b"")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(png)
        return len(png)


# ---------------------------------------------------------------- palette
CREAM_TOP = (255, 244, 216)
CREAM_BOT = (255, 224, 178)
GLOW = (255, 205, 140)
FUR = (232, 178, 105)        # warm golden puppy
FUR_DARK = (196, 138, 66)
FUR_DEEP = (160, 104, 48)
EAR = (178, 118, 52)
EAR_INNER = (214, 154, 92)
MUZZLE = (250, 226, 190)
CHEST = (250, 232, 200)
BROWN = (74, 48, 28)         # eyes / nose / outlines
PINK = (244, 150, 160)
BLUSH = (246, 150, 140)
TONGUE = (240, 130, 150)
BOW = (226, 92, 110)
BOW_DARK = (198, 66, 88)


def heart(cv, cx, cy, s, color, alpha=1.0):
    """A small heart from two circles + a triangle."""
    cv.circle(cx - s * 0.45, cy - s * 0.25, s * 0.5, color, alpha)
    cv.circle(cx + s * 0.45, cy - s * 0.25, s * 0.5, color, alpha)
    cv.poly([(cx - s * 0.92, cy - s * 0.05), (cx + s * 0.92, cy - s * 0.05),
             (cx, cy + s * 0.95)], color, alpha)


def paw_print(cv, cx, cy, s, color, alpha=1.0):
    cv.ellipse(cx, cy + s * 0.35, s * 0.55, s * 0.42, color, alpha)
    for dx, dy in ((-0.55, -0.35), (0.0, -0.55), (0.55, -0.35), (-0.28, -0.62),
                   (0.28, -0.62)):
        cv.ellipse(cx + dx * s, cy + dy * s, s * 0.2, s * 0.24, color, alpha)


def eye(cv, cx, cy, r):
    # soft eye socket shading, then the big glossy eye
    cv.circle(cx, cy + 4, r + 10, (226, 168, 96), 0.55)
    cv.circle(cx, cy, r, BROWN)
    cv.circle(cx - r * 0.28, cy - r * 0.30, r * 0.42, (32, 20, 12))
    # big catch-light (the "aww" sparkle) + small secondary glint
    cv.circle(cx - r * 0.34, cy - r * 0.38, r * 0.30, (255, 255, 255))
    cv.circle(cx + r * 0.30, cy + r * 0.34, r * 0.13, (255, 255, 255), 0.9)
    # tiny eyelid arc on top for a soft, sleepy-sweet look
    cv.arc(cx, cy - 2, r + 2, math.pi * 1.15, math.pi * 1.85, 7, FUR_DARK, 0.8)


def draw_puppy(cv):
    # ---- background: warm cream gradient + sun glow behind the puppy
    cv.vgrad(CREAM_TOP, CREAM_BOT)
    cv.radial_glow(512, 480, 430, GLOW, 0.5)
    # faint floating hearts + paw prints for charm (kept soft, low alpha)
    heart(cv, 150, 170, 26, PINK, 0.28)
    heart(cv, 880, 140, 20, PINK, 0.24)
    heart(cv, 905, 830, 24, PINK, 0.22)
    heart(cv, 120, 800, 18, PINK, 0.20)
    paw_print(cv, 195, 420, 22, FUR_DARK, 0.16)
    paw_print(cv, 845, 470, 20, FUR_DARK, 0.14)
    paw_print(cv, 830, 700, 24, FUR_DARK, 0.13)

    # ---- soft ground shadow
    cv.ellipse(512, 905, 300, 42, (190, 130, 70), 0.28)
    cv.ellipse(512, 905, 210, 28, (170, 110, 55), 0.25)

    # ---- tail (attached: emerges from behind the body, wagging up)
    # drawn BEFORE the body so the body overlaps its base
    cv.ellipse(742, 812, 88, 34, FUR, 1.0, rot=0.62)
    cv.ellipse(792, 756, 40, 26, MUZZLE, 1.0, rot=0.62)

    # ---- body / chest (sitting puppy, chest forward)
    cv.ellipse(512, 800, 235, 185, FUR)
    cv.ellipse(512, 815, 175, 150, CHEST)          # pale chest patch
    # chest shading
    cv.ellipse(512, 880, 150, 90, (244, 214, 168), 0.6)

    # ---- front paws (two rounded paws at the bottom, toes suggested)
    for sx in (-1, 1):
        px = 512 + sx * 118
        cv.ellipse(px, 905, 92, 62, FUR)
        cv.ellipse(px, 900, 78, 48, MUZZLE, 0.9)
        for tdx in (-34, 0, 34):
            cv.thick_line(px + tdx, 872, px + tdx, 905, 5, FUR_DARK, 0.55)

    # ---- ears: big floppy ears framing the head (drawn BEFORE head)
    # left ear
    cv.ellipse(268, 470, 105, 185, EAR, 1.0, rot=0.38)
    cv.ellipse(272, 490, 68, 135, EAR_INNER, 1.0, rot=0.38)
    # right ear
    cv.ellipse(756, 470, 105, 185, EAR, 1.0, rot=-0.38)
    cv.ellipse(752, 490, 68, 135, EAR_INNER, 1.0, rot=-0.38)

    # ---- head: big round puppy head
    cv.ellipse(512, 480, 268, 238, FUR)
    # forehead highlight + cheek shading for soft volume
    cv.ellipse(512, 380, 200, 120, (242, 196, 128), 0.55)
    cv.ellipse(330, 560, 110, 90, (214, 156, 84), 0.35)
    cv.ellipse(694, 560, 110, 90, (214, 156, 84), 0.35)
    # forehead tuft: three little fur spikes
    cv.poly([(452, 262), (470, 218), (492, 262)], FUR)
    cv.poly([(492, 258), (512, 210), (534, 258)], FUR)
    cv.poly([(532, 262), (554, 218), (572, 262)], FUR)

    # ---- muzzle patch
    cv.ellipse(512, 585, 168, 118, MUZZLE)
    cv.ellipse(512, 600, 130, 88, (252, 234, 200), 0.7)

    # ---- eyes: oversized, glossy, the "aww" centrepiece
    eye(cv, 398, 445, 62)
    eye(cv, 626, 445, 62)
    # tiny raised brow tufts above the eyes
    cv.ellipse(398, 362, 34, 12, FUR_DARK, 0.7, rot=-0.12)
    cv.ellipse(626, 362, 34, 12, FUR_DARK, 0.7, rot=0.12)

    # ---- blush cheeks
    cv.ellipse(330, 545, 52, 30, BLUSH, 0.5)
    cv.ellipse(694, 545, 52, 30, BLUSH, 0.5)

    # ---- nose: soft rounded triangle, glossy
    cv.poly([(470, 545), (554, 545), (536, 585), (512, 596), (488, 585)],
            BROWN)
    cv.ellipse(495, 556, 16, 9, (255, 255, 255), 0.85, rot=-0.3)

    # ---- mouth: gentle "w" smile + little tongue peeking out
    cv.arc(476, 600, 34, math.pi * 0.15, math.pi * 0.85, 7, BROWN, 0.9)
    cv.arc(548, 600, 34, math.pi * 0.15, math.pi * 0.85, 7, BROWN, 0.9)
    # tongue between the smile curves
    cv.ellipse(512, 668, 34, 40, TONGUE)
    cv.ellipse(512, 664, 34, 26, (246, 150, 166))
    cv.thick_line(512, 648, 512, 690, 4, (214, 110, 128), 0.6)

    # ---- whisker dots (subtle, three per side)
    for sx in (-1, 1):
        for dy in (-6, 12, 30):
            cv.circle(512 + sx * 132, 585 + dy, 4, FUR_DARK, 0.5)

    # ---- little pink bow on the right ear (originality + charm)
    bx, by = 742, 330
    cv.poly([(bx, by), (bx - 52, by - 30), (bx - 52, by + 30)], BOW)
    cv.poly([(bx, by), (bx + 52, by - 30), (bx + 52, by + 30)], BOW)
    cv.circle(bx, by, 16, BOW_DARK)
    cv.circle(bx, by, 9, (240, 120, 138))

    # ---- a few sparkles around the head for a warm glow
    for (sx, sy, sr) in ((300, 250, 10), (730, 230, 8), (880, 330, 9),
                         (150, 300, 7)):
        cv.circle(sx, sy, sr, (255, 255, 255), 0.75)
        cv.circle(sx, sy, sr * 0.45, (255, 240, 200), 0.9)


def main():
    cv = Canvas(W, H)
    draw_puppy(cv)
    out = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    size = cv.save_png(out)
    print(f"wrote {out} ({size} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
