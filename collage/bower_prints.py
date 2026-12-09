"""Bower drawings saved as pictures, so a reel recipe can use them like any other picture (grounds, fit prints,
torn pieces): the pen Bower as book plates, the graphite Bower as sketchbook pages, close details from the 2x key
frames, and small pictures of the cut-paper and timber-and-green drawings. Each picture gets a sidecar .json
(credit "Drawing: Bower, from its building model", licence "Bower's own drawing").

Usage: python -P bower_prints.py      ->  photos/bower-drawn/*.jpg + *.json
Reads out/styles/<style>/frames/, out/styles/<style>-2x/frames/ and out/growth/six-bay-meadow-v2-rising/frames/.
"""
import json, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "photos", "bower-drawn")
FONTS = "C:/Windows/Fonts"
CREDIT = "Drawing: Bower, from its building model"
LICENCE = "Bower's own drawing"


def rgba(rel):
    im = cv2.imread(os.path.join(HERE, rel), cv2.IMREAD_UNCHANGED)
    if im is None:
        raise SystemExit("cannot read " + rel)
    return im


def frame(style, i, x2=False):
    d = "out/growth/six-bay-meadow-v2-rising" if style == "timber" else "out/styles/" + style
    return rgba("%s%s/frames/%04d.png" % (d, "-2x" if x2 and style != "timber" else ("-2x" if x2 else ""), i))


def bbox(*ims, pad=0.03):
    """The drawn Bower's box, from the pen frames (every style is registered to the same grid; some styles carry
    faint stray marks far from the building, which would shrink it)."""
    a = np.maximum(frame("pen", 0)[..., 3], frame("pen", 150)[..., 3])
    ys, xs = np.nonzero(a > 8)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    p = int(pad * (x1 - x0))
    h, w = a.shape
    return max(0, x0 - p), max(0, y0 - p), min(w, x1 + p), min(h, y1 + p)


def paper(w, h, seed, tone=(226, 232, 238), mottle=7.0, grain=3.0, foxing=0, edge=10.0):
    """A sheet of old paper, BGR float: an even tone, slow mottling, fine grain, darker towards the edges, and a
    few foxing spots."""
    rng = np.random.default_rng(seed)
    base = np.ones((h, w, 3), np.float32) * np.array(tone, np.float32)
    m = cv2.GaussianBlur(rng.standard_normal((h // 8 + 1, w // 8 + 1)).astype(np.float32), (0, 0), 6)
    m = cv2.resize(m / (np.abs(m).max() + 1e-6), (w, h), interpolation=cv2.INTER_CUBIC)
    g = cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), 0.8)
    g /= np.abs(g).max() + 1e-6
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.minimum.reduce([xx, w - 1 - xx, yy, h - 1 - yy]) / (0.08 * min(w, h))
    vig = np.clip(1 - d, 0, 1) ** 2
    out = base + (m * mottle + g * grain - vig * edge)[..., None] * np.array([1.15, 1.0, 0.85], np.float32)
    for _ in range(foxing):
        cx, cy, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(3, 14)
        s = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r))
        out -= s[..., None] * np.array([40, 30, 14], np.float32) * rng.uniform(0.3, 0.8)
    return out


def lay(sheet, im, box, x, y, scale, ink=(34, 36, 40), keep_colour=False):
    """The drawing's crop box laid on the sheet at x, y (top left), scaled; marks multiply into the paper."""
    x0, y0, x1, y1 = box
    crop = im[y0:y1, x0:x1].astype(np.float32)
    crop = cv2.resize(crop, (int(round((x1 - x0) * scale)), int(round((y1 - y0) * scale))), interpolation=cv2.INTER_AREA)
    a = crop[..., 3:4] / 255
    h, w = crop.shape[:2]
    if keep_colour:
        col = crop[..., :3]
    else:   # the drawing's own darkness, in a warm black ink
        lum = crop[..., :3].mean(axis=2, keepdims=True) / 255
        col = np.array(ink, np.float32) * (1 - lum) + sheet[y:y + h, x:x + w] * lum
    sheet[y:y + h, x:x + w] = sheet[y:y + h, x:x + w] * (1 - a) + col * a


