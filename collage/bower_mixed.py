"""Bower drawings as pictures, for reels where the Bower is one more piece of the material rather than a figure locked
in the middle: the reels the-prints-mixed and the-woods-mixed. Each picture lands in photos/bower-drawn/ with a sidecar
(credit, licence), so garden.py takes it as a ground, a torn piece or a fill like any other picture.

  python -P bower_mixed.py [prints] [woods] [--check]

prints: the cut-paper Bower as a woodblock-format sheet (paper margin, keyline, graded sky and ground, a plain cartouche
        where a print carries its title, no lettering), bare, mid-growth and grown; and two full-frame details from the
        2x key frames (the crown, the foot), on the same paper.
woods:  the timber-and-green Bower put into a landscape photograph at a believable size and place (at the end of a
        path, far off in fog, half behind a trunk), toned to the photograph's light and haze, with the trunk in front of
        it where one is listed; the photograph's own credit and licence carried into the sidecar.
--check also writes out/pictures/sheet-bower-drawn.jpg, every picture made, with its tall 9:16 crop marked.
Not engine code: it only writes pictures.
"""
import json, os, sys
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "photos", "bower-drawn")
COMMONS = os.path.join(HERE, "photos", "commons")
OWN = {"credit": "Drawing: Bower, from its building model", "licence": "Bower's own drawing"}

def rgba(path):
    im = cv2.imread(os.path.join(HERE, path), cv2.IMREAD_UNCHANGED)
    if im is None:
        raise SystemExit("no picture at %s" % path)
    return im

def boxed(im):
    ys, xs = np.nonzero(im[..., 3] > 8)
    return im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

