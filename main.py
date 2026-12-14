#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted kitchen robot hoists its first sourdough.

Draws the whole scene procedurally with Pillow at 2x supersampling,
then downscales to a 1024x1024 PNG.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

SS = 2                      # supersample factor
W = 1024 * SS
rng = random.Random(1214)


def sc(v):
    return v * SS


def box(x0, y0, x1, y1):
    return [sc(x0), sc(y0), sc(x1), sc(y1)]


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vgrad(img, top, bottom, y0=0, y1=1024):
    d = ImageDraw.Draw(img)
    steps = int(sc(y1 - y0))
    for i in range(steps):
        d.line([(0, sc(y0) + i), (W, sc(y0) + i)],
               fill=mix(top, bottom, i / max(steps - 1, 1)))


def glow(base, cx, cy, r, colour, peak=90):
    """Soft radial light: stacked translucent ellipses, blurred."""
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rings = 26
    for i in range(rings, 0, -1):
        rr = r * i / rings
        alpha = int(peak * (1 - i / rings) ** 1.6)
        d.ellipse(box(cx - rr, cy - rr, cx + rr, cy + rr),
                  fill=colour + (alpha,))
    layer = layer.filter(ImageFilter.GaussianBlur(sc(18)))
    base.alpha_composite(layer)


