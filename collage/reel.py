"""Make a short vertical film ("reel") by stop-motion from real photographs and torn paper: a plant is
torn out of its photograph, the piece is lifted, and on the next beat it lies on the Bower; again and
again until a still (recipes/<name>.json) is complete. Every frame is a composed still made only of
photographs, torn paper, the paper ground and compose.over's paper shadow. Nothing moves between
drawings: pictures change by hard cuts on beats and half-beats, plus a slight paper "boil".

Usage: python -P reel.py reels/<name>.json [--keys]   (two views, below; or one table view, further down)
  A recipe with "view": "garden" is handed to garden.py (the looping garden; see its notes).
  ->  out/reels/<name>/<name>.mp4 (silent), <name>-with-song.mp4, contact.jpg (a tile per half-beat),
      contact-beats.jpg (a tile per beat), poster.jpg (the finished sheet), frames/ (the key drawings,
      named by beat), credits.json and caption-credits.txt.
  --keys renders only frames/ and poster.jpg (no film), for looking at drawings quickly.
Preview: /collage/reel.html?name=<name> on serve.py.

A reel recipe (all sizes "at frame scale" are pixels of the output frame, 1080 wide):
{
  "recipe": "still-04",                 # the still the film builds (recipes/<recipe>.json)
  "song": "music/secret garden - echo angel.mp3",
  "first_beat": 0,                      # index into music/beats.json's beats: film time 0 is that beat
  "beats": 32,                          # film length in beats; it ends on the beat after the last
  "frame": [1080, 1920], "fps": 30, "master": 2,   # composed at master x frame, reduced with INTER_AREA
  "paper": [236, 233, 226], "seed": 4,  # the table's paper (RGB) and its grain
  "boil": 1, "boil_every": 4,           # paper boil on (1) or off (0); frames per boil drawing
  "sheet": {"fit": [0.84, 0.60], "centre": [0.50, 0.47]},
      # sheet view: the whole finished collage's box fits these shares of the frame, centred here
  "photo": {"fit": [0.78, 0.62], "centre": [0.50, 0.46], "max_enlarge": 1.25, "turn": [0.8, 1.8]},
      # photo view: the cut-out's box fits these shares, its centre goes here; the photograph is never
      # drawn bigger than max_enlarge x its stored pixels (at master scale); the print is turned by a
      # seeded angle between turn[0] and turn[1] degrees, either way
  "lift": {"offset": [34, -48], "turn": 4,      # the lifted piece, at frame scale and degrees
           "shadow": {"offset": [15, 21], "blur": 12.5, "strength": 0.18}},
      # its shadow, held off the print: as compose.over's (offset 5, 7, blur 5, strength 0.22, in
      # master pixels) but deeper; leave "shadow" out for over()'s own
  "landing": [{"frames": 2, "offset": [-10, -14], "turn": 3}, {"frames": 2, "offset": [3, 2], "turn": -1}],
      # the drawings a piece passes through when it lands, before its final place
  "events": [                           # each holds the picture from its beat until the next event
    {"beat": 1,   "photo": "foxglove", "show": "whole"},
    {"beat": 2,   "photo": "foxglove", "show": "tear", "p": 0.25},   # p: share of the tear round the plant
    {"beat": 4,   "photo": "foxglove", "show": "lifted"},
    {"beat": 4.5, "photo": "foxglove", "show": "gone"},
    {"beat": 5,   "land": "foxglove"},  # sheet view; the piece lands (it stays for the rest of the film)
        # when a recipe has an asset twice, "land": "foxglove" lands the first one not yet landed and
        # "foxglove#2" names the second in the recipe's order ("#3" the third...)
    {"beat": 25,  "detail": {"at": [0.72, 0.55], "zoom": 2.0}},
        # a close view of the sheet: "at" is a point of the sheet view (shares of the frame) that goes
        # to the middle; zoom is relative to the sheet view, lowered if a piece in view would be drawn
        # bigger than its own pixels at frame scale
    {"beat": 29,  "sheet": true}        # the sheet as it stands
  ]
}
Beats are 1-indexed; 4.5 is midway between beats 4 and 5. Every event starts on the frame nearest its
real beat time. A photo event whose photograph is missing shows the sheet as it stands instead.
"show": whole (the print), tear (the torn paper margin appearing round the plant, clockwise from the
top), lifted (the piece raised off the print, a torn hole where it was), gone (the print with the hole).

Photographs: library/<asset>.json's licence names a Wikimedia Commons file; the photograph is the one in
photos/commons/ whose sidecar .json names the same file. The scale the cut-out was made at is found by
comparing its plant pixels with the photograph (long side 3072, 2048 or as stored); failing that, by
template matching. Bower's own photographs are not here, so those pieces have no photo shots in the
two-view film.

The table view ("view": "table"; reels/the-cut-01.json): one fixed overhead view of a paper table for the
whole film. The collage is built on the lower part; the prints its pieces are torn from pile up above,
each keeping its hole. Everything lies at one scale: a piece inside its print is the size it has in the
collage. Recipe keys, beside recipe, song, frame, fps, master, paper, boil, lift and landing as above:
  "view": "table",
  "table": {
    "sheet": {"bower_width": 0.84, "centre": [0.50, 0.66]},
        # the Bower's inked width as a share of the frame width, and where the middle of its inked box
        # goes (shares of the frame): this fixes the one scale of the table
    "border": 0.03,                     # a print's white border, as a share of its photograph's short side
    "carry": {"turn": 2},               # the turn of a carried piece at its far end, degrees
    "prints": {"paperbark": {"at": [0.47, 0.25], "turn": 1.5}, ...}
        # where each print's photograph has its middle (shares of the frame), and its turn in degrees;
        # prints lie in the order they first appear, each on top of the earlier ones
  },
  "events": [
    {"beat": 1, "print": "paperbark", "show": "whole"},      # the print appears on the pile
    {"beat": 2, "print": "paperbark", "show": "tear", "p": 0.25},   # the tear has run this far round
    {"beat": 4, "print": "paperbark", "show": "lifted"},     # the piece held above its hole
    {"beat": 4.5, "carry": "paperbark", "p": 0.5},           # held part-way to its place: one drawing
    {"beat": 5, "land": "paperbark"},                        # lands, in its recipe layer
    {"beat": 10, "hold": "building"}, {"beat": 11, "land": "building"},   # the Bower held, then down
    {"beat": 25, "detail": {"at": [0.47, 0.60], "zoom": 2.0}},   # a close view of the table, redrawn
        # from the sources at the needed size (not capped: the run prints how far each source is enlarged)
    {"beat": 29, "table": true}                              # back to the whole table
  ]
}
A print is its photograph with a white border and over()'s contact shadow; a hole in it is a real hole
showing whatever lies beneath, with a torn white rim. Bower's own photographs are 800 px previews
cropped from library/<asset>-check.jpg into photos/bower-preview/ (made on first use, with a sidecar
.json holding the credit, licence and registration). The cutter's yellow click dots on those previews
are covered by laying the cut-out's own plant pixels over the preview in registration wherever a print
is drawn; nothing is painted. The piece lifted out of a print is the collage's own piece.
"""
import json, os, subprocess, sys, time, zlib
from urllib.parse import unquote
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from compose import over, paper_ground
from frieze import building, recipe_pieces, ink_box, peak_mb, write_credits, load, OWN

PAPER = np.array([232, 238, 241], np.float32)   # cutout.compose's margin paper, BGR
COMMONS = os.path.join(HERE, "photos", "commons")
PREVIEWS = os.path.join(HERE, "photos", "bower-preview")

# ---------------------------------------------------------------- the photographs

def imread_any(path):
    """cv2.imread that also reads paths with non-ASCII characters on Windows."""
    return cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)

def commons_file(licence):
    """The Wikimedia Commons file name a licence string links to, normalised, or None."""
    i = licence.find("/wiki/File:")
    if i < 0:
        return None
    return unquote(licence[i + 11:].split()[0]).replace(" ", "_").strip().lower()

def photo_index():
    """Photographs on this machine: Commons files by their normalised file name, and the 800 px previews
    of Bower's own photographs (photos/bower-preview/) as "bower:<source>"."""
    idx = {}
    for f in os.listdir(COMMONS) if os.path.isdir(COMMONS) else []:
        if f.endswith(".json") and f != "index.json":
            jpg = os.path.join(COMMONS, f[:-5] + ".jpg")
            if os.path.exists(jpg):
                try:
                    key = commons_file(load(os.path.join(COMMONS, f)).get("licence", ""))
                except Exception:
                    continue
                if key:
                    idx[key] = jpg
    for f in os.listdir(PREVIEWS) if os.path.isdir(PREVIEWS) else []:
        jpg = os.path.join(PREVIEWS, f[:-5] + ".jpg")
        if f.endswith(".json") and os.path.exists(jpg):
            try:
                idx["bower:" + load(os.path.join(PREVIEWS, f))["source"]] = jpg
            except Exception:
                continue
    return idx

