"""The walk: a looping reel (1080 x 1920) made of moving clips from the trip to the gardens. Each ground is a
clip, playing; on the beat it cuts to the next, and the one it leaves is pulled out into the collage: the
Bower's members are filled with it, in register and still playing, and a torn piece of it stays on top,
then is laid on the pile round the Bower, the clip still playing inside its fixed torn outline. At the end
the pieces come off on the beats, then the Bower, torn in three, and the first clip runs on alone across
the loop's wrap. Real footage, hard cuts, torn paper: nothing morphs, eases or zooms.

Usage:
  python -P moving.py reels/<name>.json --cut <source.mp4>   cut the recipe's clips from the source into video/
  python -P moving.py reels/<name>.json --look               one sheet per clip at the moments it is used
  python -P moving.py reels/<name>.json --keys               frames/, poster.jpg, contact sheets (no films)
  python -P moving.py reels/<name>.json                      the films as well:
  ->  out/reels/<name>/<name>.mp4 (with the song), <name>-silent.mp4, <name>-x3.mp4 (the loop three times
      over, picture and sound, as a player loops it), contact-beats.jpg (a tile per beat), contact-join.jpg
      (the last six frames and the first six, across the wrap), poster.jpg, frames/ (each beat's first
      frame, and every frame of the peak's beat 21 to 22 at full size).

A recipe (positions are shares of the frame, sizes of pieces in frame pixels where said):
{
  "song": "music/secret garden - echo angel.mp3", "song_start_beat": 64, "beats": 32,
  "frame": [1080, 1920], "fps": 30, "seed": 7,
  "bower": {"building": "bldg-patches", "bower_width": 0.90, "centre": [0.48, 0.50],
            "tears": [0.36, 0.66]},          # where the Bower tears in three at the end, shares of its box
  "clips": {
    "walk": {"in": 330.7, "out": 349.0, "cx": 0.31, "anchor_beat": 25, "gamma": 1.0},
        # seconds of the source; cx: the middle of a full-height 9:16 window (608 px of 1920), or
        # "width" for another window, laid at the same scale in the frame's middle. The clip's first frame
        # shows at anchor_beat (default: the beat it becomes the ground), counted round the loop, so a
        # clip anchored late runs on across the wrap. gamma below 1 lightens the middle tones, never the
        # black or white. Where a clip runs out it starts again on a beat (a cut), never reversed or held
    "walk2": {"same_as": "walk", "anchor_beat": 1, "lead": 4.0}
        # the same file on its own timeline: lead seconds into the file at anchor_beat
  },
  "pieces": {
    "walker": {"clip": "walk2", "tear": [0.08, 0.30, 0.62, 0.62], "to": [0.22, 0.83], "turn": -4},
        # tear: the torn piece's box in the frame when it is pulled out, in register with its clip; to:
        # its middle once laid on the pile, turned by turn degrees. "shape": "oval" cuts the clip's own
        # bright oval (a locked shot of an opening to the sky) instead, at "scale"
  },
  "cards": [{"id": "bower", "image": "brand/bower-wordmark.png", "at": [0.48, 0.74], "width": 0.64, "margin": 7}],
  "landing": [{"frames": 2, "offset": [-10, -14], "turn": 3}, {"frames": 2, "offset": [3, 2], "turn": -1}],
  "events": [
    {"beat": 1, "ground": "walk"},           # a clip
    {"beat": 3, "bower": "hero"},            # "hero" (the patch-clad cut-out), a clip, or "relay": the
                                             # clip that was the ground just before this beat
    {"beat": 5, "pull": "walker"},           # the piece stays on top, torn out in register
    {"beat": 5.5, "place": "walker"},        # and is laid on the pile (with the landing poses)
    {"beat": 10, "land": "moon"},            # a piece laid straight on the pile
    {"beat": 26, "off": ["walker"]},         # pieces (or cards) gone on the cut
    {"beat": 29, "bower_off": [0]}           # Bower parts gone: 0 left, 1 middle, 2 right
  ]
}
Beats are 1-indexed; every event starts on the frame nearest its real beat time.

Opt-ins (a recipe without them renders as before):
  "video_dir": "video/walk-2"                 where the clips are cut to and read from
  "bower": {..., "margin": 4, "shadow": [dx, dy, blur, strength],
            "contrast": {"dL": 15, "dab": 15, "dE": 32}}
        margin: extra paper round the Bower, frame px. "bower": "auto" in an event fills the Bower with
        the clip that was the ground just before only if, at three moments, its mean lightness or colour
        (CIELAB) differs from the ground under the members by dL or dab, and (with dE) the weakest quarter
        of the member pixels differs by dE; otherwise the hero. The choice is printed per beat.
  pieces: "scale" shrinks a torn piece as well as an oval
  cards are drawn plain by default (the flat mark, its colour from the picture behind it, garden.plain_mark);
  "paper": true for the old cut-out, with "turn", and "label": {"pad": [px, py], "paper": [B, G, R]}: the wordmark in ink on a torn strip
  "band_check": true, "cover_beats": [...]    print pieces inside the band round the Bower, and the share
                                              of the frame where the ground still shows at those beats
  "encode": {"crf", "maxrate", "bufsize"}, "encode_x3": {...}   delivery bitrates (default: crf 12 master)
  "beats_file": "beats/<song>.json"           the song's beats from this file instead of music/beats.json
  "poster_beat", "peak_beat"                  where poster.jpg and the full-size peak frames come from
                                              (defaults 24.5 and 21; a shorter reel must set them)
  clips: "src": "video/robot/<file>.mp4"      this clip cut from its own file (any size: scaled to 1080 high
        first, so a 1280 x 720 file is 1920 x 1080 before the window is cut); --cut needs no source then.
        "width": 1920 keeps the whole of a 16:9 file, for a landscape torn piece
  {"beat": 1, "ground": "paper"}              a paper ground (compose.paper_ground, "paper" RGB colour)
  "bower": {..., "film": {"frames": "out/growth/<film>", "frames_close": "out/growth/<film>-2x",
                          "timeline": [[beat, film frame], ...], "outline": {"margin": 6}}}
        the Bower is the film's frame 0000 (bare timber) instead of a building's cut, its members that
        frame's own shape; {"beat": 9, "bower": "film"} then plays the film there on the timeline (frame 0
        before the first pin, the last after), in the wide view with a paper margin round its whole shape
        recomputed each frame; {"beat": 11, "view": [cx, cy, w]} a crop of the film (shares of its frame)
        filling the reel's width, "wide" back to the whole Bower; hard cuts, the film keeps playing
  "contact_half": true                        contact.jpg as well: a tile per half beat
  "caption_lines": [...], "credits": {...}    credits.json and caption-credits.txt (the lines, then the
                                              recipe's credits lines)
"""
import json, os, subprocess, sys, time, zlib
import numpy as np, cv2
import imageio_ffmpeg

HERE = os.path.dirname(os.path.abspath(__file__))
FF = imageio_ffmpeg.get_ffmpeg_exe()
PAPER = np.array((241, 244, 245), np.float32)          # BGR, the cut-out paper of garden.py
SHADOW = np.array((60, 55, 50), np.float32)
SRC_H = 1080

def load(p):
    with open(p, encoding="utf8") as f:
        return json.load(f)