def save(name, im, side):
    os.makedirs(OUT, exist_ok=True)
    cv2.imwrite(os.path.join(OUT, name + ".jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 94])
    json.dump(side, open(os.path.join(OUT, name + ".json"), "w", encoding="utf8"), indent=1)
    print("  %s.jpg  %dx%d" % (name, im.shape[1], im.shape[0]))

def lay(dst, src, x, y):
    """src BGRA laid on dst (float BGR) with its top-left at (x, y), clipped."""
    h, w = src.shape[:2]
    H, W = dst.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x0 >= x1 or y0 >= y1:
        return
    s = src[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    a = s[..., 3:4] / 255
    dst[y0:y1, x0:x1] = dst[y0:y1, x0:x1] * (1 - a) + s[..., :3] * a

# -- paper, as the prints are printed on: warm, a little uneven, with fibre
def washi(h, w, seed, base=(212, 226, 236)):                 # BGR of a warm ivory
    rng = np.random.default_rng(seed)
    g = np.empty((h, w, 3), np.float32); g[:] = base
    fine = cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), 1.2) * 3.0
    blot = cv2.resize(rng.normal(0, 1, (h // 25 + 2, w // 25 + 2)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) * 1.2
    fib = np.zeros((h, w), np.float32)                       # short fibres
    for _ in range(int(h * w / 9000)):
        x, y = rng.integers(0, w), rng.integers(0, h)
        L, t = rng.uniform(6, 22), rng.uniform(0, np.pi)
        cv2.line(fib, (int(x), int(y)), (int(x + L * np.cos(t)), int(y + L * np.sin(t))), float(rng.uniform(4, 9)), 1)
    g += (fine + blot)[..., None] + cv2.GaussianBlur(fib, (0, 0), 0.6)[..., None]
    return g

def grain(h, w, seed, sig):
    """Horizontal wood grain for a graded block: streaks a few px tall, long."""
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (h, max(4, w // 40))).astype(np.float32)
    n = cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC)
    return cv2.GaussianBlur(n, (0, 0), sig) * 1.0

def graded(img, top, colour, depth, seed, from_bottom=False, strength=0.85):
    """A bokashi: one flat colour graded out over depth of the image area's height, from its top (or bottom), with a
    faint wood grain, laid by multiply so the paper shows through as a printed ink does."""
    h, w = img.shape[:2]
    y = np.arange(h, dtype=np.float32)[:, None]
    u = (h - 1 - y) / (depth * h) if from_bottom else y / (depth * h)
    a = np.clip(1 - u, 0, 1) ** 1.6 * strength
    a = np.clip(a * (1 + 0.10 * grain(h, w, seed, 1.5)), 0, 1)
    ink = np.array(colour, np.float32) / 255
    mul = 1 - a[..., None] * (1 - ink)
    img *= mul

def print_sheet(frame, seed):
    """The cut-paper Bower as a woodblock print: 1920 x 2900 (the prints' format), a paper margin, the image area with
    a keyline, a Prussian-blue sky graded down, a grey-green ground graded up, the Bower standing on it, and a plain
    cartouche at the top right where a print carries its title."""
    W, H, M = 1920, 2900, 84
    sheet = washi(H, W, seed)
    iw, ih = W - 2 * M, H - 2 * M
    img = washi(ih, iw, seed + 1, base=(206, 222, 233))
    graded(img, True, (150, 98, 70), 0.34, seed + 2)          # sky (BGR Prussian blue)
    graded(img, False, (132, 160, 140), 0.20, seed + 3, from_bottom=True, strength=0.95)  # ground, grey-green, up to the feet
    b = boxed(rgba("out/styles/cutpaper/frames/%04d.png" % frame))
    bw = int(iw * 0.86); s = bw / b.shape[1]
    b = cv2.resize(b, (bw, int(b.shape[0] * s)), interpolation=cv2.INTER_AREA)
    feet = int(ih * 0.83)
    lay(img, b, (iw - bw) // 2, feet - b.shape[0])
    # the cartouche: a tall narrow panel, pale rose, a thin dark keyline, nothing written in it
    cw, ch = int(iw * 0.085), int(ih * 0.25)
    cx, cy = iw - int(iw * 0.06) - cw, int(ih * 0.035)
    panel = img[cy:cy + ch, cx:cx + cw]
    panel[:] = panel * 0.25 + np.array([186, 200, 226], np.float32) * 0.75 + grain(ch, cw, seed + 4, 1.2)[..., None] * 2
    cv2.rectangle(img, (cx, cy), (cx + cw, cy + ch), (60, 58, 62), 3, cv2.LINE_AA)
    cv2.rectangle(img, (cx + 9, cy + 9), (cx + cw - 9, cy + ch - 9), (60, 58, 62), 1, cv2.LINE_AA)
    sheet[M:M + ih, M:M + iw] = img
    cv2.rectangle(sheet, (M - 1, M - 1), (M + iw, M + ih), (58, 62, 70), 2, cv2.LINE_AA)   # keyline
    return np.clip(sheet, 0, 255).astype(np.uint8)

def detail(frame, centre, width, seed):
    """A tall 9:16 detail of the 2x cut-paper key frame on the prints' paper: centre and width in shares of the frame."""
    src = rgba("out/styles/cutpaper-2x/frames/%04d.png" % frame)
    H, W = src.shape[:2]
    w = int(width * W); h = int(w * 16 / 9)
    x0 = int(centre[0] * W - w / 2); y0 = int(centre[1] * H - h / 2)
    page = washi(h, w, seed, base=(206, 222, 233))
    graded(page, True, (150, 98, 70), 0.30, seed + 2, strength=0.55)
    lay(page, src, -x0, -y0)
    return np.clip(page, 0, 255).astype(np.uint8)

def make_prints():
    print("prints:")
    for name, fr in (("bower-print-bare", 0), ("bower-print-mid", 96), ("bower-print-grown", 150)):
        save(name, print_sheet(fr, 11 + fr), dict(OWN, kind="drawing", note="the cut-paper Bower as a woodblock-format sheet, frame %d" % fr))
    save("bower-detail-crown", detail(96, (0.48, 0.31), 0.20, 31), dict(OWN, kind="drawing", note="crown, cut-paper key frame 96 at 2x"))
    save("bower-detail-foot", detail(141, (0.29, 0.52), 0.20, 32), dict(OWN, kind="drawing", note="foot, cut-paper key frame 141 at 2x"))

# -- the woods: the timber Bower put into a photograph
# feet: where the middle of the Bower's feet stands, shares of the photograph; width: its width, share of the photo's
# width; haze: how far it is blended to the air's colour there; front: polygons (shares of the photograph) of what
# stands in front of it, laid back over it from the photograph itself
WOODS = {
    "woods-path-bare":      {"photo": "land-forest-path-paudorf", "frame": 0, "feet": [0.548, 0.563], "width": 0.056, "haze": 0.22, "light": 0.85,
                             "front": [[[0.522, 0.38], [0.537, 0.38], [0.538, 0.60], [0.542, 0.63], [0.517, 0.63], [0.521, 0.60]]]},
    "woods-laurel-fog":     {"photo": "land-laurel-trees-fog-madeira", "frame": 51, "feet": [0.585, 0.735], "width": 0.10, "haze": 0.55, "light": 1.0},
    "woods-lonetree-fog":   {"photo": "land-lone-tree-fog-duelmen", "frame": 96, "feet": [0.40, 0.896], "width": 0.13, "haze": 0.58, "light": 1.0},
    "woods-bluebell-trunk": {"photo": "land-bluebell-wood-pryors", "frame": 122, "feet": [0.772, 0.600], "width": 0.10, "haze": 0.12, "light": 0.9,
                             "front": [[[0.750, 0.30], [0.789, 0.30], [0.791, 0.70], [0.800, 0.735], [0.738, 0.735], [0.748, 0.70]]]},
    "woods-beechpath-grown":{"photo": "land-beech-path-wildacker", "frame": 150, "feet": [0.578, 0.792], "width": 0.042, "haze": 0.20, "light": 0.95},
}

def photo_meta(stem):
    side = os.path.join(COMMONS, stem + ".json")
    m = json.load(open(side, encoding="utf8")) if os.path.exists(side) else {}
    return m

def place_in(spec):
    ph = cv2.imread(os.path.join(COMMONS, spec["photo"] + ".jpg")).astype(np.float32)
    H, W = ph.shape[:2]
    b = boxed(rgba("out/growth/six-bay-meadow-v2-rising-2x/frames/%04d.png" % spec["frame"]))
    bw = int(spec["width"] * W); s = bw / b.shape[1]
    b = cv2.resize(b, (bw, max(1, int(b.shape[0] * s))), interpolation=cv2.INTER_AREA).astype(np.float32)
    bh = b.shape[0]
    x = int(spec["feet"][0] * W - bw / 2); y = int(spec["feet"][1] * H - bh)
    # the air's colour and the light there: the photograph round the Bower, blurred
    region = ph[max(0, y - bh // 2):min(H, y + bh + bh // 4), max(0, x - bw // 2):min(W, x + bw + bw // 2)]
    air = cv2.GaussianBlur(region, (0, 0), 25).reshape(-1, 3).mean(0)
    rgb = b[..., :3] * spec.get("light", 1.0)
    grey = rgb.mean(-1, keepdims=True)
    rgb = grey + (rgb - grey) * (1 - 0.35 * spec["haze"] - 0.12)         # a little less saturated than a render
    rgb = rgb * (1 - spec["haze"]) + air * spec["haze"]
    rgb = rgb * 0.92 + air * 0.08                                          # the photograph's cast
    a = b[..., 3] / 255
    soft = max(0.4, 0.9 * bw / 900)                                       # small, so a little soft, as the photo is there
    rgb = cv2.GaussianBlur(rgb, (0, 0), soft); a = cv2.GaussianBlur(a, (0, 0), soft)
    # a faint contact shadow at the feet, not in fog
    out = ph.copy()
    if spec["haze"] < 0.4:
        sh = np.zeros((H, W), np.float32)
        cv2.ellipse(sh, (int(spec["feet"][0] * W), int(spec["feet"][1] * H)), (int(bw * 0.55), max(2, int(bw * 0.035))), 0, 0, 360, 1, -1)
        sh = cv2.GaussianBlur(sh, (0, 0), bw * 0.03) * 0.35 * (1 - spec["haze"])
        out *= 1 - sh[..., None]
    lay(out, np.dstack([rgb, a * 255]), x, y)
    for poly in spec.get("front", []):                                   # what stands in front, back over it
        m = np.zeros((H, W), np.float32)
        cv2.fillPoly(m, [np.array([[p[0] * W, p[1] * H] for p in poly], np.int32)], 1, cv2.LINE_AA)
        m = cv2.GaussianBlur(m, (0, 0), 1.2)[..., None]
        out = out * (1 - m) + ph * m
    return np.clip(out, 0, 255).astype(np.uint8)

def make_woods():
    print("woods:")
    for name, spec in WOODS.items():
        pm = photo_meta(spec["photo"])
        side = {"credit": pm.get("credit", "Photo") + "; with a drawing of the Bower from its building model",
                "licence": pm.get("licence", ""), "kind": "photograph",
                "note": "photograph %s with the timber Bower (key frame %d) put into it by bower_mixed.py" % (spec["photo"], spec["frame"])}
        save(name, place_in(spec), side)

def check_sheet():
    files = sorted(f for f in os.listdir(OUT) if f.endswith(".jpg"))
    tiles = []
    for f in files:
        im = cv2.imread(os.path.join(OUT, f)); h, w = im.shape[:2]
        s = 700 / h; t = cv2.resize(im, (int(w * s), 700), interpolation=cv2.INTER_AREA)
        cv2.putText(t, f[:-4], (8, 690), 0, 0.6, (255, 255, 255), 2)
        tiles.append(t)
    rows, row, wsum = [], [], 0
    for t in tiles:
        if wsum + t.shape[1] > 3000 and row:
            rows.append(row); row, wsum = [], 0
        row.append(t); wsum += t.shape[1]
    rows.append(row)
    Wd = max(sum(t.shape[1] for t in r) for r in rows)
    sheet = np.vstack([np.hstack(r + [np.full((700, Wd - sum(t.shape[1] for t in r), 3), 240, np.uint8)]) for r in rows])
    p = os.path.join(HERE, "out", "pictures", "sheet-bower-drawn.jpg")
    cv2.imwrite(p, sheet, [cv2.IMWRITE_JPEG_QUALITY, 88]); print(p)

if __name__ == "__main__":
    args = sys.argv[1:] or ["prints", "woods"]
    if "prints" in args:
        make_prints()
    if "woods" in args:
        make_woods()
    if "--check" in args:
        check_sheet()
