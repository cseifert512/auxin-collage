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

Opt-in, for a reel that changes softly (none of these is in the-garden or the-garden-hold):
  {"beat": 15, "ground": "paper", "bower": "hero", "mix": 0.5}
      # mix: the change this event makes arrives over that many beats, eased (smoothstep), instead of on
      # one frame: the frame drawn without the event and the frame drawn with it, blended. A "land" with
      # a mix fades in without the landing poses. Mixes may not overlap one another or the close.
  {"beat": 16, "bower": "film", "mix": 1}
      # the Bower drawn from a frame sequence registered to out/<building>.png (same pixel grid), the
      # whole frame placed with the hero's transform, in place of the cut-out:
  "film": {"frames": "out/growth/stand-in", "start": 17, "beats": 8, "feather": 0.04},
      # frames/0000.png ... and meta.json ({"frames": n, "background": "white" or "alpha"}). White:
      # laid over the paper by multiply (white leaves it untouched); alpha: laid over. Frame 0 is held
      # until start, the frames are spread over beats, the last is held after. feather: the frame's
      # edges fade to nothing over that share of its height, so no rectangle shows
      # "frames_close": a second folder of the same film drawn larger (meta.json "scale", e.g. 2), used
      # for close-ups so they stay sharp
      # "holds": [[1, 80], [2, 85], ...]: instead of a timeline, each listed film frame shown from its beat
      # until the next (hard cuts on the beat; frames may be any, e.g. one per season)
      # "outline": {"margin": 6, "soft": 1.0, "close": 5, "threshold": 0.4}: in the wide view, a paper margin
      # (frame px) round the film frame's whole shape, as the cut-outs have, with their shadow; recomputed per
      # film frame, softened (soft, frame px), small gaps closed first (close, frame px)
  {"beat": 19, "view": [0.454, 0.594, 0.15]},
      # the film seen as a crop: centre and width in shares of the film frame, filling the reel's width
      # (a hard cut; the film keeps playing); "wide" goes back to the whole Bower in its place
  "grounds": {"soft": {"photo": "Taraxacum", "focus": [0.96, 0.75], "scale": 3.0, "gain": 0.8}},
      # gain: the photograph darkened (below 1) or lightened evenly
  "cards": [{"id": "bower", ..., "margin": 0, "fill": [240, 236, 226]}],
      # fill as RGB: one flat colour; margin 0: no paper round the shape
  "close": {"beat": 27, "beats": 2},
      # from that beat to the end, the whole frame dissolves (eased) into the loop's first frame
  "mix_light": "linear",                # blend dissolves in linear light (default) or "srgb"
  "song_cut": [[64, 88], [92, 96]],     # the song's beats to play, in order (they must add up to beats);
                                        # the frames follow these beats; joins crossfade over 12 ms
  "loop_audio": true                    # the sound's tail crossfades into the song just before its start,
                                        # so the loop's own wrap is continuous; -x3.mp4 is then the loop
                                        # three times over, picture and sound, as a player loops it
  "loop_audio": "after"                 # for a stretch whose start sounds like what follows its end (rather
                                        # than its end like what comes before its start): the head
                                        # crossfades from the song just after the end into the start, so
                                        # the wrap plays as the song's own run past the end
  "beats_file": "beats/walden-palladian.json"
                                        # the song's beats from this file (same layout as music/beats.json:
                                        # {"<song file name>": {"beats": [...], ...}}) instead of music/beats.json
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
        self.beats_file = r.get("beats_file", os.path.join("music", "beats.json"))   # opt-in: the recipe's own beats
        bt = load(os.path.join(HERE, self.beats_file))[os.path.basename(r["song"])]["beats"]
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
        self.cut = r.get("song_cut")
        if self.cut:
            if self.cut[0][0] != self.k0 or sum(e - s for s, e in self.cut) != self.nbeats:
                raise SystemExit("song_cut must start at song_start_beat and add up to %d beats" % self.nbeats)
            if max(e for s, e in self.cut) >= len(bt):
                raise SystemExit("song_cut runs past the song's last beat")
        self.setup_bower()
        self.setup_still()
        self.setup_cards()
        self.setup_film()

    # -- time: one pass of the loop over beats k .. k + nbeats of the song
    def beat_times(self, p=0):
        if self.cut:                                         # the song's beats in the cut's order, from 0
            out, t = [0.0], 0.0
            for s, e in self.cut:
                for j in range(s, e):
                    t += self.allbeats[j + 1] - self.allbeats[j]
                    out.append(t)
            return out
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

    # -- the Bower as a film: a frame sequence on the building render's pixel grid
    def film_set(self, rel, feather):
        """One folder of film frames: its files, count, background, scale against out/<building>.png and edge fade."""
        d = os.path.join(HERE, rel)
        meta = load(os.path.join(d, "meta.json"))
        n = int(meta["frames"] if isinstance(meta.get("frames"), int) else meta["frame_count"])
        bg = meta.get("background", "white").split()[0]      # "alpha (transparent; ...)" reads as alpha
        if bg not in ("white", "alpha"):
            raise SystemExit("film %s: background %r is neither white nor alpha" % (rel, bg))
        files = [os.path.join(d, "frames", "%04d.png" % i) for i in range(n)]
        missing = [p for p in files if not os.path.exists(p)]
        if missing:
            raise SystemExit("film %s: %d of its %d frames are missing, first %s" % (rel, len(missing), n, missing[0]))
        sc = float(meta.get("scale", 1))
        ren = cv2.imread(os.path.join(HERE, "out", self.bname + ".png"), cv2.IMREAD_UNCHANGED)
        first = cv2.imread(files[0], cv2.IMREAD_UNCHANGED)
        h, w = first.shape[:2]
        if (h, w) != (int(round(ren.shape[0] * sc)), int(round(ren.shape[1] * sc))):
            raise SystemExit("film %s: frames are %dx%d, out/%s.png at scale %g is %dx%d" % (rel, w, h, self.bname, sc, ren.shape[1] * sc, ren.shape[0] * sc))
        # the edges fade out over feather of the frame's height (smoothstep), so no rectangle shows
        fe = max(1.0, feather * h)
        ex = np.clip(np.minimum(np.arange(w) + 0.5, w - 0.5 - np.arange(w)) / fe, 0, 1)
        ey = np.clip(np.minimum(np.arange(h) + 0.5, h - 0.5 - np.arange(h)) / fe, 0, 1)
        m = np.minimum(ey[:, None], ex[None, :]).astype(np.float32)
        return {"files": files, "n": n, "bg": bg, "scale": sc, "size": (w, h), "edge": m * m * (3 - 2 * m), "dir": rel, "meta": meta}

    def setup_film(self):
        f = self.r.get("film")
        self.film = None
        if not f:
            return
        wide = self.film_set(f["frames"], f.get("feather", 0.04))
        close = self.film_set(f["frames_close"], f.get("feather", 0.04)) if f.get("frames_close") else wide
        if close["n"] != wide["n"]:
            raise SystemExit("film: %s has %d frames, %s has %d" % (wide["dir"], wide["n"], close["dir"], close["n"]))
        n = wide["n"]
        holds = f.get("holds")                                # opt-in: [[beat, film frame], ...], each held from its beat
        if holds:
            if any(b1 <= b0 for (b0, _), (b1, _) in zip(holds, holds[1:])) or any(not 0 <= v < n for _, v in holds):
                raise SystemExit("film holds: beats must rise, frames must lie in 0..%d" % (n - 1))
            pins = [[holds[0][0], 0], [holds[-1][0] + 1, n - 1]]   # unused: holds decide every frame
        else:
            pins = f.get("timeline") or [[f["start"], 0], [f["start"] + f["beats"], n - 1]]
        if any(b1 <= b0 or v1 < v0 for (b0, v0), (b1, v1) in zip(pins, pins[1:])) or pins[0][1] != 0 or pins[-1][1] != n - 1:
            raise SystemExit("film timeline: beats must rise, frames must not fall, from frame 0 to frame %d" % (n - 1))
        self.film = {"wide": wide, "close": close, "n": n, "pins": pins, "steps": f.get("steps", []), "holds": holds,
                     "step_mix": f.get("step_mix", 6), "dir": wide["dir"], "meta": wide["meta"], "outline": f.get("outline")}
        if close is not wide:
            self.film["close_dir"] = close["dir"]

    def film_frame(self, bt, i):
        """Which film frame shows on reel frame i: an index, or (a, b, w) across a listed step, where the
        two real neighbouring frames cross-dissolve over step_mix reel frames (w of b, eased)."""
        f = self.film
        if f.get("holds"):                                   # opt-in: a chosen frame held from each listed beat, cut on it
            cur = f["holds"][0][1]
            for b, v in f["holds"]:
                if round(self.at_beat(bt, b) * self.fps) <= i:
                    cur = v
            return int(cur)
        fx = [round(self.at_beat(bt, b) * self.fps) for b, _ in f["pins"]]
        fv = [v for _, v in f["pins"]]
        p = float(np.interp(i, fx, fv))
        M = f["step_mix"]
        for st in f["steps"]:
            c = float(np.interp(st - 0.5, fv, fx))            # the reel frame where the step falls
            if abs(i - c) < M / 2:
                u = (i - c) / M + 0.5
                return (st - 1, st, round(u * u * (3 - 2 * u), 3))
        return int(min(f["n"] - 1, max(0, round(p))))

    def film_transform(self, view):
        """(frame set, scale, x offset, y offset): film frame px to master px. No view: the hero's own
        transform; a view (cx, cy, w in shares of the film frame): that crop filling the frame's width."""
        if view is None:
            s = self.film["wide"]
            q = self.k / s["scale"]
            return s, q, self.box_ox, self.box_oy
        s = self.film["close"]
        fw, fh = s["size"]
        cx, cy, w = view
        q = self.W / (w * fw)
        return s, q, self.W / 2 - q * cx * fw, self.H / 2 - q * cy * fh

    def lay_film(self, canvas, idx, view=None):
        s, q, tx, ty = self.film_transform(view)
        fw, fh = s["size"]
        # only the part of the film frame that lands on the canvas, with a margin for the filter
        x0 = max(0, int(np.floor(-tx / q)) - 4); y0 = max(0, int(np.floor(-ty / q)) - 4)
        x1 = min(fw, int(np.ceil((self.W - tx) / q)) + 4); y1 = min(fh, int(np.ceil((self.H - ty) / q)) + 4)
        edge = s["edge"][y0:y1, x0:x1]
        if isinstance(idx, tuple):                           # across a step: the two real frames mixed
            ia, ib, w = idx
            A_ = cv2.imread(s["files"][ia], cv2.IMREAD_UNCHANGED)[y0:y1, x0:x1].astype(np.float32)
            B_ = cv2.imread(s["files"][ib], cv2.IMREAD_UNCHANGED)[y0:y1, x0:x1].astype(np.float32)
            if A_.shape[2] == 4:                             # premultiplied, so a leaf in one frame only fades
                for X in (A_, B_):
                    X[..., :3] *= X[..., 3:4] / 255
                im = A_ * (1 - w) + B_ * w
                im[..., :3] /= np.maximum(im[..., 3:4], 1e-3) / 255
                im = np.clip(im, 0, 255)
            else:
                im = A_ * (1 - w) + B_ * w
            del A_, B_
        else:
            im = cv2.imread(s["files"][idx], cv2.IMREAD_UNCHANGED)[y0:y1, x0:x1]
        A = np.array([[q, 0, tx + q * x0], [0, q, ty + q * y0]])
        flag = cv2.INTER_CUBIC if q > 1 else cv2.INTER_LINEAR
        if s["bg"] == "white":
            if im.ndim == 3 and im.shape[2] == 4:
                a = im[..., 3:4].astype(np.float32) / 255
                im = im[..., :3].astype(np.float32) * a + 255 * (1 - a)
            mul = 1 - (1 - im[..., :3].astype(np.float32) / 255) * edge[..., None]
            mul = cv2.warpAffine(mul, A, (self.W, self.H), flags=flag, borderMode=cv2.BORDER_CONSTANT, borderValue=(1, 1, 1))
            canvas *= np.clip(mul, 0, 1)
        else:
            if im.ndim == 2 or im.shape[2] != 4:
                raise SystemExit("film %s: background alpha but frame %d has no alpha" % (s["dir"], idx))
            a = im[..., 3].astype(np.float32) / 255 * edge
            pm = np.dstack([im[..., :3].astype(np.float32) * a[..., None], a])   # premultiplied, so no fringe
            del im
            pm = cv2.warpAffine(pm, A, (self.W, self.H), flags=flag, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
            if self.film.get("outline") and view is None:
                self.film_outline(canvas, pm[..., 3])
            a = np.clip(pm[..., 3:4], 0, 1)
            canvas *= 1 - a
            canvas += np.clip(pm[..., :3], 0, 255)

    def film_outline(self, canvas, alpha):
        """Opt-in ("outline" in the film, wide view only): a paper margin round the whole shape of the film
        frame (timber and plants), as the plant cut-outs have, with their soft shadow; recomputed per film
        frame, its uneven scissor edge fixed in place so it does not boil."""
        o = self.film["outline"]
        F = self.F
        m = o.get("margin", 6) * F                           # frame px -> master px
        if not hasattr(self, "_outline_noise"):
            rng = np.random.default_rng(o.get("seed", 7))
            n = cv2.GaussianBlur(rng.standard_normal((self.H, self.W)).astype(np.float32), (0, 0), 4 * F)
            self._outline_noise = n / (np.abs(n).max() + 1e-6)
        # the shape: the film's alpha, softened first so single stems and leaves do not each get a ribbon
        sh = alpha
        if o.get("close", 0):                                # small gaps between members filled, frame px
            k = int(round(o["close"] * F)) | 1
            sh = cv2.morphologyEx(sh, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        d = cv2.distanceTransform((sh < o.get("threshold", 0.3)).astype(np.uint8), cv2.DIST_L2, 5)
        paper = np.clip(m * (1 + 0.3 * self._outline_noise) - d + 0.5, 0, 1)
        if o.get("soft", 1.0):
            paper = cv2.GaussianBlur(paper, (0, 0), o.get("soft", 1.0) * F)
        if o.get("shadow", True):                            # as compose.over draws the cut-outs' shadow
            s = cv2.GaussianBlur(paper, (0, 0), 5) * 0.22
            M = np.float32([[1, 0, 5], [0, 1, 7]])
            s = cv2.warpAffine(s, M, (self.W, self.H))[..., None]
            canvas *= 1 - s
            canvas += np.array([60, 55, 50], np.float32) * s
        p = paper[..., None]
        canvas *= 1 - p
        canvas += np.array(o.get("paper", [241, 244, 245]), np.float32) * p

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
        if "gain" in g:                                      # opt-in: the photograph darkened (or lightened) evenly
            out = np.clip(out.astype(np.float32) * g["gain"], 0, 255).astype(np.uint8)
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
            paper = np.clip(m * (1 + 0.3 * n) - d + 0.5, 0, 1) if m > 0 else shape   # margin 0: the shape alone
            H, W = shape.shape
            x, y = c["at"][0] * self.W - W / 2, c["at"][1] * self.H - H / 2
            fill = c.get("fill", "ink")
            if isinstance(fill, list):                           # opt-in: one flat colour, RGB
                ink = np.empty_like(ink); ink[:] = np.array(fill[::-1], np.float32)
            elif fill != "ink":                                  # the ground's own pixels where the card lies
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
        """For each frame of one pass (beat times bt, from 0), the key of its drawing; and the events.
        A key is (ground, bower, placed, landing, cyc), or ("mix", key, key, w) for a frame of a dissolve."""
        evs = sorted(self.r["events"], key=lambda e: e["beat"])
        nframes = round(bt[self.nbeats] * self.fps)
        frames = [round(self.at_beat(bt, e["beat"]) * self.fps) for e in evs]
        for e in evs:
            if "land" in e and e["land"] not in self.plants and e["land"] not in self.still:
                raise SystemExit("event at beat %g: nothing called %r to land" % (e["beat"], e["land"]))
        keys = self.states(evs, frames, nframes, bt)
        windows = []                                         # each dissolve: (first frame, end frame, key before, key after)
        for j, (e, f) in enumerate(zip(evs, frames)):
            if "mix" in e:
                f1 = round(self.at_beat(bt, e["beat"] + e["mix"]) * self.fps)
                before = self.states(evs[:j] + evs[j + 1:], frames[:j] + frames[j + 1:], nframes, bt)
                windows.append((f, min(f1, nframes), before, keys))
        c = self.r.get("close")
        if c:
            f = round(self.at_beat(bt, c["beat"]) * self.fps)
            windows.append((f, nframes, keys, [keys[0]] * nframes))
        windows.sort(key=lambda w: w[0])
        for a, b in zip(windows, windows[1:]):
            if b[0] < a[1]:
                raise SystemExit("two dissolves overlap, at frames %d and %d" % (a[0], b[0]))
        out = list(keys)
        for f0, f1, A, B in windows:
            n = f1 - f0
            for i in range(f0, f1):
                u = (i - f0 + 0.5) / n                       # sampled mid-frame: never all before, never all after
                w = round(u * u * (3 - 2 * u), 4)
                out[i] = ("mix", A[i], B[i], w) if A[i] != B[i] else B[i]
        return out, list(zip(evs, frames))

    def states(self, evs, frames, nframes, bt):
        """The key of each frame's drawing for these events, every change on its own frame."""
        order = [p["id"] for p in self.r.get("plants", [])] + list(self.still)
        poses = self.r.get("landing", [])
        keys = []
        for i in range(nframes):
            ground, bower, placed, last_land = "paper", "hero", [], None
            view = None
            prev_ground, last_f = "paper", None
            for e, f in zip(evs, frames):
                if f > i:
                    break
                if f != last_f:                              # the ground showing just before this beat
                    prev_ground, last_f = ground, f
                if "view" in e:                              # the film seen whole, or a crop of it
                    view = None if e["view"] in (None, "wide") else tuple(e["view"])
                if "ground" in e:
                    ground = e["ground"]
                if "bower" in e:
                    v = e["bower"]
                    if v == "hero":
                        bower = "hero"
                    elif v == "film":
                        if not self.film:
                            raise SystemExit("event at beat %g: bower film, but the recipe has no film" % e["beat"])
                        bower = "film"
                    else:
                        src = prev_ground if v == "relay" else v
                        bower = "hero" if src == "paper" else ("cut", src)
                if "land" in e:
                    if e["land"] not in placed:
                        placed.append(e["land"])
                    if "mix" not in e:                       # a mixed landing fades in, without the poses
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
            if bower == "film":
                bower = ("film", self.film_frame(bt, i), view)
            keys.append((ground, bower, tuple(sorted(placed, key=order.index)), landing, cyc))
        return keys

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
        if bower[0] == "film":
            self.lay_film(canvas, bower[1], bower[2])
        else:
            over(canvas, self.bower(bower), self.bx, self.by)
        for i, pid in enumerate(placed):
            if layer[pid] != "back":
                self.put(canvas, pid, landing, cyc, i)
        np.clip(canvas, 0, 255, out=canvas)
        return cv2.resize(canvas.astype(np.uint8), (self.fw, self.fh), interpolation=cv2.INTER_AREA)

_S2L = ((np.arange(256) / 255.0) ** 1.0)
_S2L = np.where(_S2L <= 0.04045, _S2L / 12.92, ((_S2L + 0.055) / 1.055) ** 2.4).astype(np.float32)
_L2S = np.linspace(0, 1, 4096)
_L2S = np.clip(255 * np.where(_L2S <= 0.0031308, _L2S * 12.92, 1.055 * _L2S ** (1 / 2.4) - 0.055) + 0.5, 0, 255).astype(np.uint8)

def blend(a, b, w, light="linear"):
    """Two finished uint8 frames mixed, w of b: in linear light (sRGB decoded and encoded again) or as sRGB."""
    if light == "srgb":
        return np.clip(a.astype(np.float32) * (1 - w) + b.astype(np.float32) * w + 0.5, 0, 255).astype(np.uint8)
    m = _S2L[a] * (1 - w) + _S2L[b] * w
    return _L2S[np.clip(m * 4095 + 0.5, 0, 4095).astype(np.int32)]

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
    cache, film_cache = {}, {}
    used = set()                                             # every drawing shown, film ones too, for the credits
    light = G.r.get("mix_light", "linear")
    def get(k):
        if k[0] == "mix":                                    # a frame of a dissolve: made each time, not kept
            return blend(get(k[1]), get(k[2]), k[3], light)
        used.add(k)
        if k[1][0] == "film":                                # film frames mostly show once: keep only the last few
            if k not in film_cache:
                if len(film_cache) >= 4:
                    film_cache.pop(next(iter(film_cache)))
                film_cache[k] = G.draw(k)
            return film_cache[k]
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
            if ff == f and "land" in e and "mix" in e:
                named.setdefault(keys[f], "%s-land-%s-mixing" % (beat_name(b), e["land"]))
            elif ff == f and "land" in e:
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
    if "poster_beat" in G.r:
        lush = keys[min(nframes - 1, round(G.at_beat(bt, G.r["poster_beat"]) * G.fps))]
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
    if G.cut or G.r.get("loop_audio"):
        loop_films(G, ff, song, silent, out, nframes)
        credits(G, out, used)
        report(G, cache, worst, nframes, t_start)
        print(out)
        return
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
    credits(G, out, used)
    report(G, cache, worst, nframes, t_start)
    print(out)

def loop_films(G, ff, song, silent, out, nframes, sr=44100):
    """The sound for a reel with a song_cut or loop_audio, made here sample by sample: the cut's pieces of
    the song joined by 12 ms equal-power crossfades; with loop_audio, the last 12 ms crossfade into the
    song just before the loop's first beat, so when a player wraps the loop the sound runs on unbroken.
    Then <name>.mp4, and <name>-x3.mp4: the loop three times over, picture and sound, as a player loops it."""
    import soundfile as sf
    raw = subprocess.run([ff, "-loglevel", "error", "-i", song, "-f", "f32le", "-ac", "2", "-ar", str(sr), "-"],
                         check=True, stdout=subprocess.PIPE).stdout
    y = np.frombuffer(raw, np.float32).reshape(-1, 2)
    cut = G.cut or [[G.k0, G.k0 + G.nbeats]]
    L = int(round(nframes / G.fps * sr))                   # exactly the picture's length
    sp = lambda b: int(round(G.allbeats[b] * sr))
    pieces = [[sp(s), sp(e)] for s, e in cut]
    pieces[-1][1] += L - sum(e - s for s, e in pieces)      # the frame-rounding remainder, a few ms at most
    h = int(round(0.006 * sr))
    th = np.linspace(0, np.pi / 2, 2 * h, dtype=np.float32)[:, None]
    fo, fi = np.cos(th), np.sin(th)
    parts, joins = [], []
    for j, (s, e) in enumerate(pieces):
        a = y[s:e].copy()
        if j > 0:                                            # crossfade across the join, centred on it
            ps = pieces[j - 1][1]
            a[:h] = y[ps:ps + h] * fo[h:] + y[s:s + h] * fi[h:]
            parts[-1][-h:] = y[ps - h:ps] * fo[:h] + y[s - h:s] * fi[:h]
            joins.append(sum(len(p) for p in parts) / sr)
        parts.append(a)
    loop = np.concatenate(parts)
    st = pieces[0][0]
    if G.r.get("loop_audio") == "after":                     # opt-in: the head comes in from the song just past the end
        en = pieces[-1][1]
        loop[:2 * h] = y[en:en + 2 * h] * fo + loop[:2 * h] * fi
    elif G.r.get("loop_audio"):
        loop[-2 * h:] = loop[-2 * h:] * fo + y[st - 2 * h:st] * fi
    else:
        loop[:h] *= np.linspace(0, 1, h, dtype=np.float32)[:, None]
        loop[-h:] *= np.linspace(1, 0, h, dtype=np.float32)[:, None]
    assert len(loop) == L
    wav = os.path.join(out, G.name + "-loop.tmp.wav")
    wav3 = os.path.join(out, G.name + "-loop3.tmp.wav")
    lst = os.path.join(out, G.name + "-x3.tmp.txt")
    sf.write(wav, loop, sr, subtype="FLOAT")
    sf.write(wav3, np.concatenate([loop] * 3), sr, subtype="FLOAT")
    dur = L / sr
    aac = ["-c:a", "aac", "-b:a", "192k"]
    try:
        subprocess.run([ff, "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy"] + aac +
                       ["-t", "%.4f" % dur, "-movflags", "+faststart", os.path.join(out, G.name + ".mp4")], check=True)
        open(lst, "w").write("".join("file '%s'\n" % silent.replace("\\", "/") for _ in range(3)))
        subprocess.run([ff, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav3, "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy"] + aac + ["-t", "%.4f" % (3 * dur), "-movflags", "+faststart", os.path.join(out, G.name + "-x3.mp4")], check=True)
    finally:
        for p in (wav, wav3, lst):
            if os.path.exists(p):
                os.remove(p)
    print("sound: song beats %s; joins inside the loop at %s s; %s" % (
        " + ".join("%d-%d" % (s, e) for s, e in cut), ", ".join("%.3f" % j for j in joins) or "none",
        "the head crossfades 12 ms in from the song just after the end, so the wrap runs on" if G.r.get("loop_audio") == "after"
        else "the tail crossfades 12 ms into the song just before beat %d, so the wrap runs on" % cut[0][0] if G.r.get("loop_audio")
        else "6 ms fades at each end"))
    print("x3: the loop three times over, %.3f s" % (3 * dur))

def credits(G, out, cache):
    """cache: the key of every drawing shown."""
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
    if G.film:
        cr["bower_film"] = {"frames": G.film["dir"], "meta": G.film["meta"]}
    if G.cut:
        cr["song_cut"] = G.cut
    if "beats_file" in G.r:                                  # opt-in, so credits for existing recipes are unchanged
        cr["beats_file"] = G.r["beats_file"]
    write_credits(out, cr)
    if G.r.get("caption_lines"):                             # opt-in: the caption's opening lines in the recipe's words
        p = os.path.join(out, "caption-credits.txt")
        rest = open(p, encoding="utf8").read().splitlines()[2:]
        open(p, "w", encoding="utf8").write("\n".join(list(G.r["caption_lines"]) + rest) + "\n")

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