def label_tile(img, text, w):
    h = int(round(img.shape[0] * w / img.shape[1]))
    t = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
    band = np.full((26, w, 3), 246, np.uint8)
    cv2.putText(band, text, (6, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (40, 40, 40), 1, cv2.LINE_AA)
    return np.vstack([band, t])

def contact(tiles, per_row, gap=6):
    rows = []
    blank = np.full_like(tiles[0], 236)
    for i in range(0, len(tiles), per_row):
        row = tiles[i:i + per_row] + [blank] * (per_row - len(tiles[i:i + per_row]))
        rows.append(np.hstack([np.pad(t, ((gap // 2, gap // 2), (gap // 2, gap // 2), (0, 0)), constant_values=236) for t in row]))
    return np.vstack(rows)

def noise(shape, sigma, seed):
    """Smooth noise scaled to about -1 .. 1."""
    rng = np.random.default_rng(seed)
    n = cv2.GaussianBlur(rng.standard_normal(shape).astype(np.float32), (0, 0), sigma)
    return n / (3 * n.std() + 1e-6)

def aff(M):
    return np.vstack([M, [0, 0, 1]])

# ---------------------------------------------------------------- reading clips

class Reader:
    """Frames of one clip file, read forward through one ffmpeg process; reopened (seeking) when asked
    for a frame out of order. Full-range BT.709 decoded as such, so blacks and whites come through."""
    def __init__(self, path, w, fps):
        self.path, self.w, self.fps = path, w, fps
        self.p, self.pos, self.last = None, None, None
        self.n = w * SRC_H * 3

    def open(self, local):
        self.close()
        ss = max(0.0, (local - 0.25) / self.fps)
        self.p = subprocess.Popen([FF, "-v", "fatal", "-ss", "%.4f" % ss, "-i", self.path, "-vf",
                                   "scale=in_color_matrix=bt709:in_range=full:flags=lanczos+accurate_rnd+full_chroma_int,format=bgr24",
                                   "-f", "rawvideo", "-"], stdout=subprocess.PIPE, bufsize=self.n * 2)
        self.pos = local

    def get(self, local):
        if self.last is not None and local == self.pos - 1:
            return self.last
        if self.p is None or local != self.pos:
            self.open(local)
        b = self.p.stdout.read(self.n)
        if len(b) < self.n:
            raise SystemExit("%s: no frame %d (the file is shorter than the recipe asks)" % (self.path, local))
        self.last = np.frombuffer(b, np.uint8).reshape(SRC_H, self.w, 3)
        self.pos += 1
        return self.last

    def close(self):
        if self.p:
            self.p.stdout.close(); self.p.kill(); self.p.wait()
            self.p = None

# ---------------------------------------------------------------- the reel

class Walk:
    def __init__(self, path):
        self.r = r = load(path)
        self.name = os.path.splitext(os.path.basename(path))[0]
        self.fw, self.fh = r.get("frame", [1080, 1920])
        self.fps = r.get("fps", 30)
        self.seed = r.get("seed", 7)
        bt = load(os.path.join(HERE, r.get("beats_file", os.path.join("music", "beats.json"))))[os.path.basename(r["song"])]["beats"]
        self.allbeats = bt
        self.k0 = r["song_start_beat"]
        self.nbeats = r["beats"]
        self.t0 = bt[self.k0]
        self.bt = [b - self.t0 for b in bt[self.k0:self.k0 + self.nbeats + 1]]
        self.N = round(self.bt[-1] * self.fps)
        self.events = sorted(r["events"], key=lambda e: e["beat"])
        self.setup_clips()
        self.setup_bower()
        self.setup_film()
        self.setup_pieces()
        self.setup_cards()
        self.cover = None
        self.plan()
        if any(e.get("bower") == "auto" for e in self.events):
            self.resolve_auto()
            self.plan()

    def at_beat(self, b):
        i = int(np.floor(b)); f = b - i
        t = self.bt[i - 1]
        return t + f * (self.bt[i] - t) if f else t

    def frame_of(self, b):
        return round(self.at_beat(b) * self.fps)

    # -- clips: files, timelines, registration
    def clip_file(self, cid):
        c = self.r["clips"][cid]
        return os.path.join(HERE, self.r.get("video_dir", "video"), c.get("same_as", cid) + ".mp4")

    def clip_spec(self, cid):
        c = dict(self.r["clips"][cid])
        if "same_as" in c:
            base = dict(self.r["clips"][c["same_as"]]); base.pop("anchor_beat", None)
            base.update(c); c = base
        return c

    def setup_clips(self):
        self.clips = {}
        ground_beat = {}
        for e in self.events:
            if "ground" in e:
                ground_beat.setdefault(e["ground"], e["beat"])
        beats = [self.frame_of(b) for b in range(1, self.nbeats + 1)]
        for cid in self.r["clips"]:
            c = self.clip_spec(cid)
            w = int(c.get("width", 608))
            nfile = round((c["out"] - c["in"]) * self.fps)
            fa = self.frame_of(c.get("anchor_beat", ground_beat.get(cid, 1)))
            lead = round(c.get("lead", 0) * self.fps)
            # the clip's frame for each film frame, round the loop from its anchor; where it would run out
            # it starts again on the last beat it can reach
            bd = sorted((b - fa) % self.N for b in beats)
            local, s, restarts = [], 0, []
            for d in range(self.N):
                if d in bd and d > s:
                    nxt = [x for x in bd if x > d]
                    nxt = nxt[0] if nxt else self.N
                    if lead + (nxt - s) > nfile:
                        s = d; restarts.append((fa + d) % self.N)
                local.append(lead + d - s)
            table = [0] * self.N
            for d in range(self.N):
                table[(fa + d) % self.N] = local[d]
            sx = self.fw / 608 if w == 608 else self.fh / SRC_H
            sy = self.fh / SRC_H
            # source px -> frame px, pixel centres as cv2.resize has them; the window's middle on the frame's
            M = np.array([[sx, 0, 0.5 * sx - 0.5 + (self.fw - sx * w) / 2], [0, sy, 0.5 * sy - 0.5]])
            g = c.get("gamma", 1.0)
            lut = np.clip(255 * (np.arange(256) / 255.0) ** g + 0.5, 0, 255).astype(np.uint8)
            self.clips[cid] = {"w": w, "nfile": nfile, "table": table, "M": M, "lut": lut, "gamma": g,
                               "restarts": restarts, "file": self.clip_file(cid), "spec": c}
        self.readers = {}

    def src(self, cid, f):
        """The clip's source frame (uint8 BGR, its gamma applied) at film frame f."""
        c = self.clips[cid]
        if cid not in self.readers:
            self.readers[cid] = Reader(c["file"], c["w"], self.fps)
        im = self.readers[cid].get(c["table"][f])
        return cv2.LUT(im, c["lut"]) if c["gamma"] != 1.0 else im

    def close(self):
        for r in self.readers.values():
            r.close()

    def registered(self, cid, f, box):
        """The clip at film frame f, in register, over box (x0, y0, x1, y1) of the frame: float32."""
        x0, y0, x1, y1 = box
        M = self.clips[cid]["M"].copy()
        M[:, 2] -= (x0, y0)
        return cv2.warpAffine(self.src(cid, f), M, (x1 - x0, y1 - y0), flags=cv2.INTER_LANCZOS4,
                              borderMode=cv2.BORDER_REFLECT).astype(np.float32)

    def ground(self, cid, f):
        if cid == "paper":                                   # opt-in: a paper ground
            if not hasattr(self, "paper"):
                if HERE not in sys.path:
                    sys.path.insert(0, HERE)
                from compose import paper_ground
                self.paper = paper_ground(self.fh, self.fw, np.array(self.r.get("paper", [236, 233, 226]), np.float32), self.seed)
            return self.paper.copy()
        c = self.clips[cid]
        if c["w"] == 608:
            g = cv2.resize(self.src(cid, f), (self.fw, self.fh), interpolation=cv2.INTER_LANCZOS4)
            return g.astype(np.float32)
        return self.registered(cid, f, (0, 0, self.fw, self.fh))

    # -- the Bower, at frame scale, and its three torn parts
    def setup_bower(self):
        b = self.r["bower"]
        name = b.get("building", "bldg-patches")
        self.bname = name
        if b.get("film"):                                    # opt-in: the film's bare frame is the Bower
            cut = cv2.imread(os.path.join(HERE, b["film"]["frames"], "frames", "0000.png"), cv2.IMREAD_UNCHANGED)
            ren = cut
        else:
            cut = cv2.imread(os.path.join(HERE, "out", name + "-cut.png"), cv2.IMREAD_UNCHANGED)
            ren = cv2.imread(os.path.join(HERE, "out", name + ".png"), cv2.IMREAD_UNCHANGED)
        ys, xs = np.nonzero(cut[..., 3] > 8)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        pad = 6
        x0, y0, x1, y1 = max(0, x0 - pad), max(0, y0 - pad), min(cut.shape[1], x1 + pad), min(cut.shape[0], y1 + pad)
        k = b.get("bower_width", 0.90) * self.fw / (x1 - x0 - 2 * pad)
        cx, cy = b.get("centre", [0.48, 0.50])
        cut = cut[y0:y1, x0:x1].copy()
        cut[cut[..., 3] == 0, :3] = PAPER.astype(np.uint8)
        w, h = int(round(cut.shape[1] * k)), int(round(cut.shape[0] * k))
        hero = cv2.resize(cut, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)
        self.members = np.clip(cv2.resize(ren[y0:y1, x0:x1, 3].astype(np.float32) / 255, (w, h), interpolation=cv2.INTER_AREA), 0, 1)
        self.bx, self.by = int(round(cx * self.fw - w / 2)), int(round(cy * self.fh - h / 2))
        # render px -> frame px, as cv2.resize placed the hero (for the film, on the render's pixel grid)
        kx, ky = w / cut.shape[1], h / cut.shape[0]
        self.render_to_frame = np.array([[kx, 0, self.bx + (0.5 - x0) * kx - 0.5], [0, ky, self.by + (0.5 - y0) * ky - 0.5]])
        self.hero_rgb, self.hero_a = hero[..., :3], hero[..., 3] / 255
        m = b.get("margin", 0)                               # opt-in: more paper round the cut, frame px
        if m:
            P = int(np.ceil(m)) + 4
            border = lambda im: cv2.copyMakeBorder(im, P, P, P, P, cv2.BORDER_CONSTANT, value=0)
            a0 = border(self.hero_a.astype(np.float32))
            rgb0 = cv2.copyMakeBorder(self.hero_rgb, P, P, P, P, cv2.BORDER_REPLICATE)
            self.members = border(self.members)
            d = cv2.distanceTransform((a0 < 0.5).astype(np.uint8), cv2.DIST_L2, 5)
            n = noise(a0.shape, 3, self.seed * 31)
            add = np.clip(m * (1 + 0.35 * n) - d + 0.5, 0, 1)
            a1 = np.maximum(a0, add)
            rgb0 = (rgb0 * a0[..., None] + PAPER * (a1 - a0)[..., None]) / np.maximum(a1, 1e-4)[..., None]
            self.hero_rgb, self.hero_a = rgb0.astype(np.float32), a1.astype(np.float32)
            self.bx, self.by = self.bx - P, self.by - P
            h, w = a1.shape
        self.bower_shadow = tuple(b.get("shadow", [3, 4, 3.0, 0.22]))
        # three parts, torn apart along two wandering lines
        tears = b.get("tears", [0.36, 0.66])
        yy = np.arange(h, dtype=np.float32)
        xx = np.arange(w, dtype=np.float32)[None, :]
        rng_seed = self.seed * 101
        lines = []
        for j, tx in enumerate(tears):
            n1 = noise((h, 1), 40, rng_seed + j)[:, 0]; n2 = noise((h, 1), 3, rng_seed + 10 + j)[:, 0]
            lines.append(tx * w + 30 * n1 + 4 * n2)
        sides = [np.clip(xx - L[:, None] + 0.5, 0, 1) for L in lines]   # 1 right of the line
        self.parts = [1 - sides[0], sides[0] * (1 - sides[1]), sides[1]]
        # the white of a fresh tear, a few pixels on each side of each line
        self.tear_bands = []
        for j, L in enumerate(lines):
            wid = 2.5 + 1.5 * noise((h, 1), 12, rng_seed + 20 + j)[:, 0]
            d = np.abs(xx - L[:, None])
            self.tear_bands.append(np.clip(wid[:, None] - d + 0.5, 0, 1))
        self.bower_box = (self.bx, self.by, self.bx + w, self.by + h)

    def draw_bower(self, canvas, state, off, f):
        x0, y0, x1, y1 = self.bower_box
        rgb = self.hero_rgb
        if state != "hero":
            reg = self.registered(state, f, self.bower_box)
            m = self.members[..., None]
            rgb = rgb * (1 - m) + reg * m
        a = self.hero_a.copy()
        keep = sum(p for i, p in enumerate(self.parts) if i not in off)
        if off:
            a = a * np.clip(keep, 0, 1)
            # a torn line whose neighbour is gone shows white paper on the side that stays
            white = np.zeros_like(a)
            for j, band in enumerate(self.tear_bands):
                left, right = j, j + 1
                if (left in off) != (right in off):
                    white = np.maximum(white, band)
            white = white * a
            rgb = rgb * (1 - white[..., None]) + PAPER * white[..., None]
        self.over(canvas, rgb, a, x0, y0, shadow=self.bower_shadow)

    # -- opt-in: the Bower as a film (frames on the render's pixel grid, frame 0000 the bare timber)
    def setup_film(self):
        fl = self.r["bower"].get("film") if isinstance(self.r.get("bower"), dict) else None
        self.film = None
        if not fl:
            return
        def fset(rel):
            d = os.path.join(HERE, rel)
            meta = load(os.path.join(d, "meta.json"))
            n = int(meta["frame_count"] if "frame_count" in meta else meta["frames"])
            files = [os.path.join(d, "frames", "%04d.png" % i) for i in range(n)]
            missing = [p for p in files if not os.path.exists(p)]
            if missing:
                raise SystemExit("film %s: %d of %d frames missing" % (rel, len(missing), n))
            h, w = cv2.imread(files[0], cv2.IMREAD_UNCHANGED).shape[:2]
            return {"files": files, "n": n, "scale": float(meta.get("scale", 1)), "size": (w, h), "dir": rel, "meta": meta}
        wide = fset(fl["frames"])
        close = fset(fl["frames_close"]) if fl.get("frames_close") else wide
        if close["n"] != wide["n"]:
            raise SystemExit("film: the close set has %d frames, the wide %d" % (close["n"], wide["n"]))
        pins = fl.get("timeline", [[1, 0], [self.nbeats, wide["n"] - 1]])
        self.film = {"wide": wide, "close": close, "n": wide["n"], "pins": pins, "outline": fl.get("outline")}

    def film_index(self, f):
        F = self.film
        fx = [self.frame_of(b) for b, _ in F["pins"]]
        return int(np.clip(round(float(np.interp(f, fx, [v for _, v in F["pins"]]))), 0, F["n"] - 1))

    def lay_film(self, canvas, f, view):
        """The film frame for reel frame f, over the canvas: in the hero's place (wide), or as a crop filling
        the reel's width (view). Premultiplied, so no fringe; the wide view gets a paper margin and shadow."""
        F = self.film
        idx = self.film_index(f)
        if view is None:
            s = F["wide"]
            A = self.render_to_frame.copy()
            A[:, :2] /= s["scale"]
        else:
            s = F["close"]
            Wf, Hf = s["size"]
            cx, cy, w = view
            q = self.fw / (w * Wf)
            A = np.array([[q, 0, self.fw / 2 - q * cx * Wf], [0, q, self.fh / 2 - q * cy * Hf]])
        im = cv2.imread(s["files"][idx], cv2.IMREAD_UNCHANGED)
        # only the part that lands on the frame, with a margin for the filter
        q = A[0, 0]
        X0 = max(0, int(np.floor(-A[0, 2] / q)) - 4); Y0 = max(0, int(np.floor(-A[1, 2] / q)) - 4)
        X1 = min(im.shape[1], int(np.ceil((self.fw - A[0, 2]) / q)) + 4); Y1 = min(im.shape[0], int(np.ceil((self.fh - A[1, 2]) / q)) + 4)
        im = im[Y0:Y1, X0:X1].astype(np.float32)
        A = A.copy(); A[:, 2] += A[:, :2] @ np.array([X0, Y0])
        a = im[..., 3:4] / 255
        pm = np.dstack([im[..., :3] * a, a])
        if q < 0.8:                                          # reduce first, so nothing aliases
            sm = cv2.resize(pm, None, fx=q * 1.25, fy=q * 1.25, interpolation=cv2.INTER_AREA)
            rx, ry = sm.shape[1] / pm.shape[1], sm.shape[0] / pm.shape[0]
            A = A @ np.diag([1 / rx, 1 / ry, 1]); pm = sm
        flag = cv2.INTER_CUBIC if A[0, 0] > 1 else cv2.INTER_LINEAR
        pm = cv2.warpAffine(pm, A, (self.fw, self.fh), flags=flag, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        alpha = np.clip(pm[..., 3], 0, 1)
        o = F.get("outline")
        if view is None and o:                               # a paper margin round the whole shape, as the cut-outs have
            m = o.get("margin", 6)
            if not hasattr(self, "_film_noise"):
                self._film_noise = noise((self.fh, self.fw), 4, self.seed * 77)
            sh = cv2.morphologyEx(alpha, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
            d = cv2.distanceTransform((sh < o.get("threshold", 0.3)).astype(np.uint8), cv2.DIST_L2, 5)
            paper = cv2.GaussianBlur(np.clip(m * (1 + 0.6 * self._film_noise) - d + 0.5, 0, 1), (0, 0), o.get("soft", 0.8))
            dx, dy, blur, st = self.bower_shadow
            shd = cv2.warpAffine(cv2.GaussianBlur(paper, (0, 0), blur) * st, np.float32([[1, 0, dx], [0, 1, dy]]), (self.fw, self.fh))
            canvas[:] = canvas * (1 - shd[..., None]) + SHADOW * shd[..., None]
            canvas[:] = canvas * (1 - paper[..., None]) + PAPER * paper[..., None]
            if self.cover is not None:
                self.cover = np.maximum(self.cover, paper)
        canvas[:] = canvas * (1 - alpha[..., None]) + np.clip(pm[..., :3], 0, 255)
        if self.cover is not None:
            self.cover = np.maximum(self.cover, alpha)

    # -- compositing
    def over(self, canvas, rgb, a, x, y, shadow=None):
        H, W = canvas.shape[:2]
        h, w = a.shape
        if shadow:
            dx, dy, blur, st = shadow
            pad = int(3 * blur) + 2
            ap = cv2.copyMakeBorder(a, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
            sh = cv2.GaussianBlur(ap, (0, 0), blur) * st
            self.blend(canvas, None, sh, x + dx - pad, y + dy - pad, SHADOW)
        self.blend(canvas, rgb, a, x, y)
        if self.cover is not None:
            self.blend(self.cover, None, a, x, y, np.float32(1))

    @staticmethod
    def blend(canvas, rgb, a, x, y, colour=None):
        H, W = canvas.shape[:2]
        h, w = a.shape
        X0, Y0, X1, Y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
        if X0 >= X1 or Y0 >= Y1:
            return
        aa = a[Y0 - y:Y1 - y, X0 - x:X1 - x, None]
        src = colour if rgb is None else rgb[Y0 - y:Y1 - y, X0 - x:X1 - x]
        if canvas.ndim == 2:
            aa = aa[..., 0]
        canvas[Y0:Y1, X0:X1] = canvas[Y0:Y1, X0:X1] * (1 - aa) + src * aa

    # -- pieces: a torn (or cut) shape with a clip playing inside
    def setup_pieces(self):
        self.pieces = {}
        for pid, p in self.r["pieces"].items():
            cid = p["clip"]
            sc = p.get("scale", 1.0)
            seed = zlib.crc32(pid.encode()) + self.seed
            if p.get("shape") == "oval":
                box, ell = self.find_oval(cid)
            else:
                t = p["tear"]
                box = (t[0] * self.fw, t[1] * self.fh, t[2] * self.fw, t[3] * self.fh)
            bx0, by0, bx1, by1 = box
            pad = 14
            bw, bh = int(np.ceil((bx1 - bx0) * sc)) + 2 * pad, int(np.ceil((by1 - by0) * sc)) + 2 * pad
            # piece space q: registered frame px p as q = sc * (p - (bx0, by0)) + pad
            Q = np.array([[sc, 0, pad - sc * bx0], [0, sc, pad - sc * by0]])
            if p.get("shape") == "oval":
                (ecx, ecy), (ea, eb), ang = ell
                c = Q @ np.array([ecx, ecy, 1])
                shape = np.zeros((bh * 4, bw * 4), np.uint8)
                cv2.ellipse(shape, ((c[0] * 4 + 1.5, c[1] * 4 + 1.5), (ea * sc * 4, eb * sc * 4), ang), 255, -1, cv2.LINE_AA)
                inner = cv2.resize(shape, (bw, bh), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
                d = cv2.distanceTransform((inner < 0.5).astype(np.uint8), cv2.DIST_L2, 5)
                m = 4.0 + 0.8 * noise((bh, bw), 20, seed)                  # scissors: an even margin
                paper = np.clip(m - d + 0.5, 0, 1)
                paper = np.maximum(paper, inner)
            else:
                inner, paper = self.torn(bw, bh, pad, seed)
            src_q = aff(Q) @ aff(self.clips[cid]["M"])                     # source px -> piece space
            grain = (np.random.default_rng(seed).normal(0, 2.5, (bh, bw, 1))).astype(np.float32)
            margin = np.clip(PAPER + grain - 4 * noise((bh, bw), 30, seed + 5)[..., None], 0, 255)
            centre = np.array([bw / 2, bh / 2])
            reg_c = np.array([(bx0 + bx1) / 2, (by0 + by1) / 2])
            self.pieces[pid] = {"clip": cid, "inner": inner, "paper": paper, "margin": margin, "src_q": src_q,
                                "size": (bw, bh), "centre": centre, "reg_c": reg_c, "scale": sc,
                                "to": p.get("to"), "turn": p.get("turn", 0), "cache": {}}

    def torn(self, bw, bh, pad, seed):
        """A hand-torn piece in a bw x bh box: the outer edge of the paper and the inner edge of the picture."""
        rng = np.random.default_rng(seed)
        w, h = bw - 2 * pad, bh - 2 * pad
        j = 0.025 * min(w, h)
        quad = np.array([[pad, pad], [pad + w, pad], [pad + w, pad + h], [pad, pad + h]], np.float32)
        quad += rng.uniform(-j, j, quad.shape).astype(np.float32)
        quad[:, 0] = np.clip(quad[:, 0], 3, bw - 3); quad[:, 1] = np.clip(quad[:, 1], 3, bh - 3)
        S = 4
        m = np.zeros((bh * S, bw * S), np.uint8)
        cv2.fillPoly(m, [(quad * S).astype(np.int32)], 255, cv2.LINE_AA)
        poly = cv2.resize(m, (bw, bh), interpolation=cv2.INTER_AREA) > 127
        d = cv2.distanceTransform(poly.astype(np.uint8), cv2.DIST_L2, 5) - cv2.distanceTransform((~poly).astype(np.uint8), cv2.DIST_L2, 5)
        low, mid, fib = noise((bh, bw), 22, seed + 1), noise((bh, bw), 5, seed + 2), noise((bh, bw), 0.8, seed + 3)
        e_out = d - 3 + 6 * low + 2.2 * mid + 1.2 * fib
        paper = cv2.GaussianBlur(np.clip(e_out + 0.5, 0, 1), (0, 0), 0.5)
        # the white core of the paper shows where it tore towards us: wide on some runs, nearly none on others
        wide = np.clip(5 + 10 * noise((bh, bw), 35, seed + 4), 0.8, 13)
        e_in = e_out - wide + 1.5 * noise((bh, bw), 3, seed + 6) + 0.8 * fib
        inner = np.minimum(np.clip(e_in + 0.5, 0, 1), paper)
        return inner.astype(np.float32), paper.astype(np.float32)

    def find_oval(self, cid):
        """The bright oval of sky in a locked shot: its box and ellipse in registered frame px."""
        c = self.clips[cid]
        im = self.src(cid, (c["table"].index(0) if 0 in c["table"] else 0))
        hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
        sky = ((hsv[..., 2] > 150) | (hsv[..., 1] > 90)).astype(np.uint8)
        sky = cv2.morphologyEx(sky, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
        n, lab, st, _ = cv2.connectedComponentsWithStats(sky)
        i = 1 + int(np.argmax(st[1:, 4]))
        cs, _ = cv2.findContours((lab == i).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        (ex, ey), (ea, eb), ang = cv2.fitEllipse(max(cs, key=len))
        M = c["M"]
        s = M[0, 0]
        cx, cy = M @ np.array([ex, ey, 1])
        ea, eb = (ea - 16) * s, (eb - 16) * s                                # just inside the rim
        r = max(ea, eb) / 2 + 2
        self.oval_info = {"ellipse_src_px": [ex, ey, ea / s, eb / s, ang]}
        return (cx - r, cy - r, cx + r, cy + r), ((cx, cy), (ea, eb), ang)

    def piece_pose(self, pid, mode, pose):
        """(piece space -> frame affine) for a piece registered, or placed with a landing pose."""
        P = self.pieces[pid]
        if mode == "reg":
            sc = P["scale"]
            return np.array([[1 / sc, 0, P["reg_c"][0] - P["centre"][0] / sc], [0, 1 / sc, P["reg_c"][1] - P["centre"][1] / sc]])
        to = np.array(P["to"]) * (self.fw, self.fh)
        turn = P["turn"]
        if pose is not None:
            ps = self.r["landing"][pose]
            to = to + ps["offset"]; turn += ps["turn"]
        R = cv2.getRotationMatrix2D((float(P["centre"][0]), float(P["centre"][1])), turn, 1.0)
        R[:, 2] += to - P["centre"]
        return R

    def draw_piece(self, canvas, pid, mode, pose, f):
        P = self.pieces[pid]
        key = (mode, pose)
        if key not in P["cache"]:
            A = self.piece_pose(pid, mode, pose)
            bw, bh = P["size"]
            cs = np.array([[0, 0, 1], [bw, 0, 1], [0, bh, 1], [bw, bh, 1]], np.float64) @ A.T
            x0, y0 = int(np.floor(cs[:, 0].min())) - 12, int(np.floor(cs[:, 1].min())) - 12
            x1, y1 = int(np.ceil(cs[:, 0].max())) + 12, int(np.ceil(cs[:, 1].max())) + 12
            A2 = A.copy(); A2[:, 2] -= (x0, y0)
            size = (x1 - x0, y1 - y0)
            warp = lambda im, fl=cv2.INTER_LINEAR: cv2.warpAffine(im, A2, size, flags=fl, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            paper, inner = np.clip(warp(P["paper"]), 0, 1), np.clip(warp(P["inner"]), 0, 1)
            margin = warp(P["margin"])
            S = aff(A2) @ P["src_q"]                                       # source px -> this box
            pre = 1.0
            if S[0, 0] ** 2 + S[1, 0] ** 2 < 0.5:                          # shrinking a lot: reduce first
                pre = float(np.sqrt(S[0, 0] ** 2 + S[1, 0] ** 2)) * 1.3
            if pre != 1.0:
                S = S @ np.diag([1 / pre, 1 / pre, 1])
            P["cache"][key] = (x0, y0, size, S[:2], pre, paper, inner, margin)
        x0, y0, size, S, pre, paper, inner, margin = P["cache"][key]
        im = self.src(P["clip"], f)
        if pre != 1.0:
            im = cv2.resize(im, None, fx=pre, fy=pre, interpolation=cv2.INTER_AREA)
        pic = cv2.warpAffine(im, S, size, flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
        rgb = pic * inner[..., None] + margin * (1 - inner[..., None])
        self.over(canvas, rgb, paper, x0, y0, shadow=(3, 5, 3.5, 0.30))

    # -- cards: the wordmark cut from paper (as garden.py's cards, at frame scale)
    def setup_cards(self):
        self.cards = {}
        for c in self.r.get("cards", []):
            src = cv2.imread(os.path.join(HERE, c["image"]), cv2.IMREAD_UNCHANGED)
            ys, xs = np.nonzero(src[..., 3] > 8)
            src = src[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            w = int(round(c.get("width", 0.6) * self.fw)); sc = w / src.shape[1]; h = int(round(src.shape[0] * sc))
            src = cv2.resize(src, (w, h), interpolation=cv2.INTER_AREA if sc < 1 else cv2.INTER_CUBIC)
            if not c.get("paper"):                           # the default: the flat mark itself, crisp, upright, no paper,
                sh = src[..., 3].astype(np.float32) / 255     # torn strip or shadow (garden.plain_mark); "paper": true for the cut-out
                self.cards[c["id"]] = {"plain": True, "a": sh, "ink": src[..., :3].astype(np.float32), "over": c.get("ink"),
                                       "x": int(round(c["at"][0] * self.fw - sh.shape[1] / 2)), "y": int(round(c["at"][1] * self.fh - sh.shape[0] / 2))}
                continue
            m = c.get("margin", 7)
            pad = int(np.ceil(m * 1.4)) + 4
            shape = cv2.copyMakeBorder(src[..., 3].astype(np.float32) / 255, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
            ink = cv2.copyMakeBorder(src[..., :3], pad, pad, pad, pad, cv2.BORDER_REPLICATE).astype(np.float32)
            d = cv2.distanceTransform((shape < 0.5).astype(np.uint8), cv2.DIST_L2, 5)
            n = noise(shape.shape, 4, zlib.crc32(c["id"].encode()))
            paper = np.clip(m * (1 + 0.9 * n) - d + 0.5, 0, 1)
            paper = np.maximum(paper, shape)
            rgb = ink * shape[..., None] + PAPER * (1 - shape[..., None])
            if c.get("label"):                               # opt-in: the letters printed on a torn strip of paper
                lb = c["label"]
                px, py = lb.get("pad", [40, 24])
                sh = src[..., 3].astype(np.float32) / 255
                tp = 14
                H, W = sh.shape[0] + 2 * py + 2 * tp, sh.shape[1] + 2 * px + 2 * tp
                _, paper = self.torn(W, H, tp, zlib.crc32(c["id"].encode()) + 3)
                col = np.array(lb.get("paper", [228, 236, 238]), np.float32)
                grain = np.random.default_rng(5).normal(0, 2.0, (H, W, 1)).astype(np.float32)
                rgb = np.clip(col + grain - 3 * noise((H, W), 25, 9)[..., None], 0, 255)
                inkc = src[..., :3].astype(np.float32)
                y0, x0 = py + tp, px + tp
                reg = rgb[y0:y0 + sh.shape[0], x0:x0 + sh.shape[1]]
                rgb[y0:y0 + sh.shape[0], x0:x0 + sh.shape[1]] = reg * (1 - sh[..., None]) + inkc * sh[..., None]
                self.cards[c["id"]] = {"rgb": rgb, "a": paper, "x": c["at"][0] * self.fw - W / 2, "y": c["at"][1] * self.fh - H / 2,
                                       "turn": c.get("turn", 0)}
                continue
            H, W = shape.shape
            self.cards[c["id"]] = {"rgb": rgb, "a": paper, "x": c["at"][0] * self.fw - W / 2, "y": c["at"][1] * self.fh - H / 2}

    def draw_card(self, canvas, cid, pose):
        c = self.cards[cid]
        if c.get("plain"):                                   # there on its beat: no landing pose
            if HERE not in sys.path:                         # run with -P, the folder is not on the path
                sys.path.insert(0, HERE)
            from garden import plain_mark
            plain_mark(canvas, c["a"], c["ink"], c["x"], c["y"], c["over"], 1)
            if self.cover is not None:
                self.blend(self.cover, None, c["a"], c["x"], c["y"], np.float32(1))
            return
        rgb, a, x, y = c["rgb"], c["a"], c["x"], c["y"]
        turn = c.get("turn", 0) + (self.r["landing"][pose]["turn"] if pose is not None else 0)
        if turn:
            h, w = a.shape
            M = cv2.getRotationMatrix2D((w / 2, h / 2), turn, 1)
            rgba = cv2.warpAffine(np.dstack([rgb, a]), M, (w, h), flags=cv2.INTER_LINEAR, borderValue=0)
            rgb, a = rgba[..., :3], rgba[..., 3]
        if pose is not None:
            ps = self.r["landing"][pose]
            x, y = x + ps["offset"][0], y + ps["offset"][1]
        self.over(canvas, rgb, a, int(round(x)), int(round(y)), shadow=(3, 4, 3.0, 0.25))

    # -- the plan: what is on screen at each frame
    def plan(self):
        evf = [(e, self.frame_of(e["beat"])) for e in self.events]
        self.evf = evf
        poses = self.r.get("landing", [])
        for e in self.events:
            for k in ("pull", "place", "land"):
                if k in e and e[k] not in self.pieces and e[k] not in self.cards:
                    raise SystemExit("event at beat %g: no piece or card %r" % (e["beat"], e[k]))
        self.states = []
        for i in range(self.N):
            ground, bower, off_parts, view = None, None, set(), None
            stack, landed_at = [], {}
            prev_ground, last_f = None, None
            for e, f in evf:
                if f > i:
                    break
                if f != last_f:
                    prev_ground, last_f = ground, f
                if "ground" in e:
                    ground = e["ground"]
                if "bower" in e:
                    v = e["bower"]
                    bower = prev_ground if v == "relay" else v
                    off_parts = set()
                if "bower_off" in e:
                    off_parts |= set(e["bower_off"])
                if "view" in e:                              # opt-in: the film whole, or a crop of it
                    view = None if e["view"] in (None, "wide") else tuple(e["view"])
                for k, mode in (("pull", "reg"), ("place", "placed"), ("land", "placed")):
                    if k in e:
                        stack = [s for s in stack if s[0] != e[k]] + [(e[k], mode)]
                        if mode == "placed":
                            landed_at[e[k]] = f
                if "off" in e:
                    stack = [s for s in stack if s[0] not in e["off"]]
            items = []
            for pid, mode in stack:
                pose = None
                if mode == "placed" and pid in landed_at:
                    n, acc = i - landed_at[pid], 0
                    for pi, ps in enumerate(poses):
                        if acc <= n < acc + ps["frames"]:
                            pose = pi
                        acc += ps["frames"]
                items.append((pid, mode, pose))
            if bower is not None and len(off_parts) == 3:
                bower = None
            self.states.append((ground, bower, tuple(sorted(off_parts)), tuple(items), view))
        # flash check: hard changes of the whole ground within any second
        cuts = [f for f in range(1, self.N) if self.states[f][0] != self.states[f - 1][0]]
        if self.states[0][0] != self.states[-1][0]:
            cuts.append(0)
        worst = max(sum(1 for c in cuts if 0 <= (c - s) % self.N < self.fps) for s in range(self.N))
        self.flash = (len(cuts), worst)

    def resolve_auto(self):
        """Opt-in "bower": "auto": the Bower is filled with the clip that was the ground just before only if
        that fill stands clearly apart from the ground under its members (the difference of their mean
        lightness, or of their mean colour, in CIELAB, at three moments of the fill), else the hero cut."""
        thr = self.r["bower"].get("contrast", {"dL": 15, "dab": 15})
        m = self.members > 0.5
        def lab(im):
            return cv2.cvtColor(np.clip(cv2.GaussianBlur(im, (0, 0), 6) / 255, 0, 1).astype(np.float32), cv2.COLOR_BGR2Lab)
        # opt-in "dE": also ask that the weakest quarter of the member pixels stands apart from what is under
        # them by dE (CIELAB, blurred), since two means can differ while the fill melts into much of the ground
        self.fill_report = []
        for e, f in self.evf:
            if e.get("bower") != "auto":
                continue
            prev = self.states[f - 1][0] if f > 0 else None
            nxt = min([ff for ee, ff in self.evf if "bower" in ee and ff > f] + [self.N])
            worst, rows = None, []
            for g in (f, (f + nxt) // 2, nxt - 1):
                A = lab(self.registered(prev, g, self.bower_box))
                B = lab(self.registered(self.states[g][0], g, self.bower_box))
                a, b = A[m].mean(0), B[m].mean(0)
                dL, dab = abs(a[0] - b[0]), float(np.hypot(a[1] - b[1], a[2] - b[2]))
                sc = max(dL / thr["dL"], dab / thr["dab"])
                if "dE" in thr:
                    p25 = float(np.percentile(np.linalg.norm(A[m] - B[m], axis=1), 25))
                    rows.append((dL, dab, p25))
                    sc = min(sc, p25 / thr["dE"])
                else:
                    rows.append((dL, dab))
                worst = sc if worst is None else min(worst, sc)
            e["bower"] = prev if worst >= 1 else "hero"
            self.fill_report.append((e["beat"], prev, self.states[f][0], rows, e["bower"]))

    def band_check(self, band=30):
        """Placed pieces (no landing pose) against the Bower's box grown by band px: overlaps in px."""
        x0, y0, x1, y1 = self.bower_box
        x0, y0, x1, y1 = x0 - band, y0 - band, x1 + band, y1 + band
        out = {}
        for pid, P in self.pieces.items():
            if not P["to"]:
                continue
            A = self.piece_pose(pid, "placed", None)
            a = cv2.warpAffine(P["paper"], A, (self.fw, self.fh), flags=cv2.INTER_LINEAR, borderValue=0)
            out[pid] = (int((a[max(0, y0):y1, max(0, x0):x1] > 0.5).sum()), float((a > 0.5).sum()) / (self.fw * self.fh))
        return out

    def draw(self, f):
        ground, bower, off, items, view = self.states[f]
        canvas = self.ground(ground, f)
        if bower == "film":
            self.lay_film(canvas, f, view)
        elif bower is not None:
            self.draw_bower(canvas, bower, set(off), f)
        cards = []
        for pid, mode, pose in items:
            if pid in self.cards:
                cards.append((pid, pose))
            else:
                self.draw_piece(canvas, pid, mode, pose, f)
        for cid, pose in cards:
            self.draw_card(canvas, cid, pose)
        g = self.r.get("grain", 0)
        if g:
            rng = np.random.default_rng(self.seed * 1000 + f)
            n = cv2.GaussianBlur(rng.standard_normal((self.fh, self.fw)).astype(np.float32), (0, 0), 0.7) * g * 2.2
            canvas += n[..., None]
        return np.clip(canvas + 0.5, 0, 255).astype(np.uint8)

# ---------------------------------------------------------------- jobs

def write_credits(G, out):
    """Opt-in: credits.json and caption-credits.txt for a reel (its song, clips, and the Bower's film)."""
    clips = {}
    for cid in G.r["clips"]:
        c = G.clip_spec(cid)
        clips[cid] = {"file": c.get("src", G.r.get("source")), "in": c["in"], "out": c["out"]}
    cr = {"film": G.name, "song": G.r["song"], "song_start_beat": G.k0, "beats": G.nbeats,
          "beats_file": G.r.get("beats_file", "music/beats.json"), "clips": clips}
    if G.film:
        cr["bower_film"] = {"frames": G.film["wide"]["dir"], "snapshot": G.film["wide"]["meta"].get("snapshot")}
    cr.update(G.r.get("credits", {}))
    json.dump(cr, open(os.path.join(out, "credits.json"), "w", encoding="utf8"), indent=2)
    lines = list(G.r.get("caption_lines", [])) + list(G.r.get("credits", {}).get("lines", []))
    open(os.path.join(out, "caption-credits.txt"), "w", encoding="utf8").write("\n".join(lines) + "\n")

def cut_clips(R, source):
    vdir = os.path.join(HERE, R.get("video_dir", "video"))
    os.makedirs(vdir, exist_ok=True)
    for cid, c in R["clips"].items():
        if "same_as" in c:
            continue
        w = int(c.get("width", 608))
        src, pre, sw = source, "", 1920
        if "src" in c:                                       # opt-in: the clip's own file, any size, scaled to 1080 high
            src = os.path.join(HERE, c["src"])
            cap = cv2.VideoCapture(src)
            iw, ih = cap.get(cv2.CAP_PROP_FRAME_WIDTH), cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
            cap.release()
            sw = int(round(iw * SRC_H / ih / 2)) * 2
            pre = "scale=%d:%d:flags=lanczos," % (sw, SRC_H)
        x0 = int(round(c.get("cx", 0.5) * sw - w / 2)) // 2 * 2
        x0 = max(0, min(sw - w, x0))
        dst = os.path.join(vdir, cid + ".mp4")
        dur = c["out"] - c["in"]
        subprocess.run([FF, "-y", "-v", "error", "-ss", "%.3f" % c["in"], "-i", src, "-t", "%.3f" % dur, "-map", "0:v:0", "-an",
                        "-vf", pre + "crop=%d:%d:%d:0" % (w, SRC_H, x0), "-r", "30", "-c:v", "libx264", "-crf", "8", "-preset", "medium",
                        "-g", "15", "-pix_fmt", "yuvj420p", "-color_range", "pc", "-colorspace", "bt709", "-color_primaries", "bt709",
                        "-color_trc", "bt709", dst], check=True)
        print("cut %-8s %7.2f-%7.2f s, window x %d-%d -> %s" % (cid, c["in"], c["out"], x0, x0 + w, os.path.relpath(dst, HERE)))

def look(G, out):
    """For each clip, its registered frames at the moments it is first and last on screen, with a grid."""
    os.makedirs(out, exist_ok=True)
    for cid, c in G.clips.items():
        used = [f for f in range(G.N) if any(cid == s[0] or cid == s[1] or any(G.pieces.get(p, {}).get("clip") == cid for p, _, _ in s[3]) for s in [G.states[f]])]
        if not used:
            continue
        pick = sorted(set([used[0], used[0] + 15, used[0] + 30, used[0] + 45, used[min(len(used) - 1, len(used) // 2)], used[-1]]))
        tiles = []
        for f in pick:
            f = min(f, G.N - 1)
            g = G.ground(cid, f).astype(np.uint8)
            for k in range(1, 10):
                cv2.line(g, (int(k * G.fw / 10), 0), (int(k * G.fw / 10), G.fh), (0, 255, 255), 1)
                cv2.line(g, (0, int(k * G.fh / 10)), (G.fw, int(k * G.fh / 10)), (0, 255, 255), 1)
            x0, y0, x1, y1 = G.bower_box
            cv2.rectangle(g, (x0, y0), (x1, y1), (255, 0, 255), 2)
            tiles.append(label_tile(g, "%s f%d local %d" % (cid, f, c["table"][f]), 300))
        cv2.imwrite(os.path.join(out, "look-%s.jpg" % cid), contact(tiles, 6), [cv2.IMWRITE_JPEG_QUALITY, 85])
    print("restarts:", {k: v["restarts"] for k, v in G.clips.items() if v["restarts"]})

def loop_sound(G, out, sr=44100):
    """The song from the loop's first beat for exactly the picture's length; the last 12 ms crossfade into
    the song just before that beat, so a player's wrap runs on unbroken (garden.py's loop_audio)."""
    import soundfile as sf
    song = os.path.join(HERE, G.r["song"])
    raw = subprocess.run([FF, "-loglevel", "error", "-i", song, "-f", "f32le", "-ac", "2", "-ar", str(sr), "-"],
                         check=True, stdout=subprocess.PIPE).stdout
    y = np.frombuffer(raw, np.float32).reshape(-1, 2)
    L = int(round(G.N / G.fps * sr))
    st = int(round(G.allbeats[G.k0] * sr))
    loop = y[st:st + L].copy()
    h = int(round(0.006 * sr))
    th = np.linspace(0, np.pi / 2, 2 * h, dtype=np.float32)[:, None]
    loop[-2 * h:] = loop[-2 * h:] * np.cos(th) + y[st - 2 * h:st] * np.sin(th)
    assert len(loop) == L
    wav = os.path.join(out, G.name + "-loop.tmp.wav")
    sf.write(wav, loop, sr, subtype="FLOAT")
    wav3 = os.path.join(out, G.name + "-loop3.tmp.wav")
    sf.write(wav3, np.concatenate([loop] * 3), sr, subtype="FLOAT")
    end_beat = G.allbeats[G.k0 + G.nbeats] - G.allbeats[G.k0]
    return wav, wav3, L / sr, end_beat

def main(path, mode):
    t_start = time.time()
    G = Walk(path)
    out = os.path.join(HERE, "out", "reels", G.name)
    fdir = os.path.join(out, "frames")
    os.makedirs(fdir, exist_ok=True)
    if mode == "look":
        look(G, out); G.close(); return
    for fn in os.listdir(fdir):
        os.remove(os.path.join(fdir, fn))
    print("song beat %d at %.3f s; %d beats = %.3f s = %d frames; ground cuts %d, at most %d in any second" % (
        G.k0, G.t0, G.nbeats, G.bt[-1], G.N, *G.flash))
    print("restarts (film frames):", {k: v["restarts"] for k, v in G.clips.items() if v["restarts"]})
    for b, prev, under, rows, got in getattr(G, "fill_report", []):
        print("  bower at beat %g: fill %s over %s: dL/dab[/p25 dE] %s -> %s" % (b, prev, under, " ".join("/".join("%.0f" % v for v in r) for r in rows), got))
    if G.r.get("band_check"):
        bc = G.band_check()
        print("  pieces: px inside the band round the Bower, and share of the frame:",
              {k: "%d px, %.3f" % v for k, v in bc.items()}, "total %.3f" % sum(v[1] for v in bc.values()))
    covered = {}
    cover_f = set(G.frame_of(b) for b in G.r.get("cover_beats", []))
    beat_f = {G.frame_of(b): b for b in range(1, G.nbeats + 1)}
    pb = G.r.get("peak_beat", 21)
    peak = set(range(G.frame_of(pb), G.frame_of(pb + 1))) if pb + 1 <= G.nbeats else set()
    join = set(range(G.N - 6, G.N)) | set(range(6))
    poster_f = G.frame_of(G.r.get("poster_beat", 24.5))
    half_f = {G.frame_of(b / 2): b / 2 for b in range(2, 2 * G.nbeats + 1)} if G.r.get("contact_half") else {}
    thumbs, joins, halves = {}, {}, {}
    def keep(f, img):
        if f in half_f:
            halves[half_f[f]] = img
        if f in beat_f:
            thumbs[beat_f[f]] = img
            cv2.imwrite(os.path.join(fdir, "b%04.1f.jpg" % beat_f[f]), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
        if f in peak:
            cv2.imwrite(os.path.join(fdir, "peak-f%03d.jpg" % f), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
        if f in join:
            joins[f] = img
        if f == poster_f:
            cv2.imwrite(os.path.join(out, "poster.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 95])
    def sheets():
        tb = [label_tile(thumbs[b], "beat %d" % b, 270) for b in sorted(thumbs)]
        cv2.imwrite(os.path.join(out, "contact-beats.jpg"), contact(tb, 8), [cv2.IMWRITE_JPEG_QUALITY, 90])
        if halves:
            th = [label_tile(halves[b], "%g" % b, 220) for b in sorted(halves)]
            cv2.imwrite(os.path.join(out, "contact.jpg"), contact(th, 8), [cv2.IMWRITE_JPEG_QUALITY, 88])
        if joins:
            order = [f for f in range(G.N - 6, G.N)] + list(range(6))
            tj = [label_tile(joins[f], "frame %d" % f, 300) for f in order if f in joins]
            cv2.imwrite(os.path.join(out, "contact-join.jpg"), contact(tj, 6), [cv2.IMWRITE_JPEG_QUALITY, 90])
    try:
        if mode == "keys":
            for f in sorted(set(beat_f) | join | {poster_f} | set(half_f) | set(sorted(peak)[:3])):
                G.cover = np.zeros((G.fh, G.fw), np.float32) if f in cover_f else None
                keep(f, G.draw(f))
                if G.cover is not None:
                    covered[f] = 1 - float(G.cover.mean())
            G.cover = None
            if covered:
                print("ground visible (share of frame) at beats:", {beat_f.get(f, f): round(v, 2) for f, v in sorted(covered.items())})
            sheets()
            return
        E = G.r.get("encode")                                # opt-in: a lighter delivered file, made from a fine master
        q = ["-crf", "12"] if E else ["-crf", "15"]
        enc = ["-c:v", "libx264"] + q + ["-preset", "slow", "-vf",
               "scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p",
               "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
               "-r", str(G.fps), "-movflags", "+faststart"]
        silent = os.path.join(out, G.name + ("-master.tmp.mp4" if E else "-silent.mp4"))
        proc = subprocess.Popen([FF, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "%dx%d" % (G.fw, G.fh),
                                 "-r", str(G.fps), "-i", "-"] + enc + [silent], stdin=subprocess.PIPE)
        for f in range(G.N):
            G.cover = np.zeros((G.fh, G.fw), np.float32) if f in cover_f else None
            img = G.draw(f)
            if G.cover is not None:
                covered[f] = 1 - float(G.cover.mean())
            keep(f, img)
            proc.stdin.write(img.tobytes())
            if f % 60 == 0:
                print("  frame %d / %d, %.0f s" % (f, G.N, time.time() - t_start), flush=True)
        proc.stdin.close(); proc.wait()
        G.cover = None
        if covered:
            print("ground visible (share of frame) at beats:", {beat_f.get(f, f): round(v, 2) for f, v in sorted(covered.items())})
        sheets()
        master = silent
        def venc(spec):
            return ["-c:v", "libx264", "-crf", str(spec["crf"]), "-maxrate", spec["maxrate"], "-bufsize", spec["bufsize"],
                    "-preset", "slow", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
                    "-color_trc", "bt709", "-color_range", "tv"]
        if E:
            silent = os.path.join(out, G.name + "-silent.mp4")
            subprocess.run([FF, "-y", "-loglevel", "error", "-i", master] + venc(E) + ["-movflags", "+faststart", silent], check=True)
        wav, wav3, dur, beats_dur = loop_sound(G, out)
        lst = os.path.join(out, G.name + "-x3.tmp.txt")
        aac = ["-c:a", "aac", "-b:a", "192k"]
        try:
            subprocess.run([FF, "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy"] + aac +
                           ["-t", "%.4f" % dur, "-movflags", "+faststart", os.path.join(out, G.name + ".mp4")], check=True)
            with open(lst, "w") as fh:
                fh.write("".join("file '%s'\n" % (master if E else silent).replace("\\", "/") for _ in range(3)))
            v3 = venc(G.r["encode_x3"]) if E else ["-c:v", "copy"]
            subprocess.run([FF, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav3, "-map", "0:v", "-map", "1:a"]
                           + v3 + aac + ["-t", "%.4f" % (3 * dur), "-movflags", "+faststart", os.path.join(out, G.name + "-x3.mp4")], check=True)
        finally:
            for p in (wav, wav3, lst) + ((master,) if E else ()):
                if os.path.exists(p):
                    os.remove(p)
        print("sound: song beats %d-%d, %.4f s (beats span %.4f s); the tail crossfades 12 ms into the song just before beat %d" % (
            G.k0, G.k0 + G.nbeats, dur, beats_dur, G.k0))
        if G.r.get("caption_lines") or G.r.get("credits"):
            write_credits(G, out)
    finally:
        G.close()
        print("time %.0f s" % (time.time() - t_start))
    print(out)

if __name__ == "__main__":
    a = sys.argv[1:]
    if "--cut" in a:
        i = a.index("--cut")
        cut_clips(load(a[0]), a[i + 1] if len(a) > i + 1 else None)
    else:
        main(a[0], "look" if "--look" in a else "keys" if "--keys" in a else "film")
