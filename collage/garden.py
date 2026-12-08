"""The garden: a short seamless loop for Instagram (1080 x 1920). The Bower stays locked in the middle of
the frame for the whole reel; behind it, full-bleed photographs change on the beat; the Bower is either
the hero cut (out/<building>-cut.png as it is) or cut from the photograph that was just behind it, the
same paper shape with its members filled with that photograph's pixels exactly where it lay; giant
plant cut-outs land round it, drawn from their full-size originals. Hard cuts only: nothing eases,
slides, fades or zooms. Run through reel.py (a recipe with "view": "garden"), or directly:

Usage: python -P garden.py reels/<name>.json [--keys]
  ->  out/reels/<name>/<name>.mp4 (with the song), <name>-silent.mp4, <name>-x3.mp4 (the loop three
      times over 48 continuous beats of the song), contact.jpg (a tile per half-beat), contact-beats.jpg
      (a tile per beat), poster.jpg, frames/ (the key drawings, named by beat), credits.json and
      caption-credits.txt.
  --keys renders only frames/, poster.jpg and contact-beats.jpg (no films).

A garden recipe (sizes "at frame scale" are pixels of the output frame, 1080 wide):
{
  "view": "garden",
  "song": "music/secret garden - echo angel.mp3",
  "song_start_beat": 64,                # index into music/beats.json's beats: film time 0 is that beat
  "beats": 16,                          # the loop's length in beats; its last frame cuts to its first
  "frame": [1080, 1920], "fps": 30, "master": 2,
  "paper": [236, 233, 226], "seed": 4,
  "boil": 0, "boil_every": 4,           # paper boil, off by default
  "bower": {"building": "bldg-patches", "bower_width": 0.90, "centre": [0.48, 0.50]},
      # the hero cut out/<building>-cut.png and the render out/<building>.png (whose alpha is the
      # members); the cut's inked box takes bower_width of the frame width, its middle at centre
  "grounds": {"dandelion": {"photo": "Taraxacum", "focus": [0.5, 0.45], "scale": 1.2, "turn": 0.4}},
      # photo: a unique part of a file name in photos/commons/; it covers the frame (overscanned for
      # its turn, under 1 degree), the point focus (shares of the photograph) as near the middle as
      # the photograph allows; scale enlarges it further
  "plants": [{"id": "foxglove", "asset": "foxglove-spire", "at": [0.12, 0.90], "height": 0.78,
              "anchor": "bottom", "turn": 0, "flip": false, "layer": "front"}],
      # at: where the anchor point (bottom, top or centre middle of the cut-out) goes, shares of the
      # frame; height: share of the frame height; turn in degrees about the anchor; layer back (behind
      # the Bower) or front. Drawn from the full-size original photograph (photos/commons/) inside the
      # cut-out's shape, with its torn white margin scaled up; drawn in this order within a layer
  "still": {"recipe": "still-01", "nudge": {"aster": [-0.04, 0.0]}},
      # a still's items placed against the Bower as compose.py places them; nudge in shares of the frame
  "cards": [{"id": "bower", "image": "brand/bower-wordmark.png", "at": [0.48, 0.73], "width": 0.6,
             "margin": 7, "fill": "ink", "turn": 0, "layer": "front"}],
      # a flat RGBA shape (a wordmark) cut from paper: at is its middle, width a share of the frame
      # width, margin the white paper round it in frame px; fill "ink" (its own colour) or a ground key
      # (that photograph's pixels where the card lies). It lands and clears by its id, like a plant
  "landing": [{"frames": 2, "offset": [-10, -14], "turn": 3}, {"frames": 2, "offset": [3, 2], "turn": -1}],
  "events": [
    {"beat": 1, "ground": "dandelion"},     # a ground key, or "paper"
    {"beat": 1, "bower": "hero"},           # "hero", "relay" (cut from the ground showing just before
                                            # this beat) or a ground key
    {"beat": 1.5, "land": "foxglove"},      # a plant's id, or a still item's asset
    {"beat": 13, "clear": "all"}            # "all" or a list of ids: gone on the cut
  ]
}
Beats are 1-indexed; every event starts on the frame nearest its real beat time.
"""
import json, os, subprocess, sys, time, zlib
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from compose import over, paper_ground
from frieze import recipe_pieces, peak_mb, write_credits, load, OWN
from reel import (imread_any, commons_file, photo_index, reduce_to, find_scale, plant_share, turned,
                  label_tile, contact, beat_name, COMMONS)