def text(sheet, items):
    """items: (string, font file, size, (x, y), anchor, BGR colour)."""
    img = Image.fromarray(cv2.cvtColor(np.clip(sheet, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB))
    dr = ImageDraw.Draw(img)
    for s, f, size, xy, anchor, col in items:
        dr.text(xy, s, font=ImageFont.truetype(os.path.join(FONTS, f), size), fill=tuple(int(c) for c in col[::-1]), anchor=anchor)
    return cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2BGR).astype(np.float32)


def save(name, sheet, title, note=""):
    os.makedirs(OUT, exist_ok=True)
    cv2.imwrite(os.path.join(OUT, name + ".jpg"), np.clip(sheet, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 93])
    side = {"title": title, "credit": CREDIT, "licence": LICENCE, "kind": "drawing", "author": "Bower", "year": 2026}
    if note:
        side["note"] = note
    with open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8") as f:
        json.dump(side, f, indent=1, ensure_ascii=False)
    print("  %s.jpg  %dx%d  %s" % (name, sheet.shape[1], sheet.shape[0], title))


# -- the pen Bower as plates in a book ------------------------------------------------------------------------
def plate(name, frames, number, caption, seed, style="pen", labels=None):
    W, H = 2000, 2800
    sh = paper(W, H, seed, tone=(214, 226, 236), foxing=9)
    ims = [frame(style, i) for i in frames]
    box = bbox(frame(style, 150), frame(style, 0))
    bw, bh = box[2] - box[0], box[3] - box[1]
    INK = (40, 40, 44)
    items = [("Bower, from its building model.", "georgiai.ttf", 34, (230, 170), "ls", (90, 96, 104)),
             ("Plate %d." % number, "georgia.ttf", 38, (W - 230, 170), "rs", (90, 96, 104))]
    if len(ims) == 1:
        s = (W - 380) / bw
        lay(sh, ims[0], box, 190, int(H * 0.47 - bh * s / 2), s, INK)
    else:   # a grid of stages, numbered like the figures of a plate
        cols, rows = 2, (len(ims) + 1) // 2
        cw, ch = (W - 300) // cols, (H - 620) // rows
        s = min((cw - 40) / bw, (ch - 90) / bh)
        for k, im in enumerate(ims):
            cx, cy = 150 + (k % cols) * cw + cw // 2, 300 + (k // cols) * ch + ch // 2
            lay(sh, im, box, int(cx - bw * s / 2), int(cy - bh * s / 2), s, INK)
            items.append(("Fig. %d." % (k + 1) if not labels else labels[k], "georgiai.ttf", 34,
                          (cx, int(cy + bh * s / 2 + 52)), "ms", (80, 86, 94)))
    cv2.rectangle(sh, (150, 210), (W - 150, H - 330), (120, 128, 136), 2)
    items.append((caption, "georgia.ttf", 56, (W // 2, H - 205), "ms", (60, 64, 70)))
    sh = text(sh, items)
    save(name, sh, "Bower, plate %d: %s" % (number, caption.strip(".")))


# -- the graphite Bower as sketchbook pages -----------------------------------------------------------------
def sketch(name, i, note, seed, tilt=-2.0):
    W, H = 2000, 2600
    sh = paper(W, H, seed, tone=(222, 234, 240), mottle=4, grain=2.5, foxing=2, edge=6)
    im = frame("graphite", i)
    box = bbox(frame("graphite", 150), frame("graphite", 0))
    bw, bh = box[2] - box[0], box[3] - box[1]
    s = (W - 300) / bw
    lay(sh, im, box, 150, int(H * 0.44 - bh * s / 2), s, (70, 72, 76))
    sh = text(sh, [(note, "Inkfree.ttf", 64, (220, H - 470), "ls", (96, 98, 102))])
    M = cv2.getRotationMatrix2D((W / 2, H / 2), tilt, 1.0)   # the note and drawing a little off square, as by hand
    sh = cv2.warpAffine(sh, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    save(name, sh, "Bower, sketchbook page: " + note)


# -- close details, full-bleed tall crops from the 2x key frames ---------------------------------------------------
def detail(name, style, i, view, seed, what, colour=False):
    im = frame(style, i, x2=True)
    ih, iw = im.shape[:2]
    cx, cy, vw = view
    w = int(vw * iw); h = int(w * 16 / 9)
    x0, y0 = int(cx * iw - w / 2), int(cy * ih - h / 2)
    x0, y0 = max(0, min(iw - w, x0)), max(0, min(ih - h, y0))
    sh = paper(w, h, seed, tone=(214, 226, 236) if style == "pen" else (222, 234, 240), mottle=5, grain=2.5, edge=0)
    lay(sh, im, (x0, y0, x0 + w, y0 + h), 0, 0, 1.0, (40, 40, 44) if style == "pen" else (70, 72, 76), keep_colour=colour)
    save(name, sh, "Bower, %s drawing: %s" % (style, what))


# -- small pictures: the drawing alone on a little sheet ------------------------------------------------------------
def small(name, style, i, seed, what, colour=True):
    im = frame(style, i)
    box = bbox(frame(style, 150), frame(style, 0), pad=0.06)
    bw, bh = box[2] - box[0], box[3] - box[1]
    sh = paper(bw, bh, seed, tone=(220, 230, 236), mottle=4, grain=2, edge=4)
    lay(sh, im, box, 0, 0, 1.0, keep_colour=colour)
    save(name, sh, "Bower, %s: %s" % (style if style != "timber" else "timber and green", what))


# -- cut-outs: the drawing alone as RGBA, cropped to the Bower (stray marks far from it dropped), for "figures" ------
def cutout(name, style, i, what):
    im = frame(style, i).copy()
    x0, y0, x1, y1 = bbox(pad=0.04)
    im = im[y0:y1, x0:x1]
    os.makedirs(OUT, exist_ok=True)
    cv2.imwrite(os.path.join(OUT, name + ".png"), im)
    side = {"title": "Bower, %s drawing, cut out: %s" % (style, what), "credit": CREDIT, "licence": LICENCE, "kind": "drawing",
            "author": "Bower", "year": 2026}
    with open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8") as f:
        json.dump(side, f, indent=1, ensure_ascii=False)
    print("  %s.png  %dx%d" % (name, im.shape[1], im.shape[0]))


if __name__ == "__main__":
    print("photos/bower-drawn/")
    plate("pen-plate-bare", [0], 1, "Bower. \u2014 The timber, bare.", 11)
    plate("pen-plate-mid", [72], 2, "Bower. \u2014 The climbers on its cables.", 12)
    plate("pen-plate-grown", [150], 3, "Bower. \u2014 Grown over.", 13)
    plate("pen-plate-stages", [0, 51, 96, 150], 4, "Bower. \u2014 Four stages of its growth.", 14)
    sketch("graphite-page-bare", 0, "the bower \u2014 bare timber, six bays", 21, tilt=-1.5)
    sketch("graphite-page-mid", 72, "climbers taking the cables", 22, tilt=1.2)
    sketch("graphite-page-grown", 150, "grown over", 23, tilt=-0.8)
    detail("pen-detail-foot", "pen", 150, (0.44, 0.62, 0.20), 31, "a foot")
    detail("pen-detail-foot-bare", "pen", 0, (0.44, 0.62, 0.20), 32, "a foot, bare")
    detail("pen-detail-arch", "pen", 150, (0.30, 0.50, 0.20), 33, "an arch")
    detail("pen-detail-crown", "pen", 150, (0.47, 0.34, 0.18), 34, "the crown")
    detail("graphite-detail-arch", "graphite", 150, (0.60, 0.42, 0.20), 35, "an arch shoulder")
    detail("graphite-detail-foot-bare", "graphite", 0, (0.44, 0.62, 0.20), 36, "a foot, bare")
    detail("graphite-detail-crown", "graphite", 150, (0.47, 0.34, 0.18), 37, "the crown")
    small("cutpaper-grown", "cutpaper", 150, 41, "grown")
    small("timber-bare", "timber", 0, 42, "bare")
    small("timber-grown", "timber", 150, 43, "grown")
    small("stipple-grown", "stipple", 150, 44, "grown")
    cutout("graphite-cut-grown", "graphite", 150, "grown")
    cutout("pen-cut-grown", "pen", 150, "grown")
