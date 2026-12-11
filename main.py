#!/usr/bin/env python3
"""The Fridge at 3 A.M. — one image, drawn with the standard library only.

Scene: inside a dark fridge, the leftovers hold a secret meeting around a
plate-table under the fridge bulb's spotlight. The milk carton stands guard
with a flashlight, the cake (one slice missing) pretends to be asleep, and
the little wall clock says 3:00.
"""
import math
import os
import struct
import zlib

W = H = 1024
S = 2                      # supersampling factor for anti-aliasing
CW, CH = W * S, H * S
canvas = bytearray(CW * CH * 3)

INK = (18, 24, 48)         # thick cartoon outline


def _blend(i, color, alpha):
    if alpha >= 1.0:
        canvas[i:i + 3] = bytes(color)
    elif alpha > 0.0:
        inv = 1.0 - alpha
        canvas[i] = int(canvas[i] * inv + color[0] * alpha)
        canvas[i + 1] = int(canvas[i + 1] * inv + color[1] * alpha)
        canvas[i + 2] = int(canvas[i + 2] * inv + color[2] * alpha)


def fill_rect(x, y, w, h, color, alpha=1.0):
    x0, y0 = max(0, int(x * S)), max(0, int(y * S))
    x1, y1 = min(CW, int((x + w) * S)), min(CH, int((y + h) * S))
    row = bytes(color) * max(0, x1 - x0)
    for yy in range(y0, y1):
        i = (yy * CW + x0) * 3
        if alpha >= 1.0:
            canvas[i:i + len(row)] = row
        else:
            for xx in range(x0, x1):
                _blend((yy * CW + xx) * 3, color, alpha)


def fill_ellipse(cx, cy, rx, ry, color, alpha=1.0):
    y0, y1 = int((cy - ry) * S), int((cy + ry) * S)
    for yy in range(max(0, y0), min(CH, y1 + 1)):
        dy = (yy / S - cy) / ry
        if abs(dy) >= 1.0:
            continue
        half = rx * math.sqrt(1.0 - dy * dy)
        x0 = max(0, int((cx - half) * S))
        x1 = min(CW, int((cx + half) * S))
        if alpha >= 1.0:
            i = (yy * CW + x0) * 3
            canvas[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)
        else:
            for xx in range(x0, x1):
                _blend((yy * CW + xx) * 3, color, alpha)


def fill_poly(pts, color, alpha=1.0):
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys) * S), int(max(ys) * S)
    n = len(pts)
    for yy in range(max(0, y0), min(CH, y1 + 1)):
        y = yy / S
        nodes = []
        for k in range(n):
            x_a, y_a = pts[k]
            x_b, y_b = pts[(k + 1) % n]
            if (y_a <= y < y_b) or (y_b <= y < y_a):
                nodes.append(x_a + (y - y_a) / (y_b - y_a) * (x_b - x_a))
        nodes.sort()
        for k in range(0, len(nodes) - 1, 2):
            x0 = max(0, int(nodes[k] * S))
            x1 = min(CW, int(nodes[k + 1] * S))
            if x1 <= x0:
                continue
            if alpha >= 1.0:
                i = (yy * CW + x0) * 3
                canvas[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)
            else:
                for xx in range(x0, x1):
                    _blend((yy * CW + xx) * 3, color, alpha)


def line(x1, y1, x2, y2, width, color, alpha=1.0):
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length * width / 2, dx / length * width / 2
    fill_poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
               (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color, alpha)
    fill_ellipse(x1, y1, width / 2, width / 2, color, alpha)
    fill_ellipse(x2, y2, width / 2, width / 2, color, alpha)


def arc(cx, cy, r, a0, a1, width, color):
    steps = 24
    prev = None
    for k in range(steps + 1):
        a = a0 + (a1 - a0) * k / steps
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, color)
        prev = p


def ellipse(cx, cy, rx, ry, color, outline=INK, ow=7):
    if outline:
        fill_ellipse(cx, cy, rx + ow / 2, ry + ow / 2, outline)
    fill_ellipse(cx, cy, rx, ry, color)


def poly(pts, color, outline=INK, ow=7):
    fill_poly(pts, color)
    if outline:
        for k in range(len(pts)):
            a, b = pts[k], pts[(k + 1) % len(pts)]
            line(a[0], a[1], b[0], b[1], ow, outline)


def rrect(x, y, w, h, r, color, outline=INK, ow=7):
    if outline:
        rrect(x - ow / 2, y - ow / 2, w + ow, h + ow, r + ow / 2, outline, None)
    fill_rect(x + r, y, w - 2 * r, h, color)
    fill_rect(x, y + r, w, h - 2 * r, color)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        fill_ellipse(cx, cy, r, r, color)