def capsule(d, p0, p1, width, fill):
    d.line([sc(p0[0]), sc(p0[1]), sc(p1[0]), sc(p1[1])],
           fill=fill, width=int(sc(width)))
    for p in (p0, p1):
        r = width / 2
        d.ellipse(box(p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=fill)


def blob_points(cx, cy, rx, ry, wobble, phase=0.0, n=90, droop=0.0):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        w = 1 + wobble * math.sin(3 * t + phase) + 0.5 * wobble * math.sin(5 * t)
        x = cx + rx * w * math.cos(t)
        y = cy + ry * w * math.sin(t)
        # right-hand side sags downward: the loaf's comic droop
        if math.cos(t) > 0:
            y += droop * math.cos(t) ** 2 * (0.55 + 0.45 * math.sin(t))
        pts.append((sc(x), sc(y)))
    return pts


def shaded_blob(base, cx, cy, rx, ry, wobble, phase, droop,
                light, mid, dark, outline):
    """A plump form with top-light gradient shading, clipped to its silhouette."""
    pts = blob_points(cx, cy, rx, ry, wobble, phase, droop=droop)
    mask = Image.new("L", (W, W), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    shade = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    top, bot = cy - ry - droop, cy + ry + droop
    steps = int(sc(bot - top))
    for i in range(steps):
        t = i / max(steps - 1, 1)
        col = mix(light, mid, t / 0.55) if t < 0.55 else mix(mid, dark, (t - 0.55) / 0.45)
        sd.line([(0, sc(top) + i), (W, sc(top) + i)], fill=col + (255,))
    # warm bounce from lower-left, cool-ish rim on the right
    glow(shade, cx - rx * 0.55, cy + ry * 0.5, rx * 0.9, (255, 190, 120), 60)
    shade.putalpha(mask)
    base.alpha_composite(shade)
    d = ImageDraw.Draw(base)
    d.line(pts + [pts[0]], fill=outline, width=int(sc(5)), joint="curve")
    return mask


def speckles(d, cx, cy, rx, ry, count, colour, rmax=4.5, alpha=200):
    for _ in range(count):
        a = rng.uniform(0, 2 * math.pi)
        rr = math.sqrt(rng.random())
        x, y = cx + rx * rr * math.cos(a), cy + ry * rr * math.sin(a)
        r = rng.uniform(1.2, rmax)
        d.ellipse(box(x - r, y - r * 0.7, x + r, y + r * 0.7),
                  fill=colour + (rng.randint(alpha // 2, alpha),))


def puff(base, cx, cy, r, alpha=120):
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(9):
        ox, oy = rng.uniform(-r, r) * 0.7, rng.uniform(-r, r) * 0.45
        rr = r * rng.uniform(0.45, 0.85)
        d.ellipse(box(cx + ox - rr, cy + oy - rr * 0.75,
                      cx + ox + rr, cy + oy + rr * 0.75),
                  fill=(255, 252, 244, alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(sc(10)))
    base.alpha_composite(layer)


# ---------------------------------------------------------------- kitchen
def kitchen(img):
    vgrad(img, (250, 222, 178), (238, 183, 128))
    d = ImageDraw.Draw(img)
    # subtle wall tiles
    for y in range(90, 700, 86):
        d.line([(0, sc(y)), (W, sc(y))], fill=(232, 190, 140), width=int(sc(3)))
    for x in range(60, 1024, 128):
        d.line([(sc(x), 0), (sc(x), sc(700))], fill=(235, 196, 148), width=int(sc(3)))

    # arched window, left, morning sun
    d.rounded_rectangle(box(66, 92, 322, 470), radius=sc(120),
                        fill=(255, 240, 196), outline=(146, 96, 58), width=int(sc(14)))
    d.rounded_rectangle(box(88, 114, 300, 448), radius=sc(100), fill=(255, 226, 158))
    glow(img, 194, 240, 210, (255, 214, 130), 130)
    d = ImageDraw.Draw(img)
    d.ellipse(box(120, 150, 222, 252), fill=(255, 246, 205))          # sun disc
    for (hx, hy, hr) in [(152, 416, 54), (246, 424, 50)]:  # hills, inside the glass
        d.ellipse(box(hx - hr, hy - hr * 0.5, hx + hr, hy + hr * 0.5),
                  fill=(196, 196, 128))
    d.line([(sc(194), sc(104)), (sc(194), sc(458))], fill=(146, 96, 58), width=int(sc(10)))
    d.line([(sc(78), sc(286)), (sc(310), sc(286))], fill=(146, 96, 58), width=int(sc(10)))
    # gingham curtains
    for cx0 in (66, 262):
        for i in range(5):
            col = (214, 96, 82) if i % 2 == 0 else (246, 226, 205)
            d.rounded_rectangle(box(cx0 + i * 13, 92, cx0 + i * 13 + 16, 330),
                                radius=sc(8), fill=col)
    # light shaft slanting across the room
    shaft = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    ImageDraw.Draw(shaft).polygon(
        [(sc(120), sc(150)), (sc(320), sc(430)), (sc(760), sc(880)), (sc(430), sc(880))],
        fill=(255, 224, 150, 46))
    img.alpha_composite(shaft.filter(ImageFilter.GaussianBlur(sc(26))))

    # shelf with jars, right
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box(700, 300, 976, 326), radius=sc(8), fill=(150, 98, 58))
    d.rounded_rectangle(box(700, 300, 976, 312), radius=sc(6), fill=(178, 124, 78))
    jars = [(724, 196, 64, (240, 226, 196), (190, 84, 66)),
            (806, 168, 72, (250, 240, 214), (84, 128, 116)),
            (896, 208, 58, (238, 214, 178), (214, 150, 70))]
    for jx, jy, jw, body, lid in jars:
        d.rounded_rectangle(box(jx, jy, jx + jw, 300), radius=sc(14), fill=body,
                            outline=(168, 128, 92), width=int(sc(4)))
        d.rounded_rectangle(box(jx - 3, jy - 20, jx + jw + 3, jy + 4),
                            radius=sc(8), fill=lid)
        d.rounded_rectangle(box(jx + 9, jy + 34, jx + 22, 282),
                            radius=sc(6), fill=(255, 255, 248))
    # hanging utensils under the shelf
    for ux, kind in [(742, "spoon"), (812, "whisk"), (884, "ladle"), (942, "spatula")]:
        d.line([(sc(ux), sc(326)), (sc(ux), sc(372))], fill=(120, 84, 52), width=int(sc(6)))
        if kind == "whisk":
            for k in (-16, -8, 0, 8, 16):
                d.arc(box(ux - 22 + k // 2, 372, ux + 22 + k // 2, 452),
                      start=300, end=240, fill=(150, 150, 158), width=int(sc(4)))
        elif kind == "spatula":
            d.rounded_rectangle(box(ux - 20, 396, ux + 20, 456), radius=sc(10),
                                fill=(196, 120, 84))
            d.line([(sc(ux), sc(372)), (sc(ux), sc(400))], fill=(150, 98, 58), width=int(sc(9)))
        else:
            d.ellipse(box(ux - 20, 372, ux + 20, 432), fill=(172, 172, 180),
                      outline=(128, 128, 138), width=int(sc(4)))
            d.ellipse(box(ux - 12, 382, ux + 8, 416), fill=(205, 205, 214))

    # bunting across the top
    d.arc(box(-80, -190, 1104, 150), start=18, end=162, fill=(150, 98, 58), width=int(sc(4)))
    flag_cols = [(214, 96, 82), (240, 178, 92), (110, 160, 140), (246, 226, 205)]
    for i in range(11):
        t = i / 10
        fx = 60 + 904 * t
        fy = 62 + 66 * math.sin(math.pi * t)
        d.polygon([(sc(fx - 26), sc(fy)), (sc(fx + 26), sc(fy)), (sc(fx), sc(fy + 52))],
                  fill=flag_cols[i % 4])

    # counter
    vgrad(img, (186, 126, 76), (138, 86, 48), y0=756, y1=1024)
    d = ImageDraw.Draw(img)
    d.rectangle(box(0, 756, 1024, 786), fill=(208, 150, 96))
    for y in (838, 920):
        d.line([(0, sc(y)), (W, sc(y))], fill=(122, 74, 42), width=int(sc(5)))
    for i in range(26):  # wood grain
        gy = rng.uniform(800, 1010)
        gx = rng.uniform(0, 900)
        d.line([(sc(gx), sc(gy)), (sc(gx + rng.uniform(60, 150)), sc(gy))],
               fill=(158, 104, 62), width=int(sc(3)))
    # checked cloth runner under the hero
    for i in range(9):
        for j in range(2):
            if (i + j) % 2 == 0:
                d.rectangle(box(212 + i * 67, 786 + j * 34, 212 + (i + 1) * 67, 786 + (j + 1) * 34),
                            fill=(222, 120, 100))
    d.rectangle(box(212, 786, 815, 854), outline=(196, 96, 78), width=int(sc(5)))


def props(img):
    d = ImageDraw.Draw(img)
    # flour sack, left of robot, spilling
    d.rounded_rectangle(box(128, 636, 268, 792), radius=sc(26), fill=(238, 222, 192),
                        outline=(188, 158, 116), width=int(sc(5)))
    d.rounded_rectangle(box(128, 636, 268, 686), radius=sc(22), fill=(222, 200, 162))
    d.ellipse(box(150, 618, 246, 662), fill=(255, 253, 246))            # flour mound
    d.ellipse(box(168, 712, 228, 762), outline=(190, 96, 78), width=int(sc(6)))
    for k in range(3):                                                  # wheat sprig
        yy = 724 + k * 12
        d.line([(sc(198), sc(yy + 14)), (sc(182), sc(yy))], fill=(190, 150, 80), width=int(sc(5)))
        d.line([(sc(198), sc(yy + 14)), (sc(214), sc(yy))], fill=(190, 150, 80), width=int(sc(5)))
    # mixing bowl, right
    d.pieslice(box(742, 590, 946, 790), start=0, end=180, fill=(96, 148, 138),
               outline=(66, 110, 102), width=int(sc(5)))
    d.ellipse(box(742, 648, 946, 700), fill=(122, 176, 164))
    d.ellipse(box(762, 656, 926, 692), fill=(255, 250, 238))            # leftover dough
    capsule(d, (884, 606), (826, 676), 17, (196, 140, 88))              # wooden spoon
    d.ellipse(box(856, 576, 912, 632), fill=(210, 156, 102),
              outline=(168, 116, 70), width=int(sc(4)))
    # rolling pin in front
    capsule(d, (690, 866), (918, 836), 44, (222, 178, 126))
    capsule(d, (656, 870), (694, 866), 20, (172, 116, 70))
    capsule(d, (914, 837), (952, 832), 20, (172, 116, 70))
    speckles(d, 800, 850, 130, 22, 60, (255, 253, 246), 4)
    # scattered flour on the counter
    speckles(d, 512, 830, 330, 46, 240, (255, 253, 246), 5, 170)
    speckles(d, 210, 800, 120, 26, 90, (255, 253, 246), 5, 190)


# ------------------------------------------------------------------- hero
def robot_and_loaf(img):
    d = ImageDraw.Draw(img)
    # soft contact shadow
    shadow = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse(box(330, 806, 700, 884), fill=(90, 48, 24, 110))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(sc(16))))
    d = ImageDraw.Draw(img)

    teal, teal_dark = (92, 158, 150), (58, 112, 106)
    cream, cream_dark = (252, 240, 218), (226, 200, 164)

    # stubby legs + big shoes, planted proudly apart
    for hip, foot in [((462, 724), (428, 824)), ((562, 724), (600, 824))]:
        capsule(d, hip, (foot[0], foot[1] - 26), 42, teal_dark)
        d.rounded_rectangle(box(foot[0] - 52, foot[1] - 34, foot[0] + 58, foot[1] + 14),
                            radius=sc(22), fill=(214, 96, 82),
                            outline=(166, 66, 54), width=int(sc(5)))
        d.rounded_rectangle(box(foot[0] - 52, foot[1] - 4, foot[0] + 58, foot[1] + 14),
                            radius=sc(9), fill=(246, 226, 205))

    # arms first (behind loaf, in front of body): raised in triumph
    # left arm thrusts high; right arm strains lower under the sagging end
    for shoulder, elbow, hand in [((408, 596), (322, 462), (352, 316)),
                                  ((616, 596), (716, 512), (694, 428))]:
        capsule(d, shoulder, elbow, 46, teal)
        capsule(d, elbow, hand, 40, teal)
        d.ellipse(box(elbow[0] - 27, elbow[1] - 27, elbow[0] + 27, elbow[1] + 27),
                  fill=teal_dark)
        for fx in (-20, 0, 20):  # three stubby fingers gripping the crust
            capsule(d, hand, (hand[0] + fx, hand[1] - 34), 17, cream)
        d.ellipse(box(hand[0] - 30, hand[1] - 30, hand[0] + 30, hand[1] + 30),
                  fill=cream, outline=cream_dark, width=int(sc(4)))

    # round belly body with a little oven-door tummy
    shaded_blob(img, 512, 636, 138, 128, 0.012, 0.4, 0,
                (255, 248, 230), cream, cream_dark, (188, 156, 116))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box(452, 618, 572, 716), radius=sc(26), fill=(70, 60, 66),
                        outline=teal_dark, width=int(sc(8)))
    glow(img, 512, 668, 52, (255, 160, 70), 110)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(box(452, 618, 572, 716), radius=sc(26),
                        outline=teal_dark, width=int(sc(8)))
    d.line([(sc(470), sc(640)), (sc(554), sc(640))], fill=(255, 196, 110), width=int(sc(7)))
    for bx, col in [(470, (214, 96, 82)), (512, (240, 178, 92)), (554, (110, 160, 140))]:
        d.ellipse(box(bx - 13, 570, bx + 13, 596), fill=col,
                  outline=(150, 116, 84), width=int(sc(4)))
    # heart badge: it baked with love
    hx, hy, hs = 416, 606, 19
    d.polygon([(sc(hx), sc(hy + hs)), (sc(hx - hs), sc(hy - hs * 0.2)),
               (sc(hx), sc(hy - hs * 0.55)), (sc(hx + hs), sc(hy - hs * 0.2))],
              fill=(222, 92, 92))
    d.ellipse(box(hx - hs, hy - hs, hx, hy - hs * 0.1), fill=(222, 92, 92))
    d.ellipse(box(hx, hy - hs, hx + hs, hy - hs * 0.1), fill=(222, 92, 92))

    # head: big dome, face screen, hopeful upturned eyes
    shaded_blob(img, 512, 446, 122, 104, 0.01, 1.2, 0,
                (255, 250, 234), cream, (216, 188, 150), (188, 156, 116))
    d = ImageDraw.Draw(img)
    for ex in (384, 640):  # ear dials
        d.ellipse(box(ex - 26, 420, ex + 26, 472), fill=teal,
                  outline=teal_dark, width=int(sc(5)))
        d.ellipse(box(ex - 10, 436, ex + 10, 456), fill=(240, 178, 92))
    # tiny chef hat, knocked askew by the effort, peeking left of the loaf
    for hx, hy, hr in [(404, 362, 34), (440, 344, 40), (476, 360, 32)]:
        d.ellipse(box(hx - hr, hy - hr, hx + hr, hy + hr), fill=(255, 253, 248),
                  outline=(216, 196, 170), width=int(sc(4)))
    d.rounded_rectangle(box(398, 376, 492, 406), radius=sc(12), fill=(250, 244, 232),
                        outline=(216, 196, 170), width=int(sc(4)))
    # face screen
    d.rounded_rectangle(box(424, 392, 600, 512), radius=sc(52), fill=(52, 48, 58))
    glow(img, 512, 430, 120, (120, 170, 190), 46)
    d = ImageDraw.Draw(img)
    for ex in (474, 550):  # huge shining eyes gazing up at the loaf
        d.ellipse(box(ex - 27, 404, ex + 27, 466), fill=(255, 252, 244))
        d.ellipse(box(ex - 15, 402, ex + 15, 440), fill=(40, 36, 48))
        d.ellipse(box(ex - 9, 406, ex + 5, 422), fill=(255, 255, 255))
        d.ellipse(box(ex + 3, 426, ex + 12, 435), fill=(255, 255, 255))
    d.arc(box(442, 392, 506, 428), start=205, end=320, fill=(255, 240, 220), width=int(sc(7)))
    d.arc(box(518, 392, 582, 428), start=220, end=335, fill=(255, 240, 220), width=int(sc(7)))
    # open delighted mouth
    d.pieslice(box(484, 452, 540, 506), start=8, end=172, fill=(255, 240, 220))
    d.pieslice(box(494, 470, 530, 502), start=15, end=165, fill=(226, 110, 110))
    # rosy cheeks (on the cream, either side of the screen)
    for cx in (410, 614):
        d.ellipse(box(cx - 24, 472, cx + 24, 502), fill=(246, 150, 138, 190))
    # flour dusting all over the hero (kept off the face screen's shine)
    speckles(d, 512, 372, 104, 30, 60, (255, 253, 246), 4.5, 200)
    speckles(d, 512, 640, 126, 112, 130, (255, 253, 246), 5.5, 190)
    speckles(d, 344, 470, 52, 120, 50, (255, 253, 246), 4.5, 190)
    speckles(d, 688, 500, 52, 110, 50, (255, 253, 246), 4.5, 190)
    for px, py, pr in [(452, 392, 30), (586, 700, 36), (430, 660, 26)]:
        puff(img, px, py, pr, 55)                                       # flour patches

    # THE LOAF: proudly hoisted, hilariously lopsided, right side sagging
    # left shoulder thrust high, right end sagging down past the robot's ear:
    # one clear visual punchline, readable even as a thumbnail
    mask = shaded_blob(img, 500, 216, 244, 102, 0.03, 0.7, droop=168,
                       light=(252, 202, 122), mid=(224, 148, 72),
                       dark=(150, 86, 40), outline=(118, 64, 32))
    # extra hanging lobe: the sagging end bulges down toward the right hand
    shaded_blob(img, 686, 352, 60, 84, 0.04, 2.1, 0,
                (246, 188, 110), (218, 142, 68), (146, 84, 40), (118, 64, 32))
    d = ImageDraw.Draw(img)
    # scored slashes opening along the high left shoulder
    for sx, sy, ln in [(348, 182, 96), (448, 154, 108), (546, 166, 90)]:
        d.arc(box(sx - ln // 2, sy - 26, sx + ln // 2, sy + 40),
              start=195, end=345, fill=(255, 234, 190), width=int(sc(18)))
        d.arc(box(sx - ln // 2, sy - 18, sx + ln // 2, sy + 46),
              start=205, end=335, fill=(196, 118, 56), width=int(sc(6)))
    # crease where the sagging end folds over like a tired ear
    d.arc(box(596, 210, 756, 430), start=285, end=95, fill=(138, 78, 38), width=int(sc(10)))
    d.arc(box(622, 238, 744, 420), start=290, end=90, fill=(248, 202, 136), width=int(sc(13)))
    # flour dust on the crust
    speckles(d, 452, 182, 185, 58, 150, (255, 250, 238), 5, 205)
    speckles(d, 688, 356, 58, 76, 55, (255, 250, 238), 4.5, 185)
    # one brave steam curl off the high shoulder: still warm from the oven
    pts = [(sc(404 + 13 * math.sin(k / 8)), sc(106 - k * 2.7)) for k in range(15)]
    d.line(pts, fill=(255, 250, 238), width=int(sc(8)), joint="curve")

    # flour cloud bursting around the triumph
    for cx, cy, r, a in [(256, 316, 58, 90), (786, 316, 60, 90), (500, 96, 48, 55)]:
        puff(img, cx, cy, r, a)
    d = ImageDraw.Draw(img)
    speckles(d, 512, 320, 350, 200, 150, (255, 253, 246), 4, 150)       # airborne flour
    # sparkles of pure pride
    for sx, sy, sr in [(250, 170, 20), (788, 150, 24), (838, 420, 17), (196, 470, 15)]:
        d.polygon([(sc(sx), sc(sy - sr)), (sc(sx + sr * 0.28), sc(sy - sr * 0.28)),
                   (sc(sx + sr), sc(sy)), (sc(sx + sr * 0.28), sc(sy + sr * 0.28)),
                   (sc(sx), sc(sy + sr)), (sc(sx - sr * 0.28), sc(sy + sr * 0.28)),
                   (sc(sx - sr), sc(sy)), (sc(sx - sr * 0.28), sc(sy - sr * 0.28))],
                  fill=(255, 214, 110))


def finish(img):
    # warm vignette to pull the eye to centre-frame
    vig = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(vig)
    for i in range(30):
        inset = i * 14
        d.rounded_rectangle(box(inset, inset, 1024 - inset, 1024 - inset),
                            radius=sc(160), outline=(96, 52, 28, 7), width=int(sc(16)))
    img.alpha_composite(vig.filter(ImageFilter.GaussianBlur(sc(30))))
    glow(img, 512, 400, 430, (255, 206, 140), 42)
    return img.convert("RGB").resize((1024, 1024), Image.LANCZOS)


def main():
    img = Image.new("RGBA", (W, W), (250, 222, 178, 255))
    kitchen(img)
    props(img)
    robot_and_loaf(img)
    out = finish(img)
    dest = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(dest, exist_ok=True)
    path = os.path.join(dest, "entry.png")
    out.save(path, optimize=True)
    print(f"wrote {path} {out.size[0]}x{out.size[1]} {os.path.getsize(path)} bytes")


if __name__ == "__main__":
    main()