MATCHES = os.path.join(HERE, "out", "reels", "garden-matches.json")   # find_scale's answers, kept

def photo_file(part):
    """The one photograph in photos/commons/ whose file name contains part (case ignored)."""
    hits = [f for f in os.listdir(COMMONS) if f.lower().endswith(".jpg") and part.lower() in f.lower()]
    if len(hits) != 1:
        raise SystemExit("ground photo %r: %d files match in photos/commons/" % (part, len(hits)))
    return os.path.join(COMMONS, hits[0])

class Garden:
    def __init__(self, path):
        self.r = r = load(path)
        self.name = os.path.splitext(os.path.basename(path))[0]
        self.fw, self.fh = r.get("frame", [1080, 1920])
        self.F = r.get("master", 2)
        self.W, self.H = self.fw * self.F, self.fh * self.F
        self.fps = r.get("fps", 30)
        self.boil = bool(r.get("boil", 0))
        self.boil_every = r.get("boil_every", 4)
        self.paper = paper_ground(self.H, self.W, np.array(r.get("paper", [236, 233, 226]), np.float32), r.get("seed", 4))
        bt = load(os.path.join(HERE, "music", "beats.json"))[os.path.basename(r["song"])]["beats"]
        self.allbeats = bt
        self.k0 = r.get("song_start_beat", 0)
        self.nbeats = r.get("beats", 16)
        if self.k0 + 3 * self.nbeats >= len(bt):
            raise SystemExit("the song has %d beats; three loops from beat %d need %d" % (len(bt), self.k0, self.k0 + 3 * self.nbeats + 1))
        self.t0 = bt[self.k0]
        self.grounds, self.ground_info = {}, {}
        self.plants = {p["id"]: p for p in r.get("plants", [])}
        self.plant_cache, self.plant_info = {}, {}
        self.matches = load(MATCHES) if os.path.exists(MATCHES) else {}
        self.setup_bower()
        self.setup_still()
        self.setup_cards()

    # -- time: one pass of the loop over beats k .. k + nbeats of the song
    def beat_times(self, p=0):
        k = self.k0 + p * self.nbeats
        return [b - self.t0 for b in self.allbeats[k:k + self.nbeats + 1]]

    @staticmethod
    def at_beat(bt, b):
        i = int(np.floor(b)); f = b - i
        t = bt[i - 1]
        return t + f * (bt[i] - t) if f else t

    # -- the Bower
    def setup_bower(self):
        b = self.r.get("bower", {})
        name = b.get("building", "bldg-patches")
        self.bname = name
        cut = cv2.imread(os.path.join(HERE, "out", name + "-cut.png"), cv2.IMREAD_UNCHANGED)
        ren = cv2.imread(os.path.join(HERE, "out", name + ".png"), cv2.IMREAD_UNCHANGED)
        if cut.shape != ren.shape:
            raise SystemExit("out/%s-cut.png and out/%s.png differ in size" % (name, name))
        ys, xs = np.nonzero(cut[..., 3] > 8)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        self.k = b.get("bower_width", 0.90) * self.W / (x1 - x0)
        cx, cy = b.get("centre", [0.48, 0.50])
        self.box_ox = cx * self.W - self.k * (x0 + x1) / 2      # where the building frame's corner goes
        self.box_oy = cy * self.H - self.k * (y0 + y1) / 2
        # the cut at master scale, cropped to its box (plus room for the shadow), placed at integer pixels
        pad = 4
        bx0, by0 = max(0, x0 - pad), max(0, y0 - pad)
        bx1, by1 = min(cut.shape[1], x1 + pad), min(cut.shape[0], y1 + pad)
        X, Y = self.box_ox + self.k * bx0, self.box_oy + self.k * by0
        self.bx, self.by = int(np.floor(X)), int(np.floor(Y))
        w, h = int(np.ceil((bx1 - bx0) * self.k)) + 2, int(np.ceil((by1 - by0) * self.k)) + 2
        A = np.array([[self.k, 0, X - self.bx - self.k * bx0], [0, self.k, Y - self.by - self.k * by0]])
        flag = cv2.INTER_CUBIC if self.k > 1 else cv2.INTER_LINEAR
        cut = cut.copy()
        cut[cut[..., 3] == 0, :3] = (241, 244, 245)          # the margin paper, so no dark rim comes in at the edge
        self.hero = cv2.warpAffine(cut, A, (w, h), flags=flag, borderValue=(241, 244, 245, 0))
        self.members = np.clip(cv2.warpAffine(ren[..., 3].astype(np.float32) / 255, A, (w, h), flags=cv2.INTER_LINEAR, borderValue=0), 0, 1)
        self.bower_cache = {}

    def bower(self, state):
        """The Bower's RGBA at master scale: "hero", or ("cut", ground key)."""
        if state == "hero":
            return self.hero
        if state in self.bower_cache:
            return self.bower_cache[state]
        g = self.ground(state[1])
        h, w = self.hero.shape[:2]
        H, W = g.shape[:2]
        out = self.hero.copy()
        x0, y0, x1, y1 = max(0, self.bx), max(0, self.by), min(W, self.bx + w), min(H, self.by + h)
        m = self.members[y0 - self.by:y1 - self.by, x0 - self.bx:x1 - self.bx, None]
        reg = out[y0 - self.by:y1 - self.by, x0 - self.bx:x1 - self.bx, :3].astype(np.float32)
        out[y0 - self.by:y1 - self.by, x0 - self.bx:x1 - self.bx, :3] = np.clip(reg * (1 - m) + g[y0:y1, x0:x1].astype(np.float32) * m, 0, 255).astype(np.uint8)
        if len(self.bower_cache) > 3:
            self.bower_cache.pop(next(iter(self.bower_cache)))
        self.bower_cache[state] = out
        return out

    # -- grounds
    def ground(self, key):
        """A ground photograph covering the master frame, uint8 BGR (kept once made)."""
        if key in self.grounds:
            return self.grounds[key]
        g = self.r["grounds"][key]
        path = photo_file(g["photo"])
        im = imread_any(path)
        h, w = im.shape[:2]
        W, H = self.W, self.H
        th = np.radians(g.get("turn", 0.0))
        c, s = abs(np.cos(th)), abs(np.sin(th))
        S = max((W * c + H * s) / w, (W * s + H * c) / h) * g.get("scale", 1.0)
        ex, ey = (W * c + H * s) / (2 * S), (W * s + H * c) / (2 * S)    # half the frame's reach, photo px
        fx, fy = g.get("focus", [0.5, 0.5])
        cx = min(max(fx * w, ex), w - ex)
        cy = min(max(fy * h, ey), h - ey)
        r = 1.0
        if S < 1:                                            # reduce first, so nothing aliases
            im = cv2.resize(im, None, fx=S, fy=S, interpolation=cv2.INTER_AREA)
            r = im.shape[1] / w
        R = cv2.getRotationMatrix2D((0, 0), g.get("turn", 0.0), S / r)
        M = np.array([[1, 0, W / 2], [0, 1, H / 2], [0, 0, 1]]) @ np.vstack([R, [0, 0, 1]]) @ np.array([[1, 0, -cx * r], [0, 1, -cy * r], [0, 0, 1]])
        out = cv2.warpAffine(im, M[:2], (W, H), flags=cv2.INTER_CUBIC if S >= 1 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        self.grounds[key] = out
        self.ground_info[key] = {"photo": os.path.relpath(path, HERE).replace("\\", "/"), "frame_px_per_photo_px": S / self.F,
                                 "focus_used": [cx / w, cy / h], "size": [w, h]}
        return out

    # -- plants
    def match(self, asset):
        if asset in self.matches:
            return self.matches[asset]
        meta = load(os.path.join(HERE, "library", asset + ".json"))
        key = commons_file(meta.get("licence", ""))
        path = photo_index().get(key) if key else None
        if not path:
            raise SystemExit("%s: its original photograph is not in photos/commons/" % asset)
        m = find_scale(asset, path)
        if not m or m["img"] is None:
            raise SystemExit("%s: the cut-out does not match its photograph" % asset)
        self.matches[asset] = d = {"photo": os.path.relpath(path, HERE).replace("\\", "/"), "long": int(m["long"]),
                                   "box": [int(v) for v in m["box"]], "err": float(m["err"]), "how": m["how"]}
        os.makedirs(os.path.dirname(MATCHES), exist_ok=True)
        json.dump(self.matches, open(MATCHES, "w", encoding="utf8"), indent=1)
        return d

    def plant(self, pid):
        """(rgba, x, y) of a plant at master scale, from its full-size original."""
        if pid in self.plant_cache:
            return self.plant_cache[pid]
        p = self.plants[pid]
        asset = p["asset"]
        m = self.match(asset)
        cut = cv2.imread(os.path.join(HERE, "library", asset + ".png"), cv2.IMREAD_UNCHANGED)
        full = imread_any(os.path.join(HERE, m["photo"]))
        r = max(full.shape[:2]) / m["long"]                  # original px per cut-out px
        bx, by, bw, bh = m["box"]
        soft = plant_share(cut, reduce_to(full, m["long"])[by:by + bh, bx:bx + bw])
        t = p.get("height", 0.4) * self.H / bh               # master px per cut-out px
        q = t / r                                            # master px per original px
        dw, dh = int(round(bw * t)), int(round(bh * t))
        # the original's pixels in the cut-out's box, at drawing scale
        X0, Y0 = max(0, int(np.floor(bx * r)) - 2), max(0, int(np.floor(by * r)) - 2)
        X1, Y1 = min(full.shape[1], int(np.ceil((bx + bw) * r)) + 3), min(full.shape[0], int(np.ceil((by + bh) * r)) + 3)
        src = full[Y0:Y1, X0:X1]
        del full
        tx, ty = (X0 - bx * r) * q, (Y0 - by * r) * q        # where src's corner lands in the drawing
        if q < 1:
            pre = cv2.resize(src, None, fx=q, fy=q, interpolation=cv2.INTER_AREA)
            rx, ry = pre.shape[1] / src.shape[1], pre.shape[0] / src.shape[0]
            A = np.array([[q / rx, 0, tx], [0, q / ry, ty]])
            pic = cv2.warpAffine(pre, A, (dw, dh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        else:
            A = np.array([[q, 0, tx], [0, q, ty]])
            pic = cv2.warpAffine(src, A, (dw, dh), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        up = cv2.INTER_CUBIC if t > 1 else cv2.INTER_AREA
        alpha = np.clip(cv2.resize(cut[..., 3].astype(np.float32), (dw, dh), interpolation=up), 0, 255)
        sd = np.clip(cv2.resize(soft, (dw, dh), interpolation=up), 0, 1)[..., None]
        margin = np.clip(cv2.resize(cut[..., :3], (dw, dh), interpolation=up).astype(np.float32), 0, 255)
        rgb = pic.astype(np.float32) * sd + margin * (1 - sd)
        rgba = np.dstack([np.clip(rgb, 0, 255), alpha]).astype(np.uint8)
        del pic, margin, sd, alpha
        if p.get("flip"):
            rgba = rgba[:, ::-1].copy()
        anc = p.get("anchor", "bottom")
        ax, ay = dw / 2, (dh if anc == "bottom" else 0 if anc == "top" else dh / 2)
        turn = p.get("turn", 0)
        if turn:                                             # turned about its anchor, on a larger canvas
            M = cv2.getRotationMatrix2D((ax, ay), turn, 1)
            cs = np.array([[0, 0, 1], [dw, 0, 1], [0, dh, 1], [dw, dh, 1]], np.float64) @ M.T
            mn = np.floor(cs.min(0)); mx = np.ceil(cs.max(0))
            M[0, 2] -= mn[0]; M[1, 2] -= mn[1]
            rgba = cv2.warpAffine(rgba, M, (int(mx[0] - mn[0]), int(mx[1] - mn[1])), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
            ax, ay = ax - mn[0], ay - mn[1]
        x, y = p["at"][0] * self.W - ax, p["at"][1] * self.H - ay
        self.plant_cache[pid] = (rgba, x, y)
        self.plant_info[pid] = {"asset": asset, "photo": m["photo"], "frame_px_per_photo_px": q / self.F,
                                "match_err": m["err"], "size_frame_px": [dw / self.F, dh / self.F]}
        return rgba, x, y

    # -- the still's pieces against the Bower
    def setup_still(self):
        s = self.r.get("still")
        self.still = {}
        if not s:
            return
        rec = load(os.path.join(HERE, "recipes", s["recipe"] + ".json"))
        self.still_rec = rec
        cut = cv2.imread(os.path.join(HERE, "out", self.bname + "-cut.png"), cv2.IMREAD_UNCHANGED)
        nud = s.get("nudge", {})
        for pc in recipe_pieces(rec, cut, self.k, self.box_ox, self.box_oy):
            if pc["asset"] is None:
                continue
            dx, dy = nud.get(pc["asset"], [0, 0])
            self.still[pc["asset"]] = (pc["rgba"], pc["x"] + dx * self.W, pc["y"] + dy * self.H, pc["layer"])

    # -- cards: a flat shape, such as a wordmark, as a paper cut-out
    def setup_cards(self):
        """Each card is an RGBA picture's shape cut from paper, inside a white paper margin: filled with its
        own colour ("ink") or with a ground photograph's pixels exactly where the card lies. It lands and
        clears like a plant."""
        self.cards = set()
        for c in self.r.get("cards", []):
            src = cv2.imread(os.path.join(HERE, c["image"]), cv2.IMREAD_UNCHANGED)
            if src is None:
                raise SystemExit("card %s: no picture at %s" % (c["id"], c["image"]))
            ys, xs = np.nonzero(src[..., 3] > 8)
            src = src[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            w = int(round(c.get("width", 0.6) * self.W)); sc = w / src.shape[1]; h = int(round(src.shape[0] * sc))
            src = cv2.resize(src, (w, h), interpolation=cv2.INTER_AREA if sc < 1 else cv2.INTER_CUBIC)
            m = c.get("margin", 7) * self.F                      # the paper margin, master px
            pad = int(np.ceil(m * 1.4)) + 4
            shape = cv2.copyMakeBorder(src[..., 3].astype(np.float32) / 255, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
            ink = cv2.copyMakeBorder(src[..., :3], pad, pad, pad, pad, cv2.BORDER_REPLICATE).astype(np.float32)
            # the paper: the shape grown by the margin, its edge a little uneven, as scissors leave it
            d = cv2.distanceTransform((shape < 0.5).astype(np.uint8), cv2.DIST_L2, 5)
            rng = np.random.default_rng(zlib.crc32(c["id"].encode()))
            n = cv2.GaussianBlur(rng.standard_normal(shape.shape).astype(np.float32), (0, 0), 4 * self.F)
            n /= np.abs(n).max() + 1e-6
            paper = np.clip(m * (1 + 0.3 * n) - d + 0.5, 0, 1)
            H, W = shape.shape
            x, y = c["at"][0] * self.W - W / 2, c["at"][1] * self.H - H / 2
            fill = c.get("fill", "ink")
            if fill != "ink":                                    # the ground's own pixels where the card lies
                g = self.ground(fill)
                xi, yi = int(round(x)), int(round(y))
                if xi < 0 or yi < 0 or xi + W > self.W or yi + H > self.H:
                    raise SystemExit("card %s runs off the frame" % c["id"])
                ink = g[yi:yi + H, xi:xi + W].astype(np.float32)
            rgb = ink * shape[..., None] + np.array((241, 244, 245), np.float32) * (1 - shape[..., None])
            rgba = np.dstack([np.clip(rgb, 0, 255), paper * 255]).astype(np.uint8)
            if c.get("turn"):
                rgba, x, y = turned(rgba, c["turn"], x, y)
            self.still[c["id"]] = (rgba, x, y, c.get("layer", "front"))
            self.cards.add(c["id"])

    # -- frames
    def plan(self, bt):
        """For each frame of one pass (beat times bt, from 0), the key of its drawing; and the events."""
        evs = sorted(self.r["events"], key=lambda e: e["beat"])
        nframes = round(bt[self.nbeats] * self.fps)
        frames = [round(self.at_beat(bt, e["beat"]) * self.fps) for e in evs]
        for e in evs:
            if "land" in e and e["land"] not in self.plants and e["land"] not in self.still:
                raise SystemExit("event at beat %g: nothing called %r to land" % (e["beat"], e["land"]))
        order = [p["id"] for p in self.r.get("plants", [])] + list(self.still)
        poses = self.r.get("landing", [])
        keys = []
        for i in range(nframes):
            ground, bower, placed, last_land = "paper", "hero", [], None
            prev_ground, last_f = "paper", None
            for e, f in zip(evs, frames):
                if f > i:
                    break
                if f != last_f:                              # the ground showing just before this beat
                    prev_ground, last_f = ground, f
                if "ground" in e:
                    ground = e["ground"]
                if "bower" in e:
                    v = e["bower"]
                    if v == "hero":
                        bower = "hero"
                    else:
                        src = prev_ground if v == "relay" else v
                        bower = "hero" if src == "paper" else ("cut", src)
                if "land" in e:
                    if e["land"] not in placed:
                        placed.append(e["land"])
                    last_land = (e["land"], f)
                if "clear" in e:
                    c = e["clear"]
                    placed = [] if c == "all" else [x for x in placed if x not in c]
            landing = None
            if last_land and last_land[0] in placed:
                n = i - last_land[1]; acc = 0
                for pi, ps in enumerate(poses):
                    if acc <= n < acc + ps["frames"]:
                        landing = (last_land[0], pi)
                    acc += ps["frames"]
            cyc = (i // self.boil_every) % 3 if self.boil else 0
            keys.append((ground, bower, tuple(sorted(placed, key=order.index)), landing, cyc))
        return keys, list(zip(evs, frames))

    def piece_at(self, pid):
        if pid in self.plants:
            rgba, x, y = self.plant(pid)
            return rgba, x, y, self.plants[pid].get("layer", "front")
        return self.still[pid]

    def put(self, canvas, pid, landing, cyc, i):
        rgba, x, y, _ = self.piece_at(pid)
        if landing and landing[0] == pid:
            pose = self.r["landing"][landing[1]]
            rgba, x, y = turned(rgba, pose["turn"], x + pose["offset"][0] * self.F, y + pose["offset"][1] * self.F)
        elif self.boil and cyc:
            rng = np.random.default_rng(zlib.crc32(("%s:%d" % (pid, (cyc + i) % 3)).encode()))
            jx, jy = rng.uniform(-1, 1, 2) * self.F
            rgba, x, y = turned(rgba, rng.uniform(-0.25, 0.25), x + jx, y + jy)
        over(canvas, rgba, int(round(x)), int(round(y)))

    def draw(self, key):
        ground, bower, placed, landing, cyc = key
        canvas = self.paper.copy() if ground == "paper" else self.ground(ground).astype(np.float32)
        layer = {pid: self.piece_at(pid)[3] for pid in placed}
        for i, pid in enumerate(placed):
            if layer[pid] == "back":
                self.put(canvas, pid, landing, cyc, i)
        over(canvas, self.bower(bower), self.bx, self.by)
        for i, pid in enumerate(placed):
            if layer[pid] != "back":
                self.put(canvas, pid, landing, cyc, i)
        np.clip(canvas, 0, 255, out=canvas)
        return cv2.resize(canvas.astype(np.uint8), (self.fw, self.fh), interpolation=cv2.INTER_AREA)

def describe(e):
    for k in ("ground", "bower", "land", "clear"):
        if k in e:
            v = e[k]
            return "%s-%s" % (k, v if isinstance(v, str) else "+".join(v))
    return "event"

def song_segment(ff, song, t0, dur, _=None):
    """ffmpeg input args for the song from t0 for dur seconds, faded 6 ms at each end against clicks."""
    return ["-ss", "%.3f" % t0, "-t", "%.3f" % dur, "-i", song], \
           ["-af", "afade=t=in:st=0:d=0.006,afade=t=out:st=%.3f:d=0.006,apad" % (dur - 0.006), "-c:a", "aac", "-b:a", "192k", "-t", "%.3f" % dur]

def main(path, keys_only=False):
    t_start = time.time()
    G = Garden(path)
    out = os.path.join(HERE, "out", "reels", G.name)
    fdir = os.path.join(out, "frames")
    os.makedirs(fdir, exist_ok=True)
    for f in os.listdir(fdir):
        os.remove(os.path.join(fdir, f))
    bt = G.beat_times(0)
    keys, evf = G.plan(bt)
    nframes = len(keys)
    cache = {}
    def get(k):
        if k not in cache:
            cache[k] = G.draw(k)
        return cache[k]

    print("song: beat %d of %s at %.3f s; loop %d beats = %.3f s, %d frames" % (G.k0, os.path.basename(G.r["song"]), G.t0, G.nbeats, bt[-1], nframes))
    print("events (beat, real time s, frame, error ms):")
    worst = 0
    for e, f in evf:
        err = 1000 * (f / G.fps - G.at_beat(bt, e["beat"]))
        worst = max(worst, abs(err))
        print("  %5.1f  %7.3f  %4d  %+5.1f  %s" % (e["beat"], G.at_beat(bt, e["beat"]), f, err, json.dumps({k: v for k, v in e.items() if k != "beat"})))

    # key drawings: each beat and half-beat's first frame, and the landing poses
    named = {}
    for b2 in range(2, 2 * G.nbeats + 2):
        b = b2 / 2
        f = round(G.at_beat(bt, b) * G.fps)
        if f >= nframes:
            continue
        here = [describe(e) for e, ff in evf if ff == f and "land" not in e]
        if not any(ff == f and "land" in e for e, ff in evf):
            named.setdefault(keys[f], "%s-%s" % (beat_name(b), "_".join(here) or "hold"))
        for e, ff in evf:
            if ff == f and "land" in e:
                acc = 0
                for pi, ps in enumerate(G.r.get("landing", [])):
                    named.setdefault(keys[min(f + acc, nframes - 1)], "%s-land-%s-pose%d" % (beat_name(b), e["land"], pi + 1))
                    acc += ps["frames"]
                named.setdefault(keys[min(f + acc, nframes - 1)], "%s-land-%s" % (beat_name(b), e["land"]))
    half = {}
    for b2 in range(2, 2 * G.nbeats + 2):
        f = round(G.at_beat(bt, b2 / 2) * G.fps)
        if f < nframes:
            half[f] = b2 / 2
    lush = keys[round(G.at_beat(bt, 13) * G.fps) - 1] if G.nbeats >= 13 else keys[-1]
    cv2.imwrite(os.path.join(out, "poster.jpg"), get(lush), [cv2.IMWRITE_JPEG_QUALITY, 95])

    def sheets(thumbs):
        ts = [label_tile(thumbs[b], ("%g" % b), 238) for b in sorted(thumbs)]
        cv2.imwrite(os.path.join(out, "contact.jpg"), contact(ts, 8, 238), [cv2.IMWRITE_JPEG_QUALITY, 88])
        tb = [label_tile(thumbs[b], "beat %d" % b, 294) for b in sorted(thumbs) if b == int(b)]
        cv2.imwrite(os.path.join(out, "contact-beats.jpg"), contact(tb, 8, 294), [cv2.IMWRITE_JPEG_QUALITY, 90])

    if keys_only:
        thumbs = {}
        for f, b in half.items():
            thumbs[b] = get(keys[f])
        for k, nm in named.items():
            cv2.imwrite(os.path.join(fdir, nm + ".jpg"), get(k), [cv2.IMWRITE_JPEG_QUALITY, 92])
        sheets(thumbs)
        report(G, cache, worst, nframes, t_start)
        return

    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    enc = ["-c:v", "libx264", "-crf", "14", "-preset", "slow", "-pix_fmt", "yuv420p", "-r", str(G.fps), "-movflags", "+faststart"]
    def pipe(dst):
        return subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "%dx%d" % (G.fw, G.fh),
                                 "-r", str(G.fps), "-i", "-"] + enc + [dst], stdin=subprocess.PIPE)
    silent = os.path.join(out, G.name + "-silent.mp4")
    proc = pipe(silent)
    thumbs = {}
    for i, k in enumerate(keys):
        img = get(k)
        if k in named and not os.path.exists(os.path.join(fdir, named[k] + ".jpg")):
            cv2.imwrite(os.path.join(fdir, named[k] + ".jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
        if i in half:
            thumbs[half[i]] = img
        proc.stdin.write(img.tobytes())
    proc.stdin.close(); proc.wait()
    sheets(thumbs)
    song = os.path.join(HERE, G.r["song"])
    dur = nframes / G.fps
    ain, aout = song_segment(ff, song, G.t0, dur, None)
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", silent] + ain + ["-map", "0:v", "-map", "1:a", "-c:v", "copy"] + aout +
                   ["-movflags", "+faststart", os.path.join(out, G.name + ".mp4")], check=True)
    # three passes over 48 continuous beats: each pass timed to its own beats of the song
    x3 = os.path.join(out, G.name + "-x3-silent.tmp.mp4")
    proc = pipe(x3)
    n3 = round((G.allbeats[G.k0 + 3 * G.nbeats] - G.t0) * G.fps)
    passes = []
    for p in range(3):
        btp = G.beat_times(p)
        kp, _ = G.plan([b - btp[0] for b in btp])
        passes.append((round(btp[0] * G.fps), kp))
    written = 0
    for p, (start, kp) in enumerate(passes):
        end = passes[p + 1][0] if p < 2 else n3
        for i in range(start, end):
            proc.stdin.write(get(kp[min(i - start, len(kp) - 1)]).tobytes()); written += 1
    proc.stdin.close(); proc.wait()
    dur3 = n3 / G.fps
    ain, aout = song_segment(ff, song, G.t0, dur3, None)
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", x3] + ain + ["-map", "0:v", "-map", "1:a", "-c:v", "copy"] + aout +
                   ["-movflags", "+faststart", os.path.join(out, G.name + "-x3.mp4")], check=True)
    os.remove(x3)
    print("x3: %d frames = %.3f s over song beats %d to %d" % (written, dur3, G.k0, G.k0 + 3 * G.nbeats))
    credits(G, out, cache)
    report(G, cache, worst, nframes, t_start)
    print(out)

def credits(G, out, cache):
    marks = load(os.path.join(HERE, "out", G.bname + ".json"))
    used = {pid for k in cache for pid in k[2]}
    plants, seen = [], set()
    for pid in [p["id"] for p in G.r.get("plants", [])] + list(G.still):
        if pid not in used or pid in G.cards:
            continue
        a = G.plants[pid]["asset"] if pid in G.plants else pid
        if a in seen:
            continue
        seen.add(a)
        meta = load(os.path.join(HERE, "library", a + ".json"))
        row = {"asset": a, "source": meta["source"], "credit": meta["credit"], "licence": meta["licence"]}
        if pid in G.plant_info:
            row["drawn_from"] = G.plant_info[pid]["photo"]
        plants.append(row)
    grounds = []
    for gk in dict.fromkeys(k[0] for k in cache if k[0] != "paper"):
        info = G.ground_info[gk]
        side = load(os.path.join(HERE, info["photo"][:-4] + ".json"))
        grounds.append({"ground": gk, "photo": info["photo"], "credit": side.get("credit", ""), "licence": side.get("licence", "")})
    caption_rows = plants + [{"asset": "%s (ground)" % g["ground"], "credit": g["credit"], "licence": g["licence"]} for g in grounds]
    cr = {"film": G.name, "song": G.r["song"], "song_start_beat": G.k0,
          "buildings": [{"building": G.bname, "snapshot": marks["snapshot"], "variant": marks["variant"]}],
          "patches": load(os.path.join(HERE, "textures", "textures.json")),
          "plants": caption_rows, "plant_pieces": plants, "grounds": grounds}
    write_credits(out, cr)

def report(G, cache, worst, nframes, t_start):
    print("bower: building frame x %.3f at master (%.2f frame px per render px), box at (%d, %d) master px" % (G.k, G.k / G.F, G.bx, G.by))
    print("grounds (frame px per photograph px; above 1 is enlarged):")
    for k, v in G.ground_info.items():
        print("  %-12s %.2f  %s  focus used %.2f, %.2f" % (k, v["frame_px_per_photo_px"], os.path.basename(v["photo"]), *v["focus_used"]))
    print("plants (frame px per original px; above 1 is enlarged):")
    for k, v in G.plant_info.items():
        print("  %-14s %-16s %.2f  %4.0f x %4.0f frame px  match err %.2f" % (k, v["asset"], v["frame_px_per_photo_px"], *v["size_frame_px"], v["match_err"]))
    print("film: %d frames at %d fps = %.3f s; %d distinct drawings; worst beat-timing error %.1f ms; boil %s" % (
        nframes, G.fps, nframes / G.fps, len(cache), worst, ("every %d frames" % G.boil_every) if G.boil else "off"))
    pk = peak_mb()
    print("time %.0f s, peak memory %s MB" % (time.time() - t_start, "%.0f" % pk if pk else "?"))

if __name__ == "__main__":
    main(sys.argv[1], "--keys" in sys.argv[2:])