def bower_preview(asset):
    """The preview of a Bower photograph a cut-out came from, made once from library/<asset>-check.jpg
    (whose left third, 800 x 600, is the whole photograph with the cutter's yellow click dots), and its
    registration: the frame size and box at which the cut-out's pixels lie in the photograph, found by
    comparing the cut-out's interior plant pixels with the preview enlarged (both blurred 2.5 px, since
    the preview is 2.5 times coarser). Returns (path, sidecar dict) or None if there is no check image."""
    meta = load(os.path.join(HERE, "library", asset + ".json"))
    jpg = os.path.join(PREVIEWS, os.path.splitext(meta["source"])[0] + ".jpg")
    side = jpg[:-4] + ".json"
    if os.path.exists(jpg) and os.path.exists(side):
        sc = load(side)
        if sc.get("asset") == asset and "registration" in sc:
            return jpg, sc
    chk = os.path.join(HERE, "library", asset + "-check.jpg")
    if not os.path.exists(chk):
        return None
    c = cv2.imread(chk)
    ph = c.shape[0]
    prev = c[:, :c.shape[1] // 3]
    os.makedirs(PREVIEWS, exist_ok=True)
    cv2.imwrite(jpg, prev, [cv2.IMWRITE_JPEG_QUALITY, 97])
    prev = cv2.imread(jpg)                               # register against what is stored
    cut = cv2.imread(os.path.join(HERE, "library", asset + ".png"), cv2.IMREAD_UNCHANGED)
    x, y, w, h = meta["box_px"]
    inner = interior(cut)
    sc_ = cv2.GaussianBlur(cut[..., :3].astype(np.float32), (0, 0), 2.5)
    aspect = prev.shape[0] / prev.shape[1]
    L0 = 1 << int(np.ceil(np.log2(max(x + w, (y + h) / aspect))))    # 2048 when the box fills most of the frame
    tried = []
    for L in list(range(L0 - 4, L0 + 5)) + [x + w + 4]:
        Hh = round(L * aspect)
        img = cv2.GaussianBlur(cv2.resize(prev, (L, Hh), interpolation=cv2.INTER_CUBIC).astype(np.float32), (0, 0), 2.5)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                xx, yy = x + dx, y + dy
                if xx < 0 or yy < 0 or yy + h > Hh or xx + w > L:
                    continue
                e = float(np.abs(img[yy:yy + h, xx:xx + w] - sc_).mean(-1)[inner].mean())
                tried.append((e, L, Hh, xx, yy))
    e, L, Hh, bx, by = min(tried)
    sc = {"asset": asset, "source": meta["source"], "credit": meta["credit"], "licence": meta["licence"],
          "note": "800 px preview of Bower's own photograph, cropped from library/%s-check.jpg (the original "
                  "is not on this machine); it carries the cutter's yellow click dots, which reel.py covers "
                  "with the cut-out's own pixels whenever it draws the print" % asset,
          "points": meta.get("points", []),
          "registration": {"frame": [L, Hh], "box": [bx, by, w, h], "err": round(e, 3),
                           "how": "preview enlarged to frame, cut-out interior pixels compared at box_px +-2 px"}}
    json.dump(sc, open(side, "w", encoding="utf8"), indent=2)
    return jpg, sc

def reduce_to(img, long_side):
    """As cutout.load: shrink so the long side is at most long_side (never enlarge)."""
    h, w = img.shape[:2]
    s = long_side / max(h, w)
    if s < 1:
        return cv2.resize(img, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA)
    return img

def interior(cut):
    """Plant pixels of a cut-out well away from its paper margin."""
    rgb = cut[..., :3].astype(np.float32)
    paperish = np.abs(rgb - PAPER).max(-1) <= 22
    plant = ((cut[..., 3] == 255) & ~paperish).astype(np.uint8)
    return cv2.erode(plant, np.ones((9, 9), np.uint8)) > 0

def find_scale(asset, photo):
    """(long side, reduced photo, mean abs difference) at which the cut-out's plant pixels match the
    photograph at box_px, or a template-matched box; None if nothing matches."""
    meta = load(os.path.join(HERE, "library", asset + ".json"))
    cut = cv2.imread(os.path.join(HERE, "library", asset + ".png"), cv2.IMREAD_UNCHANGED)
    if meta.get("crop"):
        return None                      # cut from part of a photo: not handled here
    x, y, w, h = meta["box_px"]
    inner = interior(cut)
    full = imread_any(photo)
    soft_cut = cv2.GaussianBlur(cut[..., :3].astype(np.float32), (0, 0), 1.2)
    def err(img, xx, yy):
        """Mean abs difference of the interior plant pixels, both lightly blurred so that fine texture
        resampled another way (thumbnails of Commons photos) does not hide a true match."""
        c = cv2.GaussianBlur(img[yy:yy + h, xx:xx + w].astype(np.float32), (0, 0), 1.2)
        return float(np.abs(c - soft_cut).mean(-1)[inner].mean())
    tried = []
    for L in (3072, 2048, max(full.shape[:2])):
        if L > max(full.shape[:2]) and tried:
            continue
        img = reduce_to(full, L)
        if any(t[1].shape == img.shape for t in tried):
            continue
        if y + h > img.shape[0] or x + w > img.shape[1]:
            tried.append((L, img, 999.0)); continue
        d = err(img, x, y)
        tried.append((min(L, max(full.shape[:2])), img, float(d)))
    best = min(tried, key=lambda t: t[2])
    if best[2] < 8:
        return {"long": best[0], "img": best[1], "box": (x, y, w, h), "err": best[2], "how": "box_px"}
    # fallback: multi-scale template matching on a reduced copy
    g = cv2.cvtColor(full, cv2.COLOR_BGR2GRAY)
    q = 900 / max(g.shape)
    gs = cv2.resize(g, None, fx=q, fy=q, interpolation=cv2.INTER_AREA)
    tg = cv2.cvtColor(cut[..., :3], cv2.COLOR_BGR2GRAY)
    found = None
    for L in np.geomspace(600, max(full.shape[:2]), 60):
        s = L / max(full.shape[:2])          # cut frame = full * s; search image = full * q
        f = q / s                            # cut frame px -> search px
        tw, th = int(w * f), int(h * f)
        if tw < 12 or th < 12 or tw >= gs.shape[1] or th >= gs.shape[0]:
            continue
        t = cv2.resize(tg, (tw, th), interpolation=cv2.INTER_AREA)
        mk = cv2.resize(inner.astype(np.uint8) * 255, (tw, th), interpolation=cv2.INTER_NEAREST)
        if mk.sum() == 0:
            continue
        r = cv2.matchTemplate(gs, t, cv2.TM_SQDIFF, mask=mk)
        v, _, loc, _ = cv2.minMaxLoc(r)
        v /= (mk > 0).sum()
        if found is None or v < found[0]:
            found = (v, L, loc, f)
    if found is None:
        return None
    _, L, loc, f = found
    # refine: the exact long side near the template's, and the box at box_px or where the template
    # sat, give or take 2 pixels
    def err_at(Lr, r=2):
        img = reduce_to(full, Lr)
        best = (1e9, None)
        for X, Y in ((x, y), (int(round(loc[0] / f * Lr / L)), int(round(loc[1] / f * Lr / L)))):
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    xx, yy = X + dx, Y + dy
                    if xx < 0 or yy < 0 or yy + h > img.shape[0] or xx + w > img.shape[1]:
                        continue
                    e = err(img, xx, yy)
                    if e < best[0]:
                        best = (e, (xx, yy))
        return best[0], best[1], img
    coarse = sorted((err_at(Lr, 0)[0], Lr) for Lr in range(int(L * 0.96), int(L * 1.04) + 1, 4))
    L0 = coarse[0][1]
    e, (bx, by), Lb = min(((*err_at(Lr)[:2], Lr) for Lr in range(L0 - 4, L0 + 5)), key=lambda t: t[0])
    img = reduce_to(full, Lb)
    if e > 8:
        return {"long": Lb, "img": None, "box": (bx, by, w, h), "err": e, "how": "template, rejected"}
    return {"long": Lb, "img": img, "box": (bx, by, w, h), "err": e,
            "how": "template, refined" + ("" if (bx, by) == (x, y) else " (box moved from box_px)")}

def plant_share(cut, crop):
    """How much of each cut-out pixel is the photograph's own (1) and how much margin paper (0):
    cutout.compose made rgb = photo * soft + PAPER * (1 - soft), so solve for soft."""
    rgb = cut[..., :3].astype(np.float32)
    img = crop.astype(np.float32)
    d = img - PAPER
    den = (d * d).sum(-1)
    soft = ((rgb - PAPER) * d).sum(-1) / np.maximum(den, 1)
    near = np.abs(rgb - img).max(-1) < 14          # where the photo is itself paper-white, judge by sameness
    soft = np.where(den > 30 ** 2, soft, near.astype(np.float32))
    soft = np.clip(soft, 0, 1)
    soft[cut[..., 3] == 0] = 0
    return cv2.medianBlur((soft * 255).astype(np.uint8), 3).astype(np.float32) / 255

# ---------------------------------------------------------------- paper

def grain(h, w, seed, sd=4):
    return np.random.default_rng(seed).normal(0, sd, (h, w, 1)).astype(np.float32)

def turned(rgba, deg, x=0.0, y=0.0):
    """rgba turned by deg about its middle on a larger canvas, and its new top-left for a piece at (x, y)."""
    if not deg:
        return rgba, x, y
    h, w = rgba.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), deg, 1)
    c, s = abs(M[0, 0]), abs(M[0, 1])
    nw, nh = int(h * s + w * c) + 2, int(h * c + w * s) + 2
    M[0, 2] += (nw - w) / 2; M[1, 2] += (nh - h) / 2
    out = cv2.warpAffine(rgba, M, (nw, nh), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    return out, x - (nw - w) / 2, y - (nh - h) / 2

def nibble(rgba, seed, amp):
    """The outer torn edge re-torn slightly: up to amp pixels of margin paper bitten off, never plant."""
    a = rgba[..., 3]
    h, w = a.shape
    rng = np.random.default_rng(seed)
    inside = (a > 127).astype(np.uint8)
    dist = cv2.distanceTransform(inside, cv2.DIST_L2, 3)
    lo = cv2.resize(rng.random((max(2, h // 10), max(2, w // 10))).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    hi = cv2.GaussianBlur(rng.random((h, w)).astype(np.float32), (0, 0), 0.8)
    nib = amp * np.clip(0.1 + 1.2 * (lo - 0.35) + 0.6 * (hi - 0.5), 0, 1)
    f = np.clip(dist - nib + 0.5, 0, 1)
    plant = (np.abs(rgba[..., :3].astype(np.float32) - PAPER).max(-1) > 18) & (inside > 0)
    plant = cv2.erode(plant.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    f[plant] = 1
    f = cv2.GaussianBlur(f, (0, 0), 0.6)
    out = rgba.copy()
    out[..., 3] = (a.astype(np.float32) * f).astype(np.uint8)
    return out

def held_shadow(dst, rgba, x, y, offset, blur, strength):
    """The paper shadow of a piece held off the page: compose.over's soft dark shadow (there offset
    (5, 7), blur 5, strength 0.22, in canvas pixels), here with the offset, blur and strength given.
    Draws only the shadow; draw the piece with over(..., shadow=False) after it."""
    h, w = rgba.shape[:2]
    H, W = dst.shape[:2]
    pad = int(3 * blur) + 2
    a = cv2.copyMakeBorder(rgba[..., 3], pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0).astype(np.float32) / 255
    sh = cv2.GaussianBlur(a, (0, 0), blur) * strength
    sx, sy = int(round(x + offset[0])) - pad, int(round(y + offset[1])) - pad
    sx0, sy0, sx1, sy1 = max(0, sx), max(0, sy), min(W, sx + w + 2 * pad), min(H, sy + h + 2 * pad)
    if sx0 < sx1 and sy0 < sy1:
        s = sh[sy0 - sy:sy1 - sy, sx0 - sx:sx1 - sx][..., None]
        dst[sy0:sy1, sx0:sx1] = dst[sy0:sy1, sx0:sx1] * (1 - s) + np.array([60, 55, 50], np.float32) * s

# ---------------------------------------------------------------- the film

class Reel:
    def __init__(self, path):
        self.r = r = load(path)
        self.name = os.path.splitext(os.path.basename(path))[0]
        self.fw, self.fh = r.get("frame", [1080, 1920])
        self.F = r.get("master", 2)
        self.W, self.H = self.fw * self.F, self.fh * self.F
        self.fps = r.get("fps", 30)
        self.boil = bool(r.get("boil", 1))
        self.boil_every = r.get("boil_every", 4)
        self.rec = load(os.path.join(HERE, "recipes", r["recipe"] + ".json"))
        # every item's name in events: its asset, and "#2", "#3"... for later items of the same asset
        self.ids, seen = {}, {}
        for it in self.rec["items"]:
            seen[it["asset"]] = seen.get(it["asset"], 0) + 1
            self.ids[id(it)] = it["asset"] + ("" if seen[it["asset"]] == 1 else "#%d" % seen[it["asset"]])
        self.ground = paper_ground(self.H, self.W, np.array(r.get("paper", [236, 233, 226]), np.float32), r.get("seed", 4))
        self.timing()
        self.setup_sheet()
        self.photos, self.matches = {}, {}
        self.match_rows = []

    # -- time
    def timing(self):
        r = self.r
        song = r["song"]
        bt = load(os.path.join(HERE, "music", "beats.json"))[os.path.basename(song)]["beats"]
        k, n = r.get("first_beat", 0), r.get("beats", 32)
        self.t0 = bt[k]
        self.bt = [b - bt[k] for b in bt[k:k + n + 1]]       # film beat i (1-indexed) at self.bt[i-1]
        self.length = self.bt[n]
        self.nframes = round(self.length * self.fps)
        self.nbeats = n

    def beat_time(self, b):
        i = int(np.floor(b)); f = b - i
        t = self.bt[i - 1]
        return t + f * (self.bt[i] - t) if f else t

    def frame_of(self, b):
        return round(self.beat_time(b) * self.fps)

    # -- sheet view
    def setup_sheet(self):
        rec = self.rec
        self.cuts = []                    # the building torn three ways: the recipe's seed, then two more
        for v in range(3):
            cut, box = building(rec["building"], rec.get("margin", 6), rec.get("seed", 4) + 101 * v)
            self.cuts.append(cut)
        x0, x1, y0, y1 = ink_box(rec["building"])
        self.bh = y1 - y0
        # boxes of the whole finished collage in building-frame pixels (k = 1)
        self.boxes1, self.inks1 = {}, {}
        for pc in recipe_pieces(rec, self.cuts[0], 1.0, 0.0, 0.0):
            ink = pc["rgba"][..., 3] > 8
            ys, xs = np.nonzero(ink)
            self.inks1[self.pid(pc)] = (xs + pc["x"], ys + pc["y"])   # every inked pixel, for what shows in a close view
            self.boxes1[self.pid(pc)] = (pc["x"] + xs.min(), pc["y"] + ys.min(), pc["x"] + xs.max() + 1, pc["y"] + ys.max() + 1)
        bx = np.array(list(self.boxes1.values()))
        X0, Y0, X1, Y1 = bx[:, 0].min(), bx[:, 1].min(), bx[:, 2].max(), bx[:, 3].max()
        s = self.r.get("sheet", {})
        fx, fy = s.get("fit", [0.84, 0.60]); cx, cy = s.get("centre", [0.50, 0.47])
        self.k = min(fx * self.W / (X1 - X0), fy * self.H / (Y1 - Y0))
        self.ox = cx * self.W - self.k * (X0 + X1) / 2
        self.oy = cy * self.H - self.k * (Y0 + Y1) / 2
        self.views = {}

    def pid(self, pc):
        """A placed piece's name: the building's name, or its item's id (asset, asset#2, ...)."""
        return self.ids[id(pc["item"])] if pc["item"] is not None else pc["label"]

    def view(self, k, ox, oy):
        """Every piece at scale k with its three boil variants: [(label, asset, layer, [(rgba, x, y)] * 3)]."""
        key = (round(k, 6), round(ox, 3), round(oy, 3))
        if key in self.views:
            return self.views[key]
        if len(self.views) > 1:           # keep the sheet view and one other
            for kk in list(self.views)[1:]:
                del self.views[kk]
        F = self.F
        pcs = recipe_pieces(self.rec, self.cuts[0], k, ox, oy)
        out = []
        for i, pc in enumerate(pcs):
            vs = [(pc["rgba"], pc["x"], pc["y"])]
            for v in (1, 2):
                rng = np.random.default_rng(zlib.crc32(("%s:%d" % (self.pid(pc), v)).encode()) + self.r.get("seed", 4))
                jx, jy = rng.uniform(-1, 1, 2) * F
                rot = rng.uniform(-0.25, 0.25)
                if pc["asset"] is None:   # the building: torn again with another seed
                    b = recipe_pieces({**self.rec, "items": []}, self.cuts[v], k, ox, oy)[0]["rgba"]
                else:
                    b = nibble(pc["rgba"], int(rng.integers(1 << 30)), 2 * F)
                b, x, y = turned(b, rot, pc["x"] + jx, pc["y"] + jy)
                vs.append((b, x, y))
            out.append((self.pid(pc), pc["asset"], pc["layer"], vs))
        self.views[key] = out
        return out

    def sheet(self, landed, landing=None, cycle=0, k=None, ox=None, oy=None):
        """The sheet with the pieces (ids) in `landed`; landing = (id, pose) draws that one in a landing pose;
        cycle picks the boil drawing (None: no boil, every piece exactly in place)."""
        k = self.k if k is None else k
        ox = self.ox if ox is None else ox
        oy = self.oy if oy is None else oy
        canvas = self.ground.copy()
        for i, (label, asset, layer, vs) in enumerate(self.view(k, ox, oy)):
            if asset is not None and label not in landed and (not landing or landing[0] != label):
                continue
            if landing and label == landing[0]:
                pose = self.r.get("landing", [])[landing[1]]
                a, x, y = vs[0]
                a, x, y = turned(a, pose["turn"], x + pose["offset"][0] * self.F, y + pose["offset"][1] * self.F)
            else:
                v = 0 if (cycle is None or not self.boil) else (cycle + i) % 3
                a, x, y = vs[v]
            over(canvas, a, int(round(x)), int(round(y)))
        return canvas

    def detail(self, d):
        """k, ox, oy of a close view, its zoom lowered so nothing in view is bigger than its own pixels."""
        F = self.F
        ax, ay = d["at"]
        u, v = (ax * self.W - self.ox) / self.k, (ay * self.H - self.oy) / self.k   # building-frame point
        z = d.get("zoom", 2.0)
        for _ in range(3):
            kd = self.k * z
            ox, oy = self.W / 2 - kd * u, self.H / 2 - kd * v
            cap = []
            for it in self.rec["items"] + [None]:
                label = self.ids[id(it)] if it else self.rec["building"]
                xs, ys = self.inks1[label]
                u0, u1, v0, v1 = -ox / kd, (self.W - ox) / kd, -oy / kd, (self.H - oy) / kd
                seen = np.count_nonzero((xs >= u0) & (xs < u1) & (ys >= v0) & (ys < v1))
                if seen < 0.005 * (u1 - u0) * (v1 - v0):     # a sliver at the edge does not hold the zoom back
                    continue
                if it is None:
                    cap.append((F * 1.0, label))          # the render's own pixels, one per frame pixel
                else:
                    nat = cv2.imread(os.path.join(HERE, "library", it["asset"] + ".png"), cv2.IMREAD_UNCHANGED).shape[0]
                    cap.append((F * nat / (it.get("height", 0.4) * self.bh), label))
            kmax, by = min(cap)
            if kd <= kmax + 1e-9:
                break
            z = kmax / self.k
        else:
            kd = self.k * z
            ox, oy = self.W / 2 - kd * u, self.H / 2 - kd * v
        return kd, ox, oy, z, by if kd >= kmax - 1e-6 else None

    # -- photo view
    def match(self, asset):
        """Where the cut-out sits in its photograph (path, long side, box, error), or None."""
        if asset in self.matches:
            return self.matches[asset]
        self.matches[asset] = None
        meta = load(os.path.join(HERE, "library", asset + ".json"))
        if meta["licence"] == "Bower's own photograph":
            self.match_rows.append((asset, "-", "-", "-", "Bower's own photograph: not on this machine"))
            return None
        key = commons_file(meta["licence"])
        path = photo_index().get(key) if key else None
        if not path:
            self.match_rows.append((asset, "-", "-", "-", "photograph not in photos/commons"))
            return None
        m = find_scale(asset, path)
        if not m or m["img"] is None:
            self.match_rows.append((asset, os.path.basename(path), m and m["long"] or "-", m and "%.2f" % m["err"] or "-", "no match"))
            return None
        self.match_rows.append((asset, os.path.basename(path), m["long"], "%.2f" % m["err"], m["how"]))
        del m["img"]
        m["path"] = path
        self.matches[asset] = m
        return m

    def photo(self, asset):
        """Everything the photo view of one asset needs (one asset is kept at a time), or None."""
        if asset in self.photos:
            return self.photos[asset]
        m = self.match(asset)
        if m is None:
            return None
        self.photos.clear()
        path = m["path"]
        meta = load(os.path.join(HERE, "library", asset + ".json"))
        r, F, W, H = self.r, self.F, self.W, self.H
        pr = r.get("photo", {})
        cut = cv2.imread(os.path.join(HERE, "library", asset + ".png"), cv2.IMREAD_UNCHANGED)
        full = imread_any(path)
        img = reduce_to(full, m["long"])                 # the photograph as it was when cut
        bx, by, bw, bh = m["box"]
        soft = plant_share(cut, img[by:by + bh, bx:bx + bw])
        alpha = cut[..., 3].astype(np.float32) / 255
        # small gaps enclosed by the piece would leave islands of print floating in the hole: the piece
        # takes them with it (they show as its margin paper)
        n, lab, st, _ = cv2.connectedComponentsWithStats((alpha < 0.5).astype(np.uint8), connectivity=4)
        for i in range(1, n):
            x0, y0, ww, hh, area = st[i]
            if x0 > 0 and y0 > 0 and x0 + ww < bw and y0 + hh < bh and area < 0.02 * bw * bh:
                alpha[lab == i] = 1
        rr = img.shape[1] / full.shape[1]                # cut frame / stored pixels
        imgshape = img.shape
        del img
        fx, fy = pr.get("fit", [0.78, 0.62])
        S = min(fx * W / bw, fy * H / bh, pr.get("max_enlarge", 1.25) / rr)
        cx, cy = pr.get("centre", [0.50, 0.46])
        # the part of the print that can show, in cut-frame pixels, with room for the turn
        bcx, bcy = bx + bw / 2, by + bh / 2
        pad = 200
        wx0 = max(0, int(np.floor(bcx - (cx * W + pad) / S)))
        wy0 = max(0, int(np.floor(bcy - (cy * H + pad) / S)))
        wx1 = min(imgshape[1], int(np.ceil(bcx + ((1 - cx) * W + pad) / S)))
        wy1 = min(imgshape[0], int(np.ceil(bcy + ((1 - cy) * H + pad) / S)))
        # the print at display scale, from the stored photograph
        X0, Y0, X1, Y1 = (int(np.floor(v / rr)) for v in (wx0, wy0, wx1, wy1))
        src = full[Y0:Y1 + 1, X0:X1 + 1]
        sd = S * rr                                      # stored pixels -> master pixels
        dw, dh = int(round((wx1 - wx0) * S)), int(round((wy1 - wy0) * S))
        # resample so that display pixel (i, j) is cut-frame point (wx0 + i / S, wy0 + j / S)
        A = np.array([[sd, 0, -(wx0 / rr - X0) * sd], [0, sd, -(wy0 / rr - Y0) * sd]], np.float64)
        if sd < 1:
            pre = cv2.resize(src, None, fx=sd, fy=sd, interpolation=cv2.INTER_AREA)
            rx, ry = pre.shape[1] / src.shape[1], pre.shape[0] / src.shape[0]
            M = np.array([[sd / rx, 0, A[0, 2]], [0, sd / ry, A[1, 2]]])   # display = A * stored, stored = pre / ratio
            win = cv2.warpAffine(pre, M, (dw, dh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        else:
            win = cv2.warpAffine(src, A, (dw, dh), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        del full, src
        # the cut-out's box at display scale, padded for the rim
        P = 8 * F
        qx0, qy0 = int(np.floor((bx - wx0) * S)) - P, int(np.floor((by - wy0) * S)) - P
        qw, qh = int(np.ceil(bw * S)) + 2 * P, int(np.ceil(bh * S)) + 2 * P
        T = np.array([[S, 0, (bx - wx0) * S - qx0], [0, S, (by - wy0) * S - qy0]])   # cut px -> padded box px
        warp = lambda a: cv2.warpAffine(a, T, (qw, qh), flags=cv2.INTER_LINEAR, borderValue=0)
        soft_d, alpha_d = warp(soft), warp(alpha)
        # the window as RGBA with P transparent pixels round it, so the padded box always fits
        win = np.dstack([win, np.full(win.shape[:2], 255, np.uint8)])
        win = cv2.copyMakeBorder(win, P, P, P, P, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))
        qx0 += P; qy0 += P
        band = np.clip(PAPER + grain(qh, qw, 3), 0, 255)
        # the plant's middle, for the sweep of the tear
        ys, xs = np.mgrid[0:qh, 0:qw].astype(np.float32)
        wsum = soft_d.sum()
        pcx, pcy = (soft_d * xs).sum() / wsum, (soft_d * ys).sum() / wsum
        ang = (np.arctan2(xs - pcx, -(ys - pcy)) % (2 * np.pi)) / (2 * np.pi)   # 0 at the top, clockwise
        # the torn rim of the print round the hole: 2 to 5 frame pixels, noise-driven like torn()
        rng = np.random.default_rng(zlib.crc32(asset.encode()))
        lo = cv2.resize(rng.random((max(2, qh // 40), max(2, qw // 40))).astype(np.float32), (qw, qh), interpolation=cv2.INTER_CUBIC)
        hi = cv2.GaussianBlur(rng.random((qh, qw)).astype(np.float32), (0, 0), 1.0)
        hole = (alpha_d > 0.5).astype(np.uint8)
        dist = cv2.distanceTransform(1 - hole, cv2.DIST_L2, 5)
        reach = F * (2 + 3 * np.clip(lo, 0, 1)) + F * 1.2 * (hi - 0.5)
        rim = np.clip(reach - dist + 0.5, 0, 1) * (1 - hole)
        rim = cv2.GaussianBlur(rim, (0, 0), 0.6)
        rimc = np.clip(np.array([236, 241, 243], np.float32) + grain(qh, qw, 5, 3), 0, 255)
        # the print turned and placed: window px -> frame px
        rng2 = np.random.default_rng(zlib.crc32(asset.encode()) + 7)
        t0, t1 = pr.get("turn", [0.8, 1.8])
        theta = float(rng2.uniform(t0, t1) * rng2.choice([-1, 1]))
        c = ((bx - wx0) * S + bw * S / 2 + P, (by - wy0) * S + bh * S / 2 + P)
        M = cv2.getRotationMatrix2D(c, theta, 1)
        M[0, 2] += cx * W - c[0]; M[1, 2] += cy * H - c[1]
        self.photos[asset] = d = dict(path=path, S=S, rr=rr, theta=theta, win=win, q=(qx0, qy0, qw, qh),
                                      soft=soft_d, alpha=alpha_d, band=band, ang=ang, rim=rim, rimc=rimc, M=M,
                                      long=m["long"], err=m["err"], meta=meta)
        return d

    def photo_drawing(self, asset, show, p=1.0):
        d = self.photo(asset)
        W, H, F = self.W, self.H, self.F
        qx0, qy0, qw, qh = d["q"]
        rgba = d["win"].copy()
        box = rgba[qy0:qy0 + qh, qx0:qx0 + qw]
        prt = box[..., :3].astype(np.float32)
        s3, a3 = d["soft"][..., None], d["alpha"][..., None]
        piece = None
        if show == "tear":
            ab = (d["alpha"] * (1 - d["soft"]) * (d["ang"] <= p))[..., None]
            box[..., :3] = np.clip(prt * (1 - ab) + d["band"] * ab, 0, 255).astype(np.uint8)
        elif show in ("lifted", "gone"):
            pc = prt * s3 + d["band"] * (1 - s3)
            piece = np.dstack([pc, a3[..., 0] * 255]).astype(np.uint8)
            r3 = d["rim"][..., None]
            box[..., :3] = np.clip(prt * (1 - r3) + d["rimc"] * r3, 0, 255).astype(np.uint8)
            box[..., 3] = (box[..., 3] * (1 - d["alpha"])).astype(np.uint8)
        canvas = self.ground.copy()
        layer = cv2.warpAffine(rgba, d["M"], (W, H), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
        over(canvas, layer, 0, 0)
        del layer
        if show == "lifted":
            lf = self.r.get("lift", {})
            ox, oy = lf.get("offset", [18, -26]); turn = lf.get("turn", 2.5)
            Mb = d["M"] @ np.array([[1, 0, qx0], [0, 1, qy0], [0, 0, 1]], np.float64)   # box px -> frame px
            ctr = Mb @ np.array([qw / 2, qh / 2, 1])
            R = cv2.getRotationMatrix2D((float(ctr[0]), float(ctr[1])), turn, 1)
            R[0, 2] += ox * F; R[1, 2] += oy * F
            Mp = R @ np.vstack([Mb, [0, 0, 1]])
            # warp only into the piece's own neighbourhood, to keep the shadow blur small
            corners = np.array([[0, 0, 1], [qw, 0, 1], [0, qh, 1], [qw, qh, 1]], np.float64) @ Mp.T
            x0, y0 = np.floor(corners.min(0)).astype(int) - 20
            x1, y1 = np.ceil(corners.max(0)).astype(int) + 20
            Mp[0, 2] -= x0; Mp[1, 2] -= y0
            pl = cv2.warpAffine(piece, Mp, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
            sd = lf.get("shadow")
            if sd:                           # held off the print: a deeper, softer shadow than over()'s
                held_shadow(canvas, pl, x0, y0, sd.get("offset", [15, 21]), sd.get("blur", 12.5), sd.get("strength", 0.18))
                over(canvas, pl, int(x0), int(y0), shadow=False)
            else:
                over(canvas, pl, int(x0), int(y0))
        return canvas

    # -- frames
    def plan(self):
        """For every frame, the key of its drawing; and the events with their frames."""
        evs = sorted(self.r["events"], key=lambda e: e["beat"])
        for e in evs:
            e["frame"] = self.frame_of(e["beat"])
            e["time"] = self.beat_time(e["beat"])
        done = []
        for e in evs:                    # "land": "x" is the first item of asset x not yet landed; "x#2" names one
            if "land" in e:
                want = e["land"]
                if want in self.ids.values():
                    pick = want if want not in done else None
                    if pick is None and "#" not in want:
                        pick = next((v for v in self.ids.values() if v.split("#")[0] == want and v not in done), None)
                else:
                    pick = None
                if pick is None:
                    raise SystemExit("event at beat %g: no item %r left to land" % (e["beat"], want))
                e["piece"] = pick; done.append(pick)
        lands = [(e["frame"], e["piece"]) for e in evs if "land" in e]
        poses = self.r.get("landing", [])
        keys = []
        j = -1
        for i in range(self.nframes):
            while j + 1 < len(evs) and evs[j + 1]["frame"] <= i:
                j += 1
            e = evs[j] if j >= 0 else {"sheet": True, "frame": 0}
            landed = tuple(a for f, a in lands if f <= i)
            cyc = (i // self.boil_every) % 3 if self.boil else 0
            if "photo" in e and self.match(e["photo"]) is not None:
                keys.append(("photo", e["photo"], e.get("show", "whole"), float(e.get("p", 1.0)) if e.get("show") == "tear" else 1.0))
            elif "detail" in e:
                keys.append(("detail", evs.index(e), landed, cyc))
            else:
                landing = None
                if "land" in e:
                    n = i - e["frame"]; acc = 0
                    for pi, ps in enumerate(poses):
                        if acc <= n < acc + ps["frames"]:
                            landing = (e["piece"], pi)
                        acc += ps["frames"]
                if landing:
                    landed = tuple(a for a in landed if a != landing[0])
                keys.append(("sheet", landed, landing, cyc))
        return keys, evs

    def draw(self, key):
        """A key's drawing at frame size, uint8 BGR."""
        if key[0] == "photo":
            c = self.photo_drawing(key[1], key[2], key[3])
        elif key[0] == "detail":
            kd, ox, oy, z, capped = self.detail(self.evs[key[1]]["detail"])
            c = self.sheet(set(key[2]), None, key[3], kd, ox, oy)
        else:
            c = self.sheet(set(key[1]), key[2], key[3])
        np.clip(c, 0, 255, out=c)
        out = cv2.resize(c.astype(np.uint8), (self.fw, self.fh), interpolation=cv2.INTER_AREA)
        return out

class TableReel(Reel):
    """The table view ("view": "table"): one fixed overhead view of a paper table for the whole film. The
    collage is built on the lower part; the photographs its pieces are torn from pile up above it, each
    left with its hole. Everything lies at one scale: a piece in its print is the size it has in the
    collage. See "table" in the module notes."""

    def __init__(self, path):
        super().__init__(path)
        t = self.r.get("table", {})
        self.tp = t.get("prints", {})
        self.border = t.get("border", 0.03)
        self.prints, self.srcs, self.src_order = {}, {}, []
        self.held_cache = {}

    def setup_sheet(self):
        rec = self.rec
        self.cuts = []
        for v in range(3):
            cut, box = building(rec["building"], rec.get("margin", 6), rec.get("seed", 4) + 101 * v)
            self.cuts.append(cut)
        x0, x1, y0, y1 = ink_box(rec["building"])
        self.bh = y1 - y0
        sh = self.r.get("table", {}).get("sheet", {})
        self.k = sh.get("bower_width", 0.84) * self.W / (x1 - x0 + 1)
        cx, cy = sh.get("centre", [0.50, 0.66])
        self.ox = cx * self.W - self.k * (x0 + x1 + 1) / 2
        self.oy = cy * self.H - self.k * (y0 + y1 + 1) / 2
        self.views = {}
        self.bid = rec["building"]
        # every piece's box at the table scale, for reporting what a close view shows
        self.boxes = {}
        for pc in recipe_pieces(rec, self.cuts[0], self.k, self.ox, self.oy):
            h, w = pc["rgba"].shape[:2]
            self.boxes[self.pid(pc)] = (pc["x"], pc["y"], pc["x"] + w, pc["y"] + h)

    def item_of(self, asset):
        return next(it for it in self.rec["items"] if it["asset"] == asset)

    # -- the prints
    def print_of(self, asset):
        """Everything one print needs, made once: its source picture at cut-out resolution with a white
        border (the preview enlarged, the cut-out's own plant pixels laid over it in registration), the
        cut-out's masks there, and where the print lies on the table."""
        if asset in self.prints:
            return self.prints[asset]
        meta = load(os.path.join(HERE, "library", asset + ".json"))
        cut = cv2.imread(os.path.join(HERE, "library", asset + ".png"), cv2.IMREAD_UNCHANGED)
        it = self.item_of(asset)
        if it.get("rot") or it.get("flip"):
            print("note: %s is turned or flipped in the recipe; its print shows it unturned" % asset)
        if meta["licence"] == OWN:
            pv = bower_preview(asset)
            if pv is None:
                raise SystemExit("%s: no library/%s-check.jpg to take its photograph from" % (asset, asset))
            path, sc = pv
            rg = sc["registration"]
            fw, fh = rg["frame"]
            bx, by, bw, bh = rg["box"]
            frame = cv2.resize(cv2.imread(path), (fw, fh), interpolation=cv2.INTER_CUBIC)
            self.match_rows.append((asset, os.path.basename(path), "%dx%d" % (fw, fh), "%.2f" % rg["err"], "800 px preview, box %d,%d" % (bx, by)))
            points = sc.get("points", [])
        else:
            m = self.match(asset)
            if m is None:
                raise SystemExit("%s: no photograph found for its print" % asset)
            path = m["path"]
            frame = reduce_to(imread_any(path), m["long"])
            fh, fw = frame.shape[:2]
            bx, by, bw, bh = m["box"]
            points = []
        F = self.F
        s = it.get("height", 0.4) * self.bh * self.k / cut.shape[0]   # cut-out px -> master px, as piece()
        B = int(round(self.border * min(fw, fh)))
        a8 = cut[..., 3]
        rgb = cut[..., :3].astype(np.float32)
        # the cut-out's own photograph pixels: inside the piece and not its margin paper; specks of light
        # inside the plant that look like paper are the photograph's too
        solid = a8 == 255
        paperish = np.abs(rgb - PAPER).max(-1) <= 22
        plant = solid & ~paperish
        n, lab, st, _ = cv2.connectedComponentsWithStats((solid & paperish).astype(np.uint8), connectivity=8)
        small = st[:, 4] < 60; small[0] = False
        plant |= small[lab]
        plant = cv2.erode(plant.astype(np.uint8), np.ones((3, 3), np.uint8))
        soft = cv2.GaussianBlur(plant.astype(np.float32), (0, 0), 0.8) * solid
        # the source: border, then the photograph, then the plant over it
        Hs, Ws = fh + 2 * B, fw + 2 * B
        src = np.empty((Hs, Ws, 4), np.uint8)
        src[..., :3] = np.clip(np.array([238, 242, 244], np.float32) + grain(Hs, Ws, zlib.crc32(asset.encode()) + 11, 2.5), 0, 255).astype(np.uint8)
        src[..., 3] = 255
        X0, Y0 = bx + B, by + B
        src[B:B + fh, B:B + fw, :3] = frame
        reg = src[Y0:Y0 + bh, X0:X0 + bw, :3].astype(np.float32)
        s3 = soft[..., None]
        src[Y0:Y0 + bh, X0:X0 + bw, :3] = np.clip(reg * (1 - s3) + rgb * s3, 0, 255).astype(np.uint8)
        del frame, reg
        # the hole the piece leaves: its whole shape; small gaps it encloses go with it
        alpha = a8.astype(np.float32) / 255
        n, lab, st, _ = cv2.connectedComponentsWithStats((alpha < 0.5).astype(np.uint8), connectivity=4)
        for i in range(1, n):
            x0, y0, ww, hh, area = st[i]
            if x0 > 0 and y0 > 0 and x0 + ww < bw and y0 + hh < bh and area < 0.02 * bw * bh:
                alpha[lab == i] = 1
        # the tear runs round the plant from the top, clockwise
        ys, xs = np.mgrid[0:bh, 0:bw].astype(np.float32)
        wsum = soft.sum()
        pcx, pcy = (soft * xs).sum() / wsum, (soft * ys).sum() / wsum
        ang = (np.arctan2(xs - pcx, -(ys - pcy)) % (2 * np.pi)) / (2 * np.pi)
        del xs, ys
        tearm = (a8.astype(np.float32) / 255) * (1 - soft)
        # the torn rim round the hole: 2 to 5 frame pixels at the table scale (here in cut-out pixels)
        P = int(np.ceil(8 * F / s))
        rx0, ry0, rx1, ry1 = max(0, X0 - P), max(0, Y0 - P), min(Ws, X0 + bw + P), min(Hs, Y0 + bh + P)
        rh, rw = ry1 - ry0, rx1 - rx0
        hole = np.zeros((rh, rw), np.float32)
        hole[Y0 - ry0:Y0 - ry0 + bh, X0 - rx0:X0 - rx0 + bw] = alpha
        rng = np.random.default_rng(zlib.crc32(asset.encode()))
        lo = cv2.resize(rng.random((max(2, int(rh * s / 40)), max(2, int(rw * s / 40)))).astype(np.float32), (rw, rh), interpolation=cv2.INTER_CUBIC)
        hi = cv2.GaussianBlur(cv2.resize(rng.random((max(2, int(rh * s)), max(2, int(rw * s)))).astype(np.float32), (rw, rh), interpolation=cv2.INTER_LINEAR), (0, 0), 1.0 / s)
        dist = cv2.distanceTransform(1 - (hole > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
        reach = (F * (2 + 3 * np.clip(lo, 0, 1)) + F * 1.2 * (hi - 0.5)) / s
        rim = np.clip(reach - dist + 0.5, 0, 1) * (1 - hole)
        rim = cv2.GaussianBlur(rim, (0, 0), max(0.6, 0.6 / s))
        del lo, hi, dist, reach
        # where the print lies: its photograph's middle at the given point of the frame, turned
        pr = self.tp.get(asset, {})
        px, py = pr.get("at", [0.5, 0.25])
        turn = float(pr.get("turn", 0))
        R2 = cv2.getRotationMatrix2D((0, 0), turn, s)
        M = np.array([[1, 0, px * self.W], [0, 1, py * self.H], [0, 0, 1]]) @ np.vstack([R2, [0, 0, 1]]) @ \
            np.array([[1, 0, -fw / 2], [0, 1, -fh / 2], [0, 0, 1]])          # photograph px -> master px
        hole_c = M @ np.array([bx + bw / 2, by + bh / 2, 1])                   # the piece's middle on the table
        self.prints[asset] = d = dict(path=path, s=s, B=B, fw=fw, fh=fh, box=(bx, by, bw, bh), src=src,
                                      cut=cut, soft=soft, alpha=alpha, ang=ang, tearm=tearm,
                                      rim=(rx0, ry0, rim), hole=(rx0, ry0, hole), M=M, turn=turn,
                                      centre=(px * self.W, py * self.H), hole_c=hole_c[:2], points=points,
                                      size=((fw + 2 * B) * s / F, (fh + 2 * B) * s / F))
        return d

    def print_state(self, asset, st):
        """The print's source picture in a state: ("whole",), ("tear", p) or ("hole",)."""
        d = self.print_of(asset)
        if st[0] == "whole":
            return d["src"]
        out = d["src"].copy()
        bx, by, bw, bh = d["box"]
        X0, Y0 = bx + d["B"], by + d["B"]
        if st[0] == "tear":
            m = (d["tearm"] * (d["ang"] <= st[1]))[..., None]
            reg = out[Y0:Y0 + bh, X0:X0 + bw, :3].astype(np.float32)
            out[Y0:Y0 + bh, X0:X0 + bw, :3] = np.clip(reg * (1 - m) + d["cut"][..., :3] * m, 0, 255).astype(np.uint8)
        else:
            rx0, ry0, rim = d["rim"]
            _, _, hole = d["hole"]
            rh, rw = rim.shape
            reg = out[ry0:ry0 + rh, rx0:rx0 + rw]
            r3 = rim[..., None]
            rimc = np.clip(np.array([236, 241, 243], np.float32) + grain(rh, rw, 5, 3), 0, 255)
            reg[..., :3] = np.clip(reg[..., :3].astype(np.float32) * (1 - r3) + rimc * r3, 0, 255).astype(np.uint8)
            reg[..., 3] = (reg[..., 3].astype(np.float32) * (1 - hole)).astype(np.uint8)
        return out

    def print_src(self, asset, st, S):
        """The state's source reduced towards drawing scale S (never enlarged), and the ratio used."""
        key = (asset, st, round(S, 5))
        if key in self.srcs:
            return self.srcs[key]
        full = self.print_state(asset, st)
        r = min(1.0, S)
        img = cv2.resize(full, None, fx=r, fy=r, interpolation=cv2.INTER_AREA) if r < 1 else full
        self.srcs[key] = (img, r)
        self.src_order.append(key)
        while len(self.src_order) > 16:
            self.srcs.pop(self.src_order.pop(0), None)
        return img, r

    def print_matrix(self, asset, Z, v):
        """Photograph px -> master px for the print in boil drawing v (0: exactly in place) under view Z."""
        d = self.print_of(asset)
        M = d["M"]
        if v:
            rng = np.random.default_rng(zlib.crc32(("print:%s:%d" % (asset, v)).encode()) + self.r.get("seed", 4))
            jx, jy = rng.uniform(-1, 1, 2) * self.F
            rot = rng.uniform(-0.25, 0.25)
            cx, cy = d["centre"]
            Bv = np.vstack([cv2.getRotationMatrix2D((cx, cy), rot, 1), [0, 0, 1]])
            Bv[0, 2] += jx; Bv[1, 2] += jy
            M = Bv @ M
        return Z @ M

    def draw_print(self, canvas, asset, st, Z, v):
        d = self.print_of(asset)
        z = Z[0, 0]
        img, r = self.print_src(asset, st, d["s"] * z)
        B = d["B"]
        A = self.print_matrix(asset, Z, v) @ np.array([[1, 0, -B], [0, 1, -B], [0, 0, 1]]) @ np.diag([1 / r, 1 / r, 1])
        h, w = img.shape[:2]
        cs = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], np.float64) @ A.T
        x0, y0 = np.floor(cs[:, :2].min(0)).astype(int) - 24
        x1, y1 = np.ceil(cs[:, :2].max(0)).astype(int) + 24
        H, W = canvas.shape[:2]
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        if x0 >= x1 or y0 >= y1:
            return
        A2 = A[:2].copy(); A2[0, 2] -= x0; A2[1, 2] -= y0
        flag = cv2.INTER_CUBIC if d["s"] * z > 1 else cv2.INTER_LINEAR
        layer = cv2.warpAffine(img, A2, (x1 - x0, y1 - y0), flags=flag, borderMode=cv2.BORDER_REPLICATE)
        layer[..., 3] = cv2.warpAffine(img[..., 3], A2, (x1 - x0, y1 - y0), flags=flag, borderValue=0)
        over(canvas, layer, x0, y0)

    # -- the held pieces
    def base_piece(self, label):
        for lb, asset, layer, vs in self.view(self.k, self.ox, self.oy):
            if lb == label:
                return vs[0]
        raise KeyError(label)

    def held_pose(self, held):
        """(rgba, centre x, centre y, turn) of a piece held off the table."""
        lf = self.r.get("lift", {})
        off = np.array(lf.get("offset", [18, -26]), np.float64) * self.F
        lt = lf.get("turn", 2.5)
        kind, label = held[0], held[1]
        rgba, x, y = self.base_piece(label)
        h, w = rgba.shape[:2]
        at = np.array([x + w / 2, y + h / 2])
        if label == self.bid:
            return rgba, *(at + off), lt
        d = self.print_of(label.split("#")[0])
        if kind == "lift":
            return rgba, *(d["hole_c"] + off), d["turn"] + lt
        p = held[2]
        ct = self.r.get("table", {}).get("carry", {}).get("turn", 2)
        c = (1 - p) * d["hole_c"] + p * at + off
        return rgba, *c, (1 - p) * (d["turn"] + lt) + p * ct

    def draw_held(self, canvas, held):
        rgba, cx, cy, deg = self.held_pose(held)
        h, w = rgba.shape[:2]
        a, x, y = turned(rgba, deg, cx - w / 2, cy - h / 2)
        sd = self.r.get("lift", {}).get("shadow")
        if sd:
            held_shadow(canvas, a, x, y, sd.get("offset", [15, 21]), sd.get("blur", 12.5), sd.get("strength", 0.18))
            over(canvas, a, int(round(x)), int(round(y)), shadow=False)
        else:
            over(canvas, a, int(round(x)), int(round(y)))

    # -- the table
    def zoom_of(self, d):
        """The view matrix of a close view: the point "at" (shares of the frame) to the middle, zoom z."""
        z = d.get("zoom", 2.0)
        ax, ay = d["at"]
        return np.array([[z, 0, self.W / 2 - z * ax * self.W], [0, z, self.H / 2 - z * ay * self.H], [0, 0, 1]], np.float64)

    def table(self, pile, held, landed, landing, cycle, Z=None):
        Z = np.eye(3) if Z is None else Z
        boil = cycle is not None and self.boil
        canvas = self.ground.copy()
        for i, (asset, st) in enumerate(pile):
            self.draw_print(canvas, asset, st, Z, (cycle + i) % 3 if boil else 0)
        z = Z[0, 0]
        k, ox, oy = self.k * z, Z[0, 2] + z * self.ox, Z[1, 2] + z * self.oy
        for i, (label, asset, layer, vs) in enumerate(self.view(k, ox, oy)):
            if label not in landed and (not landing or landing[0] != label):
                continue
            if landing and label == landing[0]:
                pose = self.r.get("landing", [])[landing[1]]
                a, x, y = vs[0]
                a, x, y = turned(a, pose["turn"], x + pose["offset"][0] * self.F, y + pose["offset"][1] * self.F)
            else:
                a, x, y = vs[(cycle + i + len(pile)) % 3 if boil else 0]
            over(canvas, a, int(round(x)), int(round(y)))
        if held:
            self.draw_held(canvas, held)
        return canvas

    # -- frames
    def plan(self):
        evs = sorted(self.r["events"], key=lambda e: e["beat"])
        for e in evs:
            e["frame"] = self.frame_of(e["beat"])
            e["time"] = self.beat_time(e["beat"])
        done = []
        for e in evs:
            for kk in ("land", "hold"):
                if kk in e:
                    want = e[kk]
                    if want in ("building", self.bid):
                        pick = self.bid
                    elif want in self.ids.values() and want not in done:
                        pick = want
                    else:
                        pick = next((v for v in self.ids.values() if v.split("#")[0] == want and v not in done), None)
                    if pick is None:
                        raise SystemExit("event at beat %g: no item %r left to %s" % (e["beat"], want, kk))
                    e["piece"] = pick
                    if kk == "land":
                        done.append(pick)
            if "print" in e:
                self.print_of(e["print"])
        poses = self.r.get("landing", [])
        keys = []
        j = -1
        for i in range(self.nframes):
            while j + 1 < len(evs) and evs[j + 1]["frame"] <= i:
                j += 1
            pile, held, landed, zoom = {}, None, [], None
            for e in evs[:j + 1]:
                zoom = None
                if "print" in e:
                    a, show = e["print"], e.get("show", "whole")
                    st = ("whole",) if show == "whole" else ("tear", float(e.get("p", 1.0))) if show == "tear" else ("hole",)
                    pile[a] = st                 # a print keeps its place in the pile
                    held = ("lift", a) if show == "lifted" else None
                elif "carry" in e:
                    held = ("carry", e["carry"], float(e.get("p", 0.5)))
                elif "hold" in e:
                    held = ("lift", e["piece"])
                elif "land" in e:
                    held = None
                    landed.append(e["piece"])
                elif "detail" in e:
                    zoom = evs.index(e)
                elif "table" in e:
                    pass
            landing = None
            e = evs[j] if j >= 0 else {}
            if "land" in e:
                n = i - e["frame"]; acc = 0
                for pi, ps in enumerate(poses):
                    if acc <= n < acc + ps["frames"]:
                        landing = (e["piece"], pi)
                    acc += ps["frames"]
                if landing:
                    landed = [x for x in landed if x != landing[0]]
            cyc = (i // self.boil_every) % 3 if self.boil else 0
            keys.append(("table", tuple(pile.items()), held, tuple(landed), landing, cyc, zoom))
        return keys, evs

    def draw(self, key):
        _, pile, held, landed, landing, cyc, zoom = key
        Z = self.zoom_of(self.evs[zoom]["detail"]) if zoom is not None else None
        c = self.table(pile, held, set(landed), landing, cyc, Z)
        np.clip(c, 0, 255, out=c)
        return cv2.resize(c.astype(np.uint8), (self.fw, self.fh), interpolation=cv2.INTER_AREA)

    def poster(self, evs):
        landed = {e["piece"] for e in evs if "land" in e}
        pile = []
        for e in evs:
            if "print" in e and e["print"] not in [a for a, _ in pile]:
                pile.append((e["print"], ("hole",)))
        return self.table(tuple(pile), None, landed, None, None)

    def desc(self, e):
        if "print" in e:
            sh = e.get("show", "whole")
            return "print-%s-%s" % (e["print"], sh + ("%.2f" % e.get("p", 1.0) if sh == "tear" else ""))
        if "carry" in e:
            return "carry-%s" % e["carry"]
        if "hold" in e:
            return "hold-%s" % e["hold"]
        if "land" in e:
            return "land-%s" % e["piece"].replace("#", "-")
        if "detail" in e:
            return "detail-%d" % (1 + [x for x in self.evs if "detail" in x].index(e))
        return "table"

    def detail_report(self, e):
        """How far a close view enlarges its sources: frame px per source px of the pieces it shows."""
        Z = self.zoom_of(e["detail"])
        z = Z[0, 0]
        u0, v0 = (0 - Z[0, 2]) / z, (0 - Z[1, 2]) / z
        u1, v1 = (self.W - Z[0, 2]) / z, (self.H - Z[1, 2]) / z
        rows = []
        for label, (x0, y0, x1, y1) in self.boxes.items():
            if x1 < u0 or x0 > u1 or y1 < v0 or y0 > v1:
                continue
            if label == self.bid:
                rows.append((label, self.k * z / self.F))
            else:
                a = label.split("#")[0]
                nat = cv2.imread(os.path.join(HERE, "library", a + ".png"), cv2.IMREAD_UNCHANGED).shape[0]
                rows.append((label, self.item_of(a).get("height", 0.4) * self.bh * self.k * z / nat / self.F))
        return z, rows

def label_tile(img, text, w):
    h = int(round(img.shape[0] * w / img.shape[1]))
    t = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
    band = np.full((26, w, 3), 246, np.uint8)
    cv2.putText(band, text, (6, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (40, 40, 40), 1, cv2.LINE_AA)
    return np.vstack([band, t])

def contact(tiles, per_row, w, gap=6):
    rows = []
    blank = np.full_like(tiles[0], 236)
    for i in range(0, len(tiles), per_row):
        row = tiles[i:i + per_row] + [blank] * (per_row - len(tiles[i:i + per_row]))
        rows.append(np.hstack([np.pad(t, ((gap // 2, gap // 2), (gap // 2, gap // 2), (0, 0)), constant_values=236) for t in row]))
    return np.vstack(rows)

def beat_name(b):
    return "b%04.1f" % b

def main(path, keys_only=False):
    t_start = time.time()
    table = load(path).get("view") == "table"
    R = (TableReel if table else Reel)(path)
    keys, evs = R.plan()
    R.evs = evs
    out = os.path.join(HERE, "out", "reels", R.name)
    fdir = os.path.join(out, "frames")
    os.makedirs(fdir, exist_ok=True)
    for f in os.listdir(fdir):
        os.remove(os.path.join(fdir, f))

    if table:
        print("prints (cut-out against its photograph's preview; error = mean abs difference of interior plant pixels, both blurred 2.5 px, 0-255):")
        for row in R.match_rows:
            print("  %-12s %-34s %-10s %-6s %s" % row)
        for a, d in R.prints.items():
            print("  %-12s print %4.0f x %4.0f frame px (with border), %.4f frame px per cut-out px, turn %+.1f" % (
                a, d["size"][0], d["size"][1], d["s"] / R.F, d["turn"]))
        print("table: building frame x %.3f at master (Bower ink %.0f frame px wide)" % (R.k, R.k * (ink_box(R.bid)[1] - ink_box(R.bid)[0] + 1) / R.F))
    else:
      print("match table (cut-out against its photograph; error = mean abs difference of interior plant pixels, both blurred 1.2 px, 0-255):")
      print("  %-16s %-70s %-6s %-6s %s" % ("asset", "photo", "long", "error", "how"))
      for row in R.match_rows:
          print("  %-16s %-70s %-6s %-6s %s" % row)
      print("sheet view: building frame x %.3f at master; collage box fitted" % R.k)

    # key drawings: the first frame of each event, and each landing pose
    named = {}
    for e in evs:
        f = e["frame"]
        k = keys[f]
        if table:
            desc = R.desc(e)
        elif k[0] == "photo":
            desc = "photo-%s-%s" % (k[1], k[2] + ("%.2f" % k[3] if k[2] == "tear" else ""))
        elif k[0] == "detail":
            desc = "detail-%d" % (1 + [i for i, x in enumerate(evs) if "detail" in x].index(k[1]))
        elif "land" in e:
            desc = "land-%s" % e["piece"].replace("#", "-")
        else:
            desc = "sheet"
        if "land" in e and k[0] in ("sheet", "table"):
            acc = 0
            for pi, ps in enumerate(R.r.get("landing", [])):
                named.setdefault(keys[min(f + acc, R.nframes - 1)], "%s-%s-pose%d" % (beat_name(e["beat"]), desc, pi + 1))
                acc += ps["frames"]
            named.setdefault(keys[min(f + acc, R.nframes - 1)], "%s-%s" % (beat_name(e["beat"]), desc))
        else:
            named.setdefault(k, "%s-%s" % (beat_name(e["beat"]), desc))

    print("events (beat, real time s, frame, frame time s, error ms, picture):")
    for e in evs:
        what = {kk: v for kk, v in e.items() if kk not in ("beat", "frame", "time")}
        k = keys[e["frame"]] if e["frame"] < R.nframes else None
        shown = k[0] if k else "-"
        print("  %5.1f  %7.3f  %4d  %7.3f  %+5.1f  %s%s" % (e["beat"], e["time"], e["frame"], e["frame"] / R.fps,
              1000 * (e["frame"] / R.fps - e["time"]), json.dumps(what, ensure_ascii=False),
              "" if shown != "sheet" or "photo" not in e else "  (no photograph: sheet held)"))
    for e in evs:
        if "detail" in e and table:
            z, rows = R.detail_report(e)
            print("  detail at beat %.1f: zoom %.2f; frame px per source px: %s" % (e["beat"], z,
                  ", ".join("%s %.2f" % rw for rw in sorted(rows, key=lambda t: -t[1]))))
        elif "detail" in e:
            kd, ox, oy, z, capped = R.detail(e["detail"])
            print("  detail at beat %.1f: zoom %.2f (asked %.2f)%s" % (e["beat"], z, e["detail"].get("zoom", 2.0),
                  ", held to %s's own pixels" % capped if capped else ""))

    cache, order = {}, []
    def get(k):
        if k in cache:
            return cache[k]
        img = R.draw(k)
        cache[k] = img; order.append(k)
        while len(order) > 7:
            cache.pop(order.pop(0), None)
        return img

    final_landed = tuple(e["piece"] for e in evs if "land" in e)
    poster = cv2.resize(np.clip(R.poster(evs) if table else R.sheet(set(final_landed), None, None), 0, 255).astype(np.uint8), (R.fw, R.fh), interpolation=cv2.INTER_AREA)
    cv2.imwrite(os.path.join(out, "poster.jpg"), poster, [cv2.IMWRITE_JPEG_QUALITY, 95])

    if keys_only:
        for k, nm in named.items():
            cv2.imwrite(os.path.join(fdir, nm + ".jpg"), get(k), [cv2.IMWRITE_JPEG_QUALITY, 92])
        print("keys only: %d drawings in %s; %.0f s, peak %.0f MB" % (len(named), fdir, time.time() - t_start, peak_mb() or 0))
        return

    half = {R.frame_of(b / 2): b / 2 for b in range(2, 2 * R.nbeats + 2)}
    thumbs = {}
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    silent = os.path.join(out, R.name + ".mp4")
    proc = subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
                             "-s", "%dx%d" % (R.fw, R.fh), "-r", str(R.fps), "-i", "-",
                             "-c:v", "libx264", "-crf", "14", "-preset", "slow", "-pix_fmt", "yuv420p",
                             "-r", str(R.fps), "-movflags", "+faststart", silent], stdin=subprocess.PIPE)
    distinct = set()
    prev = None; identical_holds = 0; held = 0
    for i, k in enumerate(keys):
        img = get(k)
        distinct.add(k)
        if k in named and not os.path.exists(os.path.join(fdir, named[k] + ".jpg")):
            cv2.imwrite(os.path.join(fdir, named[k] + ".jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
        if i in half:
            thumbs[half[i]] = img
        proc.stdin.write(img.tobytes())
    proc.stdin.close(); proc.wait()

    # the same picture with the song's matching segment, for judging the cut against the music
    song = os.path.join(HERE, R.r["song"])
    withsong = os.path.join(out, R.name + "-with-song.mp4")
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", silent, "-ss", "%.3f" % R.t0, "-t", "%.3f" % (R.nframes / R.fps), "-i", song,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "apad", "-c:a", "aac", "-b:a", "192k",
                    "-t", "%.3f" % (R.nframes / R.fps), "-movflags", "+faststart", withsong], check=True)

    # contact sheets
    ts = [label_tile(thumbs[b], ("%g" % b), 238) for b in sorted(thumbs)]
    cv2.imwrite(os.path.join(out, "contact.jpg"), contact(ts, 8, 238), [cv2.IMWRITE_JPEG_QUALITY, 88])
    tb = [label_tile(thumbs[b], "beat %d" % b, 294) for b in sorted(thumbs) if b == int(b)]
    cv2.imwrite(os.path.join(out, "contact-beats.jpg"), contact(tb, 8, 294), [cv2.IMWRITE_JPEG_QUALITY, 90])

    # credits: the building, the pieces that land, the photographs that are shown
    marks = load(os.path.join(HERE, "out", R.rec["building"] + ".json"))
    plants = []
    for a in dict.fromkeys(p.split("#")[0] for p in final_landed if p != R.rec["building"]):
        meta = load(os.path.join(HERE, "library", a + ".json"))
        plants.append({"asset": a, "source": meta["source"], "credit": meta["credit"], "licence": meta["licence"]})
    if table:
        shown = list(dict.fromkeys(a for k in distinct for a, _ in k[1]))
    else:
        shown = sorted({k[1] for k in distinct if k[0] == "photo"})
    photos = []
    for a in shown:
        meta = load(os.path.join(HERE, "library", a + ".json"))
        ph = R.prints[a]["path"] if table else R.matches[a]["path"]
        row = {"asset": a, "photo": os.path.relpath(ph, HERE).replace("\\", "/"), "credit": meta["credit"], "licence": meta["licence"]}
        if table and meta["licence"] == OWN:
            row["note"] = "shown as an 800 px preview of Bower's own photograph"
        photos.append(row)
    credits = {"film": R.name, "recipe": R.r["recipe"], "song": R.r["song"],
               "buildings": [{"building": R.rec["building"], "snapshot": marks["snapshot"], "variant": marks["variant"]}],
               "patches": load(os.path.join(HERE, "textures", "textures.json")),
               "plants": plants, "photographs": photos}
    write_credits(out, credits)

    pk = peak_mb()
    print("song: start the audio at %.3f s into %s" % (R.t0, os.path.basename(song)))
    print("film: %d frames at %d fps = %.3f s (beats %.3f s); %d distinct drawings; boil %s" % (
        R.nframes, R.fps, R.nframes / R.fps, R.length, len(distinct), ("every %d frames" % R.boil_every) if R.boil else "off"))
    print("%s: %s" % ("prints" if table else "photo shots", ", ".join(shown) or "none"))
    print("time %.0f s, peak memory %s MB" % (time.time() - t_start, "%.0f" % pk if pk else "?"))
    print(out)

if __name__ == "__main__":
    if load(sys.argv[1]).get("view") == "garden":     # the garden loop lives in garden.py
        import garden
        garden.main(sys.argv[1], "--keys" in sys.argv[2:])
    else:
        main(sys.argv[1], "--keys" in sys.argv[2:])
