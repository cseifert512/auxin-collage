"""Compose one long sheet of paper for an Instagram swipe series, and slice it into slides, so that
swiping the carousel travels along the same sheet. Pieces may cross the seams between slides.

Usage: python -P frieze.py friezes/<name>.json [--guides]
  ->  out/<name>/slide-01.jpg ... slide-NN.jpg, strip.jpg, master.jpg, credits.json,
      caption-credits.txt, and with --guides also guides.jpg (seams, ground, the profile-grid crops)

A frieze recipe:
{
  "slides": 8,                     # how many slides the sheet is cut into
  "slide_px": [1080, 1350],        # one slide, width and height (4:5 for Instagram)
  "master": 2,                     # the sheet is composed at this many times the slide size, then reduced
  "paper": [236, 233, 226], "seed": 4,   # RGB of the paper, and the seed of its grain
  "ground": 0.74,                  # where the buildings stand, as a fraction of the sheet height from the top
  "panels": [                      # drawn in this order, later over earlier
    {"recipe": "still-03", "x": 0.50, "height": 0.46, "dy": 0.0, "flip": false}
  ],
  "items": [                       # extra cut-outs on the sheet itself
    {"asset": "wisteria", "at": [1.02, 0.40], "height": 0.30, "anchor": "bottom",
     "dx": 0, "dy": 0, "rot": 0, "flip": false, "layer": "front"}
  ]
}
Horizontal positions are in slide units: x 1.5 is the middle of the second slide, x 2.0 the seam between
slides 2 and 3. Vertical positions and heights are fractions of the sheet height.

A panel sets down one of the stills (recipes/<recipe>.json): its building, torn with the recipe's own
margin and seed, and all its items, placed against the building exactly as compose.py places them.
"height" is the building's inked height (first to last row with alpha > 8) as a share of the sheet
height; its lowest inked row stands on "ground" + "dy"; "x" is where the middle of its inked width
goes. "flip" mirrors the whole panel, building, members and plants. "without" is a list of the
recipe's cut-outs to leave off, for when the same plant would repeat along the sheet. The recipe's
"aspect" crop and its paper are not used: the frieze has one paper of its own.

Top-level items: "at" is [x in slide units, y as a fraction of the sheet height], "height" a share of
the sheet height, "dx"/"dy" also shares of the sheet height. "anchor" as in compose.py: bottom, top or
centre. "layer": "back" draws them before every panel, otherwise they go over every panel.

Anything running off the sheet is clipped. A cut-out is credited only if some of it shows on the sheet:
credits.json holds every source with its licence link, caption-credits.txt one line per credit and
licence (names only, to fit under a caption), with Bower's own photographs on one line.
Preview the slides at /collage/swipe.html?name=<name> on serve.py.
"""
import ctypes, json, os, sys, time
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from compose import over, paper_ground   # compose.py only runs its main under __main__
from cutout import torn

def load(path):
    return json.load(open(path, encoding="utf8"))