def eye(cx, cy, r, look_x=0, look_y=0):
    ellipse(cx, cy, r, r * 1.15, (255, 255, 255), INK, 5)
    fill_ellipse(cx + look_x, cy + look_y, r * 0.45, r * 0.52, INK)
    fill_ellipse(cx + look_x - r * 0.15, cy + look_y - r * 0.2,
                 r * 0.16, r * 0.16, (255, 255, 255))


def arm(x1, y1, x2, y2, color=(255, 214, 165)):
    line(x1, y1, x2, y2, 17, INK)
    line(x1, y1, x2, y2, 10, color)
    ellipse(x2, y2, 15, 15, color, INK, 5)


def foot(cx, cy, color):
    ellipse(cx, cy, 30, 13, color, INK, 5)


def draw():
    # ---- night kitchen darkness around the fridge opening
    for y in range(0, H, 4):
        t = y / H
        fill_rect(0, y, W, 4, (int(6 + 10 * t), int(12 + 16 * t),
                               int(34 + 26 * t)))
    # ---- fridge interior box
    rrect(34, 30, 956, 964, 46, (24, 48, 92), (140, 180, 220), 10)
    rrect(62, 58, 900, 908, 34, (16, 36, 74), None)
    # cold back-wall glow
    fill_ellipse(512, 470, 430, 400, (38, 74, 130), 0.55)
    fill_ellipse(512, 470, 300, 290, (52, 96, 152), 0.45)
    # door bins on the right edge
    for by in (300, 520):
        rrect(918, by, 44, 150, 14, (30, 62, 110), (110, 155, 200), 5)
    # shelves
    fill_rect(70, 252, 884, 14, (120, 165, 205))
    fill_rect(70, 252, 884, 5, (190, 220, 245))
    fill_rect(62, 856, 900, 18, (120, 165, 205))
    fill_rect(62, 856, 900, 6, (200, 228, 250))
    # sleepy jars on the top shelf (silhouettes, right side)
    for jx, jw, jh, jc in ((700, 62, 92, (90, 60, 120)),
                           (782, 52, 70, (60, 110, 90)),
                           (852, 58, 104, (130, 80, 60))):
        rrect(jx, 252 - jh, jw, jh, 12, jc, INK, 5)
        fill_rect(jx + 6, 252 - jh - 14, jw - 12, 16, (200, 205, 215))
    # crisper drawer front below the main shelf
    rrect(120, 884, 784, 64, 18, (26, 56, 102), (110, 155, 200), 5)
    rrect(432, 902, 160, 16, 8, (150, 190, 225), None)
    for vx, vc in ((200, (90, 190, 90)), (268, (240, 140, 60)), (756, (220, 80, 90))):
        ellipse(vx, 916, 26, 20, vc, INK, 4)
    # little stars of cold air
    for sx, sy in ((120, 340), (900, 180), (660, 330), (300, 300), (940, 760)):
        line(sx - 13, sy, sx + 13, sy, 5, (170, 210, 245))
        line(sx, sy - 13, sx, sy + 13, 5, (170, 210, 245))

    # ---- wall clock: exactly 3:00
    ellipse(168, 156, 76, 76, (245, 248, 255), INK, 8)
    for k in range(12):
        a = k * math.pi / 6
        line(168 + 58 * math.cos(a), 156 + 58 * math.sin(a),
             168 + 68 * math.cos(a), 156 + 68 * math.sin(a), 6, INK)
    line(168, 156, 168, 102, 10, INK)          # minute hand up
    line(168, 156, 216, 156, 13, (220, 60, 70))  # hour hand on 3
    ellipse(168, 156, 11, 11, INK, None)

    # ---- fridge bulb + spotlight cone over the meeting
    fill_poly([(512, 128), (268, 856), (776, 856)], (255, 214, 110), 0.20)
    fill_poly([(512, 128), (360, 856), (690, 856)], (255, 226, 150), 0.16)
    fill_ellipse(512, 118, 96, 96, (255, 220, 130), 0.35)
    rrect(486, 58, 52, 34, 8, (150, 160, 175), INK, 5)
    ellipse(512, 126, 40, 46, (255, 236, 160), INK, 6)
    arc(512, 132, 17, math.pi * 0.15, math.pi * 0.85, 5, (230, 170, 60))

    # ---- THE CAKE, pretending it was never touched (left)
    foot(150, 852, (90, 60, 120))
    foot(282, 852, (90, 60, 120))
    ellipse(216, 840, 140, 18, (12, 26, 54), None)      # shadow
    # body
    poly([(78, 596), (354, 596), (354, 806), (78, 806)],
         (255, 183, 205), INK, 8)
    fill_rect(78, 668, 276, 34, (255, 240, 246))        # cream layer
    fill_rect(78, 740, 276, 30, (255, 240, 246))
    line(78, 668, 354, 668, 5, (230, 130, 165))
    line(78, 740, 354, 740, 5, (230, 130, 165))
    # missing slice: dark wedge bitten out of the right side
    poly([(354, 600), (252, 676), (354, 772)], (16, 36, 74), INK, 7)
    poly([(354, 632), (288, 676), (354, 724)], (255, 224, 170), INK, 5)
    # top + frosting drips
    ellipse(216, 596, 140, 44, (255, 214, 230), INK, 8)
    for dx, dl in ((-110, 34), (-58, 52), (0, 30), (58, 46)):
        ellipse(216 + dx, 612 + dl // 2, 17, dl // 2 + 12,
                (255, 214, 230), None)
    # cherry + sprinkles
    line(150, 566, 176, 522, 6, (70, 140, 70))
    ellipse(148, 574, 25, 25, (225, 45, 75), INK, 6)
    fill_ellipse(140, 565, 8, 8, (255, 170, 185))
    for sx, sy, sc in ((120, 592, (80, 170, 255)), (196, 580, (255, 200, 60)),
                       (262, 594, (90, 210, 140)), (160, 606, (255, 120, 90))):
        line(sx - 10, sy, sx + 10, sy - 6, 7, sc)
    # innocent face: eyes shut, whistling, hands up
    arc(140, 700, 24, math.pi * 1.08, math.pi * 1.92, 8, INK)
    arc(226, 700, 24, math.pi * 1.08, math.pi * 1.92, 8, INK)
    ellipse(183, 748, 13, 16, (150, 60, 90), INK, 5)    # whistling mouth
    ellipse(104, 734, 20, 13, (255, 140, 170), None)    # blush
    ellipse(262, 734, 20, 13, (255, 140, 170), None)
    arm(84, 730, 40, 656)
    arm(330, 792, 392, 736)
    # crumb trail escaping to the right
    for cx, cy, cr in ((386, 826, 10), (424, 842, 8), (458, 828, 7),
                       (404, 800, 6)):
        ellipse(cx, cy, cr, cr * 0.8, (255, 224, 170), INK, 4)

    # ---- CHAIRMAN: leftover takeout box behind the table
    arm(462, 560, 398, 486)                              # raised arm
    arm(632, 560, 700, 500)                              # gavel arm
    line(700, 500, 748, 440, 13, (150, 100, 60))         # spoon handle
    ellipse(758, 428, 24, 32, (205, 215, 228), INK, 6)   # spoon head
    poly([(448, 470), (648, 470), (618, 668), (478, 668)],
         (250, 248, 240), INK, 8)
    poly([(448, 470), (398, 414), (500, 414), (512, 470)],
         (240, 236, 224), INK, 7)                        # left flap
    poly([(648, 470), (700, 414), (596, 414), (584, 470)],
         (240, 236, 224), INK, 7)                        # right flap
    fill_rect(470, 596, 156, 26, (225, 60, 70))          # red stripe
    ellipse(548, 578, 26, 26, (255, 240, 200), INK, 5)   # noodle swirl badge
    arc(548, 578, 16, 0.3, 5.6, 6, (240, 180, 80))
    eye(508, 500, 19, -3, 2)
    eye(588, 500, 19, -3, 2)
    arc(548, 532, 20, math.pi * 0.15, math.pi * 0.85, 7, INK)  # grin
    # ---- meeting table: a big plate
    ellipse(548, 846, 190, 18, (12, 26, 54), None)
    poly([(516, 724), (580, 724), (600, 842), (496, 842)],
         (170, 195, 220), INK, 7)
    ellipse(548, 700, 196, 52, (245, 250, 255), INK, 8)
    ellipse(548, 700, 148, 34, (214, 232, 248), None)
    # tiny snacks ON the table (they are the agenda)
    ellipse(452, 700, 26, 18, (255, 200, 90), INK, 5)
    ellipse(650, 698, 24, 17, (140, 220, 140), INK, 5)
    # chairman's paper agenda on the plate
    poly([(502, 668), (594, 668), (608, 712), (488, 712)],
         (255, 255, 255), INK, 5)
    for ly in (680, 691, 702):
        line(510, ly, 586, ly, 5, (150, 165, 190))

    # ---- CHEESE wedge, voting yes (front left of table)
    arm(398, 742, 352, 662)
    poly([(348, 820), (484, 820), (484, 648)], (255, 205, 70), INK, 8)
    for hx, hy, hr in ((440, 772, 17), (404, 796, 12), (458, 724, 11)):
        ellipse(hx, hy, hr, hr, (240, 170, 45), INK, 4)
    eye(428, 736, 13, 3, -2)
    eye(460, 730, 13, 3, -2)
    arc(444, 768, 15, math.pi * 0.1, math.pi * 0.8, 6, INK)
    foot(392, 848, (200, 90, 60))
    foot(452, 848, (200, 90, 60))

    # ---- EGG, voting yes (front right of table)
    arm(716, 736, 772, 656)
    ellipse(682, 742, 62, 82, (255, 252, 246), INK, 8)
    ellipse(682, 758, 36, 36, (255, 190, 60), INK, 6)
    eye(668, 752, 11, -2, -2)
    eye(698, 752, 11, -2, -2)
    arc(683, 778, 13, math.pi * 0.15, math.pi * 0.85, 6, INK)
    foot(652, 848, (90, 140, 200))
    foot(712, 848, (90, 140, 200))

    # ---- PICKLE, front and centre, both arms up
    arm(512, 768, 462, 696, (150, 220, 130))
    arm(584, 768, 634, 696, (150, 220, 130))
    rrect(504, 714, 88, 122, 42, (90, 190, 90), INK, 8)
    for bx, by in ((528, 776), (566, 800), (534, 822)):
        ellipse(bx, by, 7, 7, (60, 150, 65), None)
    eye(532, 762, 12, 0, -3)
    eye(564, 762, 12, 0, -3)
    ellipse(548, 796, 12, 15, (40, 100, 45), INK, 5)     # cheering mouth

    # ---- MILK CARTON guard with flashlight (right)
    fill_poly([(762, 648), (470, 560), (470, 760)],
              (255, 232, 150), 0.34)                     # flashlight beam
    foot(812, 852, (50, 80, 150))
    foot(892, 852, (50, 80, 150))
    ellipse(852, 842, 76, 15, (12, 26, 54), None)
    poly([(782, 520), (922, 520), (922, 828), (782, 828)],
         (250, 252, 255), INK, 8)
    poly([(782, 520), (852, 448), (922, 520)], (90, 160, 235), INK, 8)
    fill_rect(782, 700, 140, 52, (90, 160, 235))         # blue label band
    ellipse(852, 726, 26, 26, (255, 255, 255), INK, 5)  # badge
    poly([(852, 708), (858, 721), (872, 722), (861, 731), (865, 744),
          (852, 736), (839, 744), (843, 731), (832, 722), (846, 721)],
         (255, 205, 60), INK, 4)
    eye(822, 592, 18, -6, 0)                            # eyes on the meeting
    eye(880, 592, 18, -6, 0)
    line(800, 560, 842, 570, 9, INK)                    # stern brows
    line(904, 560, 862, 570, 9, INK)
    line(830, 648, 876, 648, 8, INK)                    # flat guard mouth
    arm(786, 680, 740, 652)                             # flashlight arm
    poly([(716, 624), (762, 640), (756, 676), (710, 660)],
         (240, 90, 80), INK, 6)
    ellipse(714, 642, 12, 20, (255, 240, 180), INK, 5)
    arm(920, 680, 962, 740)                             # other arm down

    # vignette corners
    for cx, cy in ((62, 58), (962, 58), (62, 966), (962, 966)):
        fill_ellipse(cx, cy, 190, 190, (4, 10, 28), 0.35)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        top = (2 * y) * CW * 3
        bot = (2 * y + 1) * CW * 3
        o = y * W * 3
        for x in range(W):
            i = x * 6
            j = o + x * 3
            out[j] = (canvas[top + i] + canvas[top + i + 3] +
                      canvas[bot + i] + canvas[bot + i + 3]) >> 2
            out[j + 1] = (canvas[top + i + 1] + canvas[top + i + 4] +
                          canvas[bot + i + 1] + canvas[bot + i + 4]) >> 2
            out[j + 2] = (canvas[top + i + 2] + canvas[top + i + 5] +
                          canvas[bot + i + 2] + canvas[bot + i + 5]) >> 2
    return out


def write_png(path, pixels):
    def chunk(tag, data):
        body = tag + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)


def main():
    draw()
    os.makedirs("/output", exist_ok=True)
    write_png("/output/entry.png", downsample())


if __name__ == "__main__":
    main()