def peak_mb():
    """Peak working set of this process in MB (Windows), or None elsewhere."""
    try:
        from ctypes import wintypes as wt
        class PMC(ctypes.Structure):
            _fields_ = [("cb", wt.DWORD), ("PageFaultCount", wt.DWORD)] + \
                       [(n, ctypes.c_size_t) for n in ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                        "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]
        c = PMC(); c.cb = ctypes.sizeof(c)
        k, p = ctypes.windll.kernel32, ctypes.windll.psapi
        k.GetCurrentProcess.restype = wt.HANDLE
        p.GetProcessMemoryInfo.argtypes = [wt.HANDLE, ctypes.c_void_p, wt.DWORD]
        p.GetProcessMemoryInfo(k.GetCurrentProcess(), ctypes.byref(c), c.cb)
        return c.PeakWorkingSetSize / 2**20
    except Exception:
        return None

def building(name, margin, seed):
    """The building cut out of its render with a torn paper margin, as compose.py cuts it, and its inked box."""
    b = cv2.imread(os.path.join(HERE, "out", name + ".png"), cv2.IMREAD_UNCHANGED)
    m = (b[..., 3] > 8).astype(np.uint8)
    ys, xs = np.nonzero(m)
    paper = torn(m, b[..., :3], margin, seed)
    PAPER = np.array([241, 244, 245], np.float32)
    al = b[..., 3:4].astype(np.float32) / 255
    rgb = b[..., :3].astype(np.float32) * al + PAPER * (1 - al)
    cut = np.dstack([rgb, cv2.GaussianBlur(paper.astype(np.float32), (0, 0), 0.7) * 255]).astype(np.uint8)
    return cut, (xs.min(), xs.max(), ys.min(), ys.max())

def piece(asset, px_high, rot=0, flip=False):
    """A plant cut-out px_high pixels high, flipped then turned about its bottom middle, as compose.py does."""
    a = cv2.imread(os.path.join(HERE, "library", asset + ".png"), cv2.IMREAD_UNCHANGED)
    if flip:
        a = a[:, ::-1]
    s = px_high / a.shape[0]
    a = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    if rot:
        h, w = a.shape[:2]
        M = cv2.getRotationMatrix2D((w / 2, h), rot, 1)
        c, sn = abs(M[0, 0]), abs(M[0, 1])
        nw, nh = int(h * sn + w * c), int(h * c + w * sn)
        M[0, 2] += nw / 2 - w / 2; M[1, 2] += nh - h
        a = cv2.warpAffine(a, M, (nw, nh), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    return a

def recipe_pieces(rec, cut, k, ox, oy, flip=False, without=()):
    """A still's recipe set down at scale k: its building cut (from building()) and every item, as
    positioned RGBA pieces in drawing order (back items, the building, front items), exactly as
    compose.py places them. k is building-frame pixels to output pixels; (ox, oy) is where the
    building frame's top-left corner goes; "flip" mirrors the whole set. Each piece is a dict:
    label, asset (None for the building), item (the recipe item, or None), rgba, x, y (float
    top-left), layer ("back", "building" or "front")."""
    marks = load(os.path.join(HERE, "out", rec["building"] + ".json"))
    byname = {m["name"]: m for m in marks["marks"]}
    items = [it for it in rec["items"] if it["asset"] not in without]
    bH, bW = cut.shape[:2]
    _, _, y0, y1 = ink_box(rec["building"])
    bh = y1 - y0                 # compose.py's measure: plant heights and dx/dy are shares of it
    def to_sheet(u, v):          # a point of the building's frame on the sheet
        return ox + k * (bW - u if flip else u), oy + k * v

    def item(it):
        at = it["at"]
        if isinstance(at, str):
            mem, end = at.split(":")
            u, v = byname[mem][end][:2]
        else:
            u, v = at[0] * bW, at[1] * bH
        x, y = to_sheet(u, v)
        dx, dy = (-1 if flip else 1) * it.get("dx", 0) * bh * k, it.get("dy", 0) * bh * k
        a = piece(it["asset"], it.get("height", 0.4) * bh * k, (-1 if flip else 1) * it.get("rot", 0), bool(it.get("flip")) != flip)
        h, w = a.shape[:2]
        anc = it.get("anchor", "bottom")
        return {"label": it["asset"], "asset": it["asset"], "item": it, "rgba": a,
                "x": x - w / 2 + dx, "y": (y - h if anc == "bottom" else y if anc == "top" else y - h / 2) + dy,
                "layer": "back" if it.get("layer") == "back" else "front"}

    out = [item(it) for it in items if it.get("layer") == "back"]
    b = cv2.resize(cut, (round(bW * k), round(bH * k)), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    if flip:
        b = b[:, ::-1]
    out.append({"label": rec["building"], "asset": None, "item": None, "rgba": b, "x": ox, "y": oy, "layer": "building"})
    out += [item(it) for it in items if it.get("layer") != "back"]
    return out

_ink = {}
def ink_box(name):
    """The building render's inked box (alpha > 8): x0, x1, y0, y1 in its frame."""
    if name not in _ink:
        a = cv2.imread(os.path.join(HERE, "out", name + ".png"), cv2.IMREAD_UNCHANGED)[..., 3]
        ys, xs = np.nonzero(a > 8)
        _ink[name] = (xs.min(), xs.max(), ys.min(), ys.max())
    return _ink[name]

OWN = "Bower's own photograph"

def caption_credits(plants):
    """The caption block: one line per credit and licence (names only), Bower's own photographs on one line."""
    own = [p["asset"] for p in plants if p["licence"] == OWN]
    others = {}
    for p in plants:
        if p["licence"] != OWN:
            others.setdefault((p["credit"], p["licence"]), []).append(p["asset"])
    lines = ["Collage of real photographs; nothing generated.",
             "Bower's own photographs: the building's cladding" + (", " + ", ".join(own) if own else "") + "."]
    for (cr, lic), assets in others.items():   # licence name only: the file links would pass Instagram's 2200 characters
        lines.append("%s: %s, %s" % (", ".join(assets), cr.removeprefix("Photo: "), lic.split(" http")[0].strip()))
    return "\n".join(lines) + "\n"

def write_credits(out, credits):
    """credits.json and caption-credits.txt in out/; credits["plants"] is a list of asset, source, credit, licence."""
    json.dump(credits, open(os.path.join(out, "credits.json"), "w", encoding="utf8"), indent=2)
    text = caption_credits(credits["plants"])
    open(os.path.join(out, "caption-credits.txt"), "w", encoding="utf8").write(text)
    if len(text) > 1800:
        print("note: the caption credits are %d characters; an Instagram caption holds 2200" % len(text))

def main(path, guides=False):
    t0 = time.time()
    r = load(path)
    name = os.path.splitext(os.path.basename(path))[0]
    n, (sw, sh), f = r["slides"], r["slide_px"], r.get("master", 2)
    U, H = sw * f, sh * f            # one slide unit and the sheet height, in master pixels
    W = n * U
    canvas = paper_ground(H, W, np.array(r.get("paper", [236, 233, 226]), np.float32), r.get("seed", 4))
    placed = []                      # (label, left, right) of every inked piece, for the seam report
    credits = {"slides": n, "slide_px": [sw, sh], "buildings": [], "patches": None, "plants": {}}

    def put(label, a, x, y):
        """Draw a piece; note where its ink lands on the sheet. False if none of it lands there."""
        x, y = int(x), int(y)
        over(canvas, a, x, y)
        ink = a[max(0, -y):max(0, H - y), max(0, -x):max(0, W - x), 3] > 8   # the part that is on the sheet
        cols = np.nonzero(ink.any(0))[0]
        if not len(cols):
            return False
        placed.append((label, max(0, x) + cols[0], max(0, x) + cols[-1] + 1))
        return True

    def plant(label, it, px_high, x, y, dx, dy, flip=False, rot_sign=1):
        """Cut-out it sitting with its anchor on (x, y), shifted by (dx, dy), all in master pixels."""
        a = piece(it["asset"], px_high, rot_sign * it.get("rot", 0), bool(it.get("flip")) != flip)
        h, w = a.shape[:2]
        anc = it.get("anchor", "bottom")
        if put(label + it["asset"], a, x - w / 2 + dx, (y - h if anc == "bottom" else y if anc == "top" else y - h / 2) + dy):
            credit(it["asset"])

    def credit(asset):               # credited only if it shows
        meta = load(os.path.join(HERE, "library", asset + ".json"))
        credits["plants"][asset] = {"asset": asset, "source": meta["source"], "credit": meta["credit"], "licence": meta["licence"]}

    def sheet_item(it):
        x, y = it["at"][0] * U, it["at"][1] * H
        plant("", it, it.get("height", 0.3) * H, x, y, it.get("dx", 0) * H, it.get("dy", 0) * H)

    def panel(p):
        rec = load(os.path.join(HERE, "recipes", p["recipe"] + ".json"))
        cut, (x0, x1, y0, y1) = building(rec["building"], rec.get("margin", 6), rec.get("seed", 4))
        marks = load(os.path.join(HERE, "out", rec["building"] + ".json"))
        bW = cut.shape[1]
        k = p["height"] * H / (y1 - y0)   # building frame pixels to master pixels
        flip = bool(p.get("flip"))
        cx = (x0 + x1 + 1) / 2       # middle of the inked width, frame pixels (pixel edges, not centres)
        if flip:
            cx = bW - cx
        ox = p["x"] * U - k * cx
        oy = (r.get("ground", 0.74) + p.get("dy", 0)) * H - k * (y1 + 1)
        credits["buildings"].append({"panel": p["recipe"], "building": rec["building"], "snapshot": marks["snapshot"], "variant": marks["variant"]})
        credits["patches"] = load(os.path.join(HERE, "textures", "textures.json"))
        for pc in recipe_pieces(rec, cut, k, ox, oy, flip, p.get("without", ())):
            if put(p["recipe"] + ":" + pc["label"], pc["rgba"], pc["x"], pc["y"]) and pc["asset"]:
                credit(pc["asset"])
        del cut

    for it in r.get("items", []):
        if it.get("layer") == "back":
            sheet_item(it)
    for p in r.get("panels", []):
        panel(p)
    for it in r.get("items", []):
        if it.get("layer") != "back":
            sheet_item(it)

    # reduce: master to strip, then the strip cut into slides, so the seams are continuous by construction
    np.clip(canvas, 0, 255, out=canvas)
    master = canvas.astype(np.uint8)
    del canvas
    out = os.path.join(HERE, "out", name)
    os.makedirs(out, exist_ok=True)
    cv2.imwrite(os.path.join(out, "master.jpg"), master, [cv2.IMWRITE_JPEG_QUALITY, 92])
    strip = cv2.resize(master, (n * sw, sh), interpolation=cv2.INTER_AREA)
    del master
    slides = [strip[:, i * sw:(i + 1) * sw] for i in range(n)]
    assert all(s.shape[:2] == (sh, sw) for s in slides) and np.array_equal(np.hstack(slides), strip), "slides do not join up"
    for old in os.listdir(out):      # a recipe with fewer slides than last time leaves none behind
        if old.startswith("slide-"):
            os.remove(os.path.join(out, old))
    for i, s in enumerate(slides):
        cv2.imwrite(os.path.join(out, "slide-%02d.jpg" % (i + 1)), s, [cv2.IMWRITE_JPEG_QUALITY, 95])
    cv2.imwrite(os.path.join(out, "strip.jpg"), strip, [cv2.IMWRITE_JPEG_QUALITY, 95])

    if guides:                       # a composing aid: seams, slide numbers, the ground, the grid crops on slide 1
        g = strip.copy()
        gy = int(r.get("ground", 0.74) * sh)
        cv2.line(g, (0, gy), (n * sw, gy), (60, 120, 60), 1, cv2.LINE_AA)
        for i in range(n):
            if i:
                cv2.line(g, (i * sw, 0), (i * sw, sh), (40, 40, 200), 2)
            cv2.putText(g, str(i + 1), (i * sw + 18, 52), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (40, 40, 200), 2, cv2.LINE_AA)
        tw = round(sh * 3 / 4)       # the profile grid shows the cover cropped to 3:4 (and 1:1 on older grids)
        cv2.rectangle(g, ((sw - tw) // 2, 0), ((sw + tw) // 2, sh - 1), (180, 90, 20), 2)
        cv2.putText(g, "3:4", ((sw - tw) // 2 + 10, sh - 18), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (180, 90, 20), 2, cv2.LINE_AA)
        cv2.rectangle(g, (0, (sh - sw) // 2), (sw - 1, (sh + sw) // 2), (20, 140, 200), 2)
        cv2.putText(g, "1:1", (sw - 70, (sh + sw) // 2 - 14), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (20, 140, 200), 2, cv2.LINE_AA)
        cv2.imwrite(os.path.join(out, "guides.jpg"), g, [cv2.IMWRITE_JPEG_QUALITY, 92])

    # credits: every source, once; the caption block groups Bower's own photographs into one line
    credits["plants"] = list(credits["plants"].values())
    write_credits(out, credits)

    pk = peak_mb()
    print("sheet %d x %d at master, %d x %d as %d slides of %d x %d; %.1f s, peak memory %s MB" % (
        W, H, n * sw, sh, n, sw, sh, time.time() - t0, "%.0f" % pk if pk else "?"))
    for i in range(n):
        left, right = i * U, (i + 1) * U
        cl = sorted({l for l, a, b in placed if a < left < b}) if i else []
        cr = sorted({l for l, a, b in placed if a < right < b}) if i < n - 1 else []
        print("slide %02d  left: %s\n          right: %s" % (i + 1, ", ".join(cl) or "-", ", ".join(cr) or "-"))
    print(out)

if __name__ == "__main__":
    main(sys.argv[1], "--guides" in sys.argv[2:])
