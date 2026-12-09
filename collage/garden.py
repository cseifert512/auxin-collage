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
                                        # (with loop_audio or song_cut the song needs only one pass of beats)

Opt-in, pictures from anywhere under photos/ (the-stipple, the-street):
  "grounds": {"new": {"photo": "bower-site/works/new-bower.jpg", "crop": [0.12, 0, 0.88, 0.56]}}
      # photo: as before a part of a file name at the top of photos/commons/ (when several match: the one with the
      # name as written, case kept, then the photographs only); when nothing matches there, or it names a path, any
      # jpg, png or webp under photos/ (commons sub-folders, bower-site/works/, ...) whose path ends with it or
      # whose file name contains it. focus: if left out, a library.json entry's focus for a picture found that way
      # ("focus": "library" asks for it on any picture). crop: [x0, y0, x1, y1] shares of the picture used, e.g. to
      # keep out the glowing feet of four of Bower's visualisations
  "grounds": {"g": {..., "fit": "width", "width": 1.0, "at": [0.5, 0.2]}}
      # a print on the paper instead of full-bleed: the picture at that share of the frame width, its middle at at;
      # paper round it (in stipple its dots grow from its own bottom edge)
  "pieces": [{"id": "scrap", "photo": "...", "crop": [x0, y0, x1, y1], "at": [0.3, 0.6], "width": 0.3, "turn": 4,
              "tear": 7, "fringe": 4, "layer": "front"}]
      # a torn piece of any picture (torn edge wandering tear frame px, with the white core of torn paper fringe
      # px wide); lands and clears by its id like a plant
  Credits: the caption's header is "Collage of real photographs; nothing generated." only while every picture is a
  photograph (and the Bower is the clad cut-out or its film); otherwise it says what is in it, from each picture's
  sidecar (kind, or the first word of its credit: "Plate: ...", "Print: ..."): photographs, printed plates, prints,
  renders of Bower's building models, and for any picture marked generated: true "Bower's visualisations", without
  the "nothing AI-generated" claim, and a line "Visualisations: Bower".

Opt-in, other figures in the six-bay Bower's place, one at a time (the-street):
  "figures": {"clt": {"image": "out/buildings/clt-block/clt-block-portrait.png",
                      "bare": "out/buildings/clt-block/clt-block-portrait-bare.png",
                      "width": 0.96, "centre": [0.5, 0.5], "margin": 6}}
      # any RGBA cut-out; bare an optional twin of the same size; width a share of the frame width taken by its inked
      # box (or "height", a share of the frame height); centre where that box's middle goes. Cut from paper with a
      # margin (frame px; 0 for none), small gaps closed ("close", frame px, 3) and holes filled ("holes": "fill" or
      # "keep"), so windows and lattices are backed by paper; each variant cut round its own shape ("paper_shape":
      # "union" for one paper for both)
  "figures": {"m150": {"plate": {"passes": "out/passes/meadow", "frame": 150, "bare": 0}, "width": 0.94, ...}}
      # in place of image: styles.stipple_source of a frame of the studio's passes (timber as graphite line work on
      # white, plants in their own colour), the plate the website's stipple field is tuned for; for a figure in dots
      # "plate": {..., "timber": [shade, gain]}: the timber's graphite darker (shade added on the timber, lines times gain)
      # "headroom": 0.3: in dots, its growth measured as if it were that much taller, so its top is not left a spray
      # "view": [cx, cy, w]: a close-up of the figure's picture (shares of it), filling the frame's width
  "figure": {...}                       # one figure for the whole reel, id "figure", in place of the Bower from the start
  {"beat": 1, "figure": "clt", "bower": "bare"}
      # figure: which figure stands from this beat ("bower" for the six-bay Bower again); then "bower" means, for it:
      # "hero" or "planted" (as it is), "bare" (its bare twin), "relay" (its shape filled with the ground showing just
      # before this beat, of the variant showing), a ground key (filled with that ground), "none" (no figure)
  {"beat": 5, "bower": "planted", "mix": 0.5}       # bare to planted, eased over half a beat
  {"beat": 1, "bower": "none"}          # also for the six-bay Bower: no figure at all

Opt-in, stipple (the-stipple): the website's stipple field (styles.py) drawn frame by frame, its dots made once per
picture. Everything in dots lies on the paper and keeps its slow wobble while it stays.
  {"beat": 1, "ground": "new", "stipple": 0.5}      # the ground arrives as dots growing up from the bottom edge
                                                    # over that many beats (0: all at once), and stays in dots
  {"beat": 2, "ground": "growing", "stipple": 0.5, "stack": true}   # the stippled grounds before it stay
  {"beat": 11, "figure": "bower6", "bower": "hero", "stipple": 1}   # the figure (any state) arrives in dots
  {"beat": 13, "land": "bower", "stipple": 0.5}     # a card (the wordmark) arrives in dots
  {"beat": 4, "ground": "walk", "stipple": 0, "lead": 0.5}
      # lead: the arrival grows in the half-beat before its beat, rising OVER what is in dots already (their dots go
      # where its front passes, none left on paper between), and is whole on its beat; then what was there is gone
      # (with "stack": true it stays, hidden only where the new picture lies). On a ground, figure or card. An
      # arrival on beat 1 with a lead grows over the end of the loop, so the wrap is a rising front too.
      # "from" on it: how far grown it starts (default 0)
  {"beat": 15.5, "thin": 1.5, "what": ["ground", "figure", "cards"]}
      # what is in dots thins away from the top down over that many beats (progress run backwards), then is gone
      # (what: default all three)
  "stipple": {"ground": {"paintBoost": 1.5}, "figure": {...}, "card": {...}}
      # options for styles.stipple_dots by kind (a ground's own "stipple": {...} wins); grounds default to
      # paintBoost 1.5 and paintDepth 0.95, as styles.py's photograph test, figures and cards to the website's tuning
  "strip": {"beat": 4, "frames": 16}   # contact-arrival.jpg: those frames from that beat, one by one
  "stipple_time": 0.0                   # seconds added to the wobble's clock
  "stipple_from": 0.3                   # an arrival starts that far grown (the website starts at 0), so the frame on
                                        # the beat already shows the new picture's lower part; "from" on an event wins
  "encode": {"crf": 21, "maxrate": "13M", "bufsize": "26M"}, "encode_x3": {"crf": 23, "maxrate": "8.5M", "bufsize": "17M"}
      # opt-in delivery bitrates, as moving.py's (the-making's figures); encode_x3 needs loop_audio or song_cut
      # (the x3 film is then re-encoded rather than copied). Without them: crf 14, as before

Opt-in, a film from a style folder: "film": {"frames": "out/styles/pen", ...} works as any film once the folder has
its meta.json; while a style is still being made (frames/ but no meta.json yet) the frames made so far are used, each
missing frame shown as the nearest made, with a note. A meta.json with "partial": [...] (key frames only) works the
same way, at the meta's scale.

Opt-in, several films of one camera, switched by event:
  "films": {"pen": {"frames": "out/styles/pen", "frames_close": "out/styles/pen-2x"}, ...}
      # folders registered to the film's own (same frame count, same grid); "film" stays the default
  {"beat": 3, "style": "pen"}           # from this beat the film's frame is drawn from that folder ("film" for the
                                        # recipe's own film); with "holds" any single frame of any folder can be held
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

# -- any picture under photos/ (opt-in: used only where photo_file finds nothing at the top of photos/commons/)
PHOTOS = os.path.join(HERE, "photos")
PICTURE_EXT = (".jpg", ".jpeg", ".png", ".webp")
_pictures, _library = None, None

def all_pictures():
    """Every picture under photos/ (commons and its sub-folders, bower-site/works, ...), relative paths with /."""
    global _pictures
    if _pictures is None:
        _pictures = []
        for root, dirs, files in os.walk(PHOTOS):
            dirs.sort()
            for f in sorted(files):
                if f.lower().endswith(PICTURE_EXT):
                    _pictures.append(os.path.relpath(os.path.join(root, f), PHOTOS).replace("\\", "/"))
    return _pictures

def library_entries():
    """Entries of every library.json under photos/, by the picture's path relative to photos/: any dict in it with a
    "file" (or "path") naming a picture, relative to that library's folder."""
    global _library
    if _library is None:
        _library = {}
        for root, dirs, files in os.walk(PHOTOS):
            if "library.json" not in files:
                continue
            try:
                lib = load(os.path.join(root, "library.json"))
            except Exception:
                continue
            base = os.path.relpath(root, PHOTOS).replace("\\", "/")
            def walk(x):
                if isinstance(x, dict):
                    f = x.get("file") or x.get("path")
                    if isinstance(f, str) and f.lower().endswith(PICTURE_EXT):
                        rel = os.path.normpath(os.path.join(base, f)).replace("\\", "/")
                        _library.setdefault(rel, x)
                    for v in x.values():
                        walk(v)
                elif isinstance(x, list):
                    for v in x:
                        walk(v)
            walk(lib)
    return _library

def picture_file(part):
    """(path, found_by_new_rule) for a recipe's picture name. The old rule first (the one .jpg at the top of
    photos/commons/ whose name contains part), so existing recipes resolve exactly as before; when that finds
    nothing, or part names a path ("bower-site/works/new-bower.jpg", "commons/paintings/x"), any jpg, png or webp
    under photos/ whose path relative to photos/ ends with part, or whose file name contains it."""
    if "/" not in part:
        hits = [f for f in os.listdir(COMMONS) if f.lower().endswith(".jpg") and part.lower() in f.lower()]
        if len(hits) > 1:                                    # the picture library landing beside the photographs: the
            exact = [f for f in hits if part in f]           # name as written (case kept), then photographs only
            if len(exact) != 1:
                exact = [f for f in (exact or hits) if picture_kind(picture_meta(os.path.join(COMMONS, f))) == "photograph"]
            if len(exact) == 1:
                hits = exact
        if len(hits) == 1:
            return os.path.join(COMMONS, hits[0]), False
        if len(hits) > 1:
            raise SystemExit("picture %r: %d files match in photos/commons/" % (part, len(hits)))
    p = part.lower()
    exact = [r for r in all_pictures() if r.lower() == p or r.lower().endswith("/" + p)]
    hits = exact or [r for r in all_pictures() if p in r.lower().rsplit("/", 1)[-1] or ("/" in p and p in r.lower())]
    if len(hits) != 1:
        raise SystemExit("picture %r: %d files match under photos/%s" % (part, len(hits), (": " + ", ".join(hits[:6])) if hits else ""))
    return os.path.join(PHOTOS, hits[0]), True

def picture_meta(path):
    """What is known of a picture: its sidecar (same name, .json) over its library.json entry."""
    rel = os.path.relpath(path, PHOTOS).replace("\\", "/")
    meta = dict(library_entries().get(rel, {}))
    side = os.path.splitext(path)[0] + ".json"
    if os.path.exists(side):
        try:
            meta.update(load(side))
        except Exception:
            pass
    return meta

ARTWORK_WORDS = ("painting", "print", "drawing", "engraving", "etching", "woodcut", "lithograph", "illustration",
                 "watercolour", "watercolor", "mezzotint", "aquatint", "cyanotype", "plate")
KIND_PLURAL = {"plate": "printed plates", "print": "prints", "cyanotype": "cyanotypes", "painting": "paintings",
               "drawing": "drawings", "engraving": "engravings", "etching": "etchings", "woodcut": "woodcuts",
               "lithograph": "lithographs", "illustration": "illustrations", "watercolour": "watercolours",
               "watercolor": "watercolours", "mezzotint": "mezzotints", "aquatint": "aquatints"}

def picture_kind(meta):
    """"generated", an artwork word (plate, print, painting, cyanotype, ...) or "photograph", from a picture's sidecar
    or library entry: its kind/medium fields, else the first word of its credit ("Photo: ...", "Plate: ...")."""
    if meta.get("generated"):
        return "generated"
    words = " ".join(str(meta.get(k, "")) for k in ("kind", "medium", "type", "family", "technique")).lower()
    for w in ARTWORK_WORDS:
        if w in words:
            return w
    lead = str(meta.get("credit", "")).split(":", 1)[0].strip().lower() if ":" in str(meta.get("credit", "")) else ""
    if lead and lead not in ("photo", "photograph", "photos", "visualisation") and len(lead) < 24:
        return lead
    return "photograph"

def read_rgba(path):
    """Any picture as BGRA uint8 (opaque if it has no alpha); paths with non-ASCII characters too."""
    im = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_UNCHANGED)
    if im is None:
        raise SystemExit("cannot read %s" % path)
    if im.ndim == 2:
        im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGRA)
    elif im.shape[2] == 3:
        im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
    if im.dtype != np.uint8:
        im = (im / 257).astype(np.uint8)
    return im

def ease_out(u):
    u = min(1.0, max(0.0, u))
    return 1 - (1 - u) ** 3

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
        if r.get("loop_audio") or r.get("song_cut"):         # the x3 film is the loop itself three times: one pass is enough
            if self.k0 + self.nbeats >= len(bt):
                raise SystemExit("the song has %d beats; the loop from beat %d needs %d" % (len(bt), self.k0, self.k0 + self.nbeats + 1))
        elif self.k0 + 3 * self.nbeats >= len(bt):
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
        self.setup_figures()                                 # opt-in: other central figures
        self.setup_pieces()                                  # opt-in: torn pieces of any picture
        self.dots = {}                                       # stipple dots, computed once per picture
        self.stip = self.r.get("stipple", {})                # opt-in: stipple options by kind (ground, figure, card)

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
        if not os.path.exists(os.path.join(d, "meta.json")) and os.path.isdir(os.path.join(d, "frames")):
            # a style folder still being made (out/styles/<style>/ before its meta.json is written): the frames there
            # so far, each missing frame stood in for by the nearest one made; RGBA, on the render's grid
            have = sorted(int(f[:4]) for f in os.listdir(os.path.join(d, "frames")) if f[:4].isdigit() and f.endswith(".png"))
            if not have:
                raise SystemExit("film %s: no frames yet" % rel)
            n = max(151, have[-1] + 1)
            near = [min(have, key=lambda h: (abs(h - i), h)) for i in range(n)]
            files = [os.path.join(d, "frames", "%04d.png" % j) for j in near]
            print("film %s: no meta.json yet; %d of %d frames made (%s), each missing one shown as the nearest made"
                  % (rel, len(have), n, ", ".join(str(h) for h in have[:8]) + (" ..." if len(have) > 8 else "")))
            meta = {"frames": n, "background": "alpha", "partial": have}
            bg = "alpha"
        else:
            meta = load(os.path.join(d, "meta.json"))
            n = int(meta["frames"] if isinstance(meta.get("frames"), int) else meta["frame_count"])
            bg = meta.get("background", "white").split()[0]      # "alpha (transparent; ...)" reads as alpha
            if bg not in ("white", "alpha"):
                raise SystemExit("film %s: background %r is neither white nor alpha" % (rel, bg))
            files = [os.path.join(d, "frames", "%04d.png" % i) for i in range(n)]
            if meta.get("partial"):                           # key frames only, as listed: each other frame stood in for by
                have = sorted(int(h) for h in meta["partial"])   # the nearest one made; the meta's scale kept
                files = [os.path.join(d, "frames", "%04d.png" % min(have, key=lambda h: (abs(h - i), h))) for i in range(n)]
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
        self.film["styles"] = {}                              # opt-in: other folders registered to the same camera
        for name, g in self.r.get("films", {}).items():
            w_ = self.film_set(g["frames"], g.get("feather", f.get("feather", 0.04)))
            c_ = self.film_set(g["frames_close"], g.get("feather", f.get("feather", 0.04))) if g.get("frames_close") else w_
            if w_["n"] != n or c_["n"] != n:
                raise SystemExit("films %s: %d and %d frames, the film has %d" % (name, w_["n"], c_["n"], n))
            self.film["styles"][name] = {"wide": w_, "close": c_}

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

    def film_transform(self, view, style=None):
        """(frame set, scale, x offset, y offset): film frame px to master px. No view: the hero's own
        transform; a view (cx, cy, w in shares of the film frame): that crop filling the frame's width."""
        sets = self.film["styles"][style] if style else self.film
        if view is None:
            s = sets["wide"]
            q = self.k / s["scale"]
            return s, q, self.box_ox, self.box_oy
        s = sets["close"]
        fw, fh = s["size"]
        cx, cy, w = view
        q = self.W / (w * fw)
        return s, q, self.W / 2 - q * cx * fw, self.H / 2 - q * cy * fh

    def lay_film(self, canvas, idx, view=None, style=None):
        s, q, tx, ty = self.film_transform(view, style)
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
        path, new_rule = picture_file(g["photo"])
        im = imread_any(path)
        if im is None:                                       # opt-in sources only: png or webp with alpha, etc.
            im = read_rgba(path)[..., :3]
        crop = g.get("crop")                                 # opt-in: [x0, y0, x1, y1] shares, e.g. above a picture's feet
        if crop:
            ih, iw = im.shape[:2]
            im = im[int(round(crop[1] * ih)):int(round(crop[3] * ih)), int(round(crop[0] * iw)):int(round(crop[2] * iw))]
        h, w = im.shape[:2]
        W, H = self.W, self.H
        if g.get("fit") == "width":                          # opt-in: a print on the paper, not full-bleed
            S = g.get("width", 1.0) * W / w
            bw, bh = int(round(w * S)), int(round(h * S))
            ax, ay = g.get("at", [0.5, 0.5])
            x0, y0 = int(round(ax * W - bw / 2)), int(round(ay * H - bh / 2))
            pic = cv2.resize(im, (bw, bh), interpolation=cv2.INTER_AREA if S < 1 else cv2.INTER_CUBIC)
            if "gain" in g:
                pic = np.clip(pic.astype(np.float32) * g["gain"], 0, 255).astype(np.uint8)
            out = np.clip(self.paper, 0, 255).astype(np.uint8)
            X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0 + bw), min(H, y0 + bh)
            out[Y0:Y1, X0:X1] = pic[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
            self.grounds[key] = out
            self.ground_info[key] = {"photo": os.path.relpath(path, HERE).replace("\\", "/"), "frame_px_per_photo_px": S / self.F,
                                     "band": [X0, Y0, X1, Y1], "size": [w, h], "focus_used": [0.5, 0.5]}
            if crop:
                self.ground_info[key]["crop"] = crop
            return out
        th = np.radians(g.get("turn", 0.0))
        c, s = abs(np.cos(th)), abs(np.sin(th))
        S = max((W * c + H * s) / w, (W * s + H * c) / h) * g.get("scale", 1.0)
        ex, ey = (W * c + H * s) / (2 * S), (W * s + H * c) / (2 * S)    # half the frame's reach, photo px
        focus = g.get("focus")
        if focus is None or focus == "library":              # a library.json entry's focus, for pictures found the new way
            lib = picture_meta(path).get("focus") if (new_rule or focus == "library") else None
            focus = lib or [0.5, 0.5]
            if crop and lib:                                 # the library's focus is in shares of the whole picture
                focus = [(lib[0] - crop[0]) / (crop[2] - crop[0]), (lib[1] - crop[1]) / (crop[3] - crop[1])]
        fx, fy = focus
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
        if crop:
            self.ground_info[key]["crop"] = crop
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
        self.cards, self.plain = set(), {}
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
            if not c.get("paper") and (fill == "ink" or isinstance(fill, list)):   # a turn is not kept: the name stands upright
                # the default: the flat mark itself, crisp, no paper, edge or shadow (the cut-out only with "paper": true);
                # its colour and any soft shade behind it are chosen from the picture under it when it is drawn
                rgba = np.dstack([np.clip(ink * shape[..., None] + np.array((241, 244, 245), np.float32) * (1 - shape[..., None]), 0, 255),
                                  shape * 255]).astype(np.uint8)   # what a card in dots is made from, as before
                self.plain[c["id"]] = {"a": shape, "ink": ink, "x": int(round(x)), "y": int(round(y)), "over": c.get("ink", fill if isinstance(fill, list) else None)}
            elif c.get("turn"):
                rgba, x, y = turned(rgba, c["turn"], x, y)
            self.still[c["id"]] = (rgba, x, y, c.get("layer", "front"))
            self.cards.add(c["id"])

    # -- other figures (opt-in): any RGBA cut-out in the six-bay Bower's place, one at a time
    def setup_figures(self):
        spec = dict(self.r.get("figures", {}))
        self.fig0 = None
        if "figure" in self.r:                               # one figure for the whole reel, in place of the Bower
            spec["figure"] = self.r["figure"]
            self.fig0 = "figure"
        self.fig_spec, self.figs, self.fig_cache = spec, {}, {}
        if "bower" in spec:
            raise SystemExit("figures: the id \"bower\" is kept for the six-bay Bower")

    def fig(self, fid):
        """A figure built once: its variants (planted, bare) as RGBA on a paper cut-out at master scale, where it
        goes, and each variant's own shape (for filling with a ground)."""
        if fid in self.figs:
            return self.figs[fid]
        f = self.fig_spec[fid]
        if "plate" in f:                                     # opt-in: the website's kind of plate, made from the studio's passes
            pl = self.plate(f["plate"]["passes"], f["plate"]["frame"], f["plate"].get("timber"))
            bare = self.plate(f["plate"]["passes"], f["plate"]["bare"], f["plate"].get("timber")) if "bare" in f["plate"] else None
        else:
            pl = read_rgba(os.path.join(HERE, f["image"]))
            bare = read_rgba(os.path.join(HERE, f["bare"])) if f.get("bare") else None
        if bare is not None and bare.shape != pl.shape:
            raise SystemExit("figure %s: %s and %s differ in size" % (fid, f["image"], f["bare"]))
        u = pl[..., 3] if bare is None else np.maximum(pl[..., 3], bare[..., 3])
        ys, xs = np.nonzero(u > 8)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        k = (f["height"] * self.H / (y1 - y0)) if "height" in f else f.get("width", 0.9) * self.W / (x1 - x0)
        cx, cy = f.get("centre", [0.5, 0.5])
        ox, oy = cx * self.W - k * (x0 + x1) / 2, cy * self.H - k * (y0 + y1) / 2
        m = f.get("margin", 6) * self.F                      # the paper margin, master px
        pad = int(np.ceil(m * 1.4)) + 6
        X, Y = ox + k * x0 - pad, oy + k * y0 - pad
        bx, by = int(np.floor(X)), int(np.floor(Y))
        w, h = int(np.ceil((x1 - x0) * k)) + 2 * pad + 2, int(np.ceil((y1 - y0) * k)) + 2 * pad + 2
        if "view" in f:                                      # opt-in: a close-up, [cx, cy, w] in shares of the picture, filling
            vx, vy, vw = f["view"]                           # the frame's width, its middle at the frame's middle
            ih, iw = pl.shape[:2]
            k = self.W / (vw * iw)
            ox, oy = self.W / 2 - k * vx * iw, self.H / 2 - k * vy * ih
            bx, by, w, h = 0, 0, self.W, self.H
        A = np.array([[k, 0, ox - bx], [0, k, oy - by]])
        flag = cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA if k < 0.5 else cv2.INTER_LINEAR
        def place(im):
            a = im[..., 3:4].astype(np.float32) / 255
            pm = np.dstack([im[..., :3].astype(np.float32) * a, a[..., 0] * 255])   # premultiplied, so no fringe
            if k < 1:                                        # reduce first, so nothing aliases, then place
                pr = cv2.resize(pm, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
                rx, ry = pr.shape[1] / pm.shape[1], pr.shape[0] / pm.shape[0]
                A2 = np.array([[k / rx, 0, ox - bx], [0, k / ry, oy - by]])
                pm = cv2.warpAffine(pr, A2, (w, h), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
            else:
                pm = cv2.warpAffine(pm, A, (w, h), flags=flag, borderValue=(0, 0, 0, 0))
            al = np.clip(pm[..., 3] / 255, 0, 1)
            rgb = pm[..., :3] / np.maximum(al, 1e-3)[..., None]
            return np.clip(rgb, 0, 255), al
        variants = {"planted": place(pl)}
        if bare is not None:
            variants["bare"] = place(bare)
        rng = np.random.default_rng(zlib.crc32(fid.encode()))
        n = cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), 4 * self.F)
        n /= np.abs(n).max() + 1e-6                          # one scissor wobble for every variant, so the edge does not jump
        def paper_of(shape):
            """The paper: the shape (small gaps closed, holes filled, so windows and lattices are backed by paper),
            grown by the margin, its edge a little uneven, as scissors leave it."""
            sh = (shape > f.get("threshold", 0.35)).astype(np.uint8)
            if f.get("close", 3):
                kk = int(round(f.get("close", 3) * self.F)) | 1
                sh = cv2.morphologyEx(sh, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kk, kk)))
            if f.get("holes", "fill") == "fill":
                ff = np.pad(sh, 1).copy()
                mask = np.zeros((ff.shape[0] + 2, ff.shape[1] + 2), np.uint8)
                cv2.floodFill(ff, mask, (0, 0), 2)
                sh = (ff[1:-1, 1:-1] != 2).astype(np.uint8)
            d = cv2.distanceTransform((1 - sh).astype(np.uint8), cv2.DIST_L2, 5)
            pa = np.clip(m * (1 + 0.3 * n) - d + 0.5, 0, 1) if m > 0 else np.maximum(sh.astype(np.float32), shape)
            return cv2.GaussianBlur(pa, (0, 0), 0.6 * self.F)
        if f.get("paper_shape") == "union":                  # one paper for both variants
            u = paper_of(np.maximum.reduce([a for _, a in variants.values()]))
            papers = {v: u for v in variants}
        else:                                                # each variant cut round its own shape
            papers = {v: paper_of(a) for v, (_, a) in variants.items()}
        white = np.array(f.get("paper", [241, 244, 245]), np.float32)
        out = {"x": bx, "y": by, "size": (w, h), "k": k, "rgba": {}, "members": {}}
        for v, (rgb, al) in variants.items():
            col = rgb * al[..., None] + white * (1 - al[..., None])
            out["rgba"][v] = np.dstack([np.clip(col, 0, 255), np.maximum(papers[v], al) * 255]).astype(np.uint8)
            out["members"][v] = al
        self.figs[fid] = out
        return out

    @staticmethod
    def plate(passes, frame, timber=None):
        """styles.stipple_source of one frame of a passes folder (the timber as graphite line work on white, the plants
        in their own colour: what the website's stipple field is tuned for), as BGRA with the beauty frame's alpha."""
        import styles
        d = os.path.join(HERE, passes)
        meta = styles.load_passes(d)
        fr = styles.Frame(d, "%04d.png" % frame, meta["legend"])
        fr.camera = meta.get("camera")
        rgb = styles.stipple_source(fr)
        if timber:                                           # opt-in: [shade, gain] the timber darker, so its dots stand off the paper
            shade, gain = timber
            wood = ((fr.wood | fr.mask('band')).astype(np.float32) * fr.alpha)[..., None]
            plant = ((fr.leafy | fr.bloom | fr.mask('stem')).astype(np.float32) * fr.alpha)[..., None]
            dark = np.clip((1 - rgb) * gain + wood * shade, 0, 1)
            rgb = rgb * plant + (1 - dark) * (1 - plant)
        return np.dstack([np.clip(rgb[..., ::-1] * 255 + 0.5, 0, 255), np.clip(fr.alpha * 255 + 0.5, 0, 255)]).astype(np.uint8)

    def fig_rgba(self, state):
        """(rgba, x, y) of a figure state: ("fig", id, variant) as it is, or ("fig", id, variant, ground) with its
        shape filled with that ground's pixels exactly where it lies."""
        F = self.fig(state[1])
        rgba = F["rgba"][state[2]]
        if len(state) == 3:
            return rgba, F["x"], F["y"]
        if state in self.fig_cache:
            return self.fig_cache[state], F["x"], F["y"]
        g = self.ground(state[3])
        h, w = rgba.shape[:2]
        H, W = g.shape[:2]
        bx, by = F["x"], F["y"]
        out = rgba.copy()
        x0, y0, x1, y1 = max(0, bx), max(0, by), min(W, bx + w), min(H, by + h)
        m = F["members"][state[2]][y0 - by:y1 - by, x0 - bx:x1 - bx, None]
        reg = out[y0 - by:y1 - by, x0 - bx:x1 - bx, :3].astype(np.float32)
        out[y0 - by:y1 - by, x0 - bx:x1 - bx, :3] = np.clip(reg * (1 - m) + g[y0:y1, x0:x1].astype(np.float32) * m, 0, 255).astype(np.uint8)
        if len(self.fig_cache) > 3:
            self.fig_cache.pop(next(iter(self.fig_cache)))
        self.fig_cache[state] = out
        return out, bx, by

    # -- torn pieces (opt-in): a piece of any picture, torn from it, landing like a plant
    def setup_pieces(self):
        self.pieces = {}
        for pc in self.r.get("pieces", []):
            path, _ = picture_file(pc["photo"])
            im = read_rgba(path)[..., :3]
            ih, iw = im.shape[:2]
            c = pc.get("crop", [0, 0, 1, 1])
            px0, py0, px1, py1 = int(c[0] * iw), int(c[1] * ih), int(c[2] * iw), int(c[3] * ih)
            w = int(round(pc.get("width", 0.3) * self.W)); s = w / (px1 - px0); h = int(round((py1 - py0) * s))
            amp = pc.get("tear", 7) * self.F                 # how far the torn edge wanders, master px
            fringe = pc.get("fringe", 4) * self.F            # the white core torn paper shows
            pad = int(amp + fringe) + 8
            # the picture a little beyond the crop where it has more, so the tear can wander outwards
            ex = int(np.ceil(pad / s))
            X0, Y0, X1, Y1 = max(0, px0 - ex), max(0, py0 - ex), min(iw, px1 + ex), min(ih, py1 + ex)
            A = np.array([[s, 0, (X0 - px0) * s + pad], [0, s, (Y0 - py0) * s + pad]])
            src = im[Y0:Y1, X0:X1]
            if s < 1:                                        # reduce first, so nothing aliases
                pre = cv2.resize(src, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
                A[0, 0], A[1, 1] = s * src.shape[1] / pre.shape[1], s * src.shape[0] / pre.shape[0]
                src = pre
            pic = cv2.warpAffine(src, A, (w + 2 * pad, h + 2 * pad), flags=cv2.INTER_CUBIC if s > 1 else cv2.INTER_LINEAR,
                                 borderMode=cv2.BORDER_REFLECT).astype(np.float32)
            yy, xx = np.mgrid[0:h + 2 * pad, 0:w + 2 * pad].astype(np.float32)
            sd = np.minimum.reduce([xx - pad, w + pad - xx, yy - pad, h + pad - yy])   # inside the rectangle: positive
            rng = np.random.default_rng(zlib.crc32(pc["id"].encode()))
            def noise(sig):
                n = cv2.GaussianBlur(rng.standard_normal(sd.shape).astype(np.float32), (0, 0), sig)
                return n / (np.abs(n).max() + 1e-6)
            coarse, fine, core = noise(9 * self.F), noise(1.2 * self.F), noise(5 * self.F)
            edge = amp * (0.5 + 0.5 * coarse) + 0.25 * amp * fine
            inner = np.clip(sd - edge + 0.5, 0, 1)
            outer = np.clip(sd - edge + fringe * (0.6 + 0.4 * core) + 0.5, 0, 1)
            rgb = pic * inner[..., None] + np.array([238, 242, 244], np.float32) * (1 - inner[..., None])
            rgba = np.dstack([np.clip(rgb, 0, 255), outer * 255]).astype(np.uint8)
            x, y = pc["at"][0] * self.W - rgba.shape[1] / 2, pc["at"][1] * self.H - rgba.shape[0] / 2
            if pc.get("turn"):
                rgba, x, y = turned(rgba, pc["turn"], x, y)
            self.still[pc["id"]] = (rgba, x, y, pc.get("layer", "front"))
            meta = picture_meta(path)
            self.pieces[pc["id"]] = {"picture": os.path.relpath(path, HERE).replace("\\", "/"), "crop": c,
                                     "credit": meta.get("credit", ""), "licence": meta.get("licence", ""), "kind": picture_kind(meta)}

    # -- stipple (opt-in): grounds, figures and cards redrawn as the website's dots
    def stipple_dots(self, src):
        """The dots of one picture at master scale, once. src: ("ground", key), a figure or Bower state, or
        ("card", id)."""
        if src in self.dots:
            return self.dots[src]
        import styles
        canvas = np.zeros((self.H, self.W, 4), np.uint8)
        off = (0, 0)
        if src[0] == "ground":
            g = self.ground(src[1])
            band = self.ground_info[src[1]].get("band")
            if band:                                         # a print on the paper: its dots grow from its own bottom edge
                X0, Y0, X1, Y1 = band
                canvas = np.dstack([g[Y0:Y1, X0:X1], np.full((Y1 - Y0, X1 - X0), 255, np.uint8)])
                off = (X0, Y0)
            else:
                canvas[..., :3] = g; canvas[..., 3] = 255
            opt = {"paintBoost": 1.5, "paintDepth": 0.95, **self.stip.get("ground", {}), **self.r["grounds"][src[1]].get("stipple", {})}
        elif src[0] == "card":
            rgba, x, y, _ = self.still[src[1]]
            self.paste(canvas, rgba, x, y)
            opt = {**self.stip.get("card", {})}
        else:
            rgba, x, y = self.figure_rgba(src)
            self.paste(canvas, rgba, x, y)
            fid = src[1] if src[0] == "fig" else "bower"
            opt = {**self.stip.get("figure", {}), **(self.fig_spec.get(fid, {}).get("stipple", {}) if src[0] == "fig" else {})}
        opt = {k: (tuple(v) if isinstance(v, list) else v) for k, v in opt.items()}
        scale = styles.REEL_SCALE * self.F * self.fw / 1080.0
        if src[0] != "ground":                               # a figure or card grows from its own feet, not the frame's foot
            rows = np.nonzero((canvas[..., 3] > 8).any(1))[0]
            if len(rows):
                head = self.fig_spec.get(src[1], {}).get("headroom", 0) if src[0] == "fig" else 0
                y0, y1 = max(0, rows[0] - 8 - int(head * (rows[-1] - rows[0]))), min(canvas.shape[0], rows[-1] + 9)
                canvas, off = canvas[y0:y1], (0, y0)
        d = styles.stipple_dots(canvas[..., [2, 1, 0, 3]], scale=scale, **opt)
        d["offset"] = off
        self.dots[src] = d
        return d

    @staticmethod
    def paste(canvas, rgba, x, y):
        x, y = int(round(x)), int(round(y))
        h, w = rgba.shape[:2]
        H, W = canvas.shape[:2]
        x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
        if x0 < x1 and y0 < y1:
            canvas[y0:y1, x0:x1] = rgba[y0 - y:y1 - y, x0 - x:x1 - x]

    def lay_stipple(self, canvas, src, p, t, masks=()):
        import styles
        d = self.stipple_dots(src)
        if masks:                                            # dots hidden under another picture, or under its rising front
            ox, oy = d.get("offset", (0, 0))
            X, Y = d["x"] + ox, d["y"] + oy
            keep = np.ones(len(X), bool)
            for kind, other, *pp in masks:
                o = self.stipple_dots(other)
                qx, qy = o.get("offset", (0, 0))
                if kind == "region":
                    keep &= ~((X >= qx) & (X < qx + o["W"]) & (Y >= qy) & (Y < qy + o["H"]))
                    continue
                pi, oo = pp[0], o["opt"]
                hb = 1 - (Y - qy) / o["H"]
                nz = styles._fbm(((X - qx) / o["W"]) * oo["noiseScale"], np.full_like(X, t * 0.045 + 3.7)) - 0.5
                soft = oo["edgeSoftness"]
                fr = (-0.12 + (1 + 0.15 * soft + 0.12) * pi) + nz * oo["noiseAmp"] * (1 - 0.55 * pi)
                gone = hb < fr - 0.1                         # gone a little behind the new front (below its picture too)
                if kind == "within":
                    gone &= (X >= qx) & (X < qx + o["W"]) & (Y >= qy) & (Y < qy + o["H"])
                keep &= ~gone
            d = dict(d, **{k: d[k][keep] for k in ("x", "y", "col", "size", "seed", "thr")})
        st = styles.stipple_draw(d, p, t)
        x0, y0 = d.get("offset", (0, 0))
        h, w = st.shape[:2]
        a = st[..., 3:4]
        reg = canvas[y0:y0 + h, x0:x0 + w]
        reg *= 1 - a
        reg += st[..., 2::-1] * 255 * a

    def figure_rgba(self, state):
        """(rgba, x, y) of any figure state: the Bower's ("hero", ("cut", ground)) or another figure's."""
        if state[0] == "fig":
            return self.fig_rgba(state)
        return self.bower(state), self.bx, self.by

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
        nb = lambda f, beats: max(0, round(self.at_beat(bt, min(self.nbeats + 1, f + beats)) * self.fps) - round(self.at_beat(bt, f) * self.fps))
        leads = []                                           # opt-in: arrivals that lead their beat, (first frame, end, event, wraps)
        for e, f in zip(evs, frames):
            if "lead" in e and "stipple" in e:
                b0 = e["beat"] - e["lead"]
                if b0 >= 1:
                    leads.append((round(self.at_beat(bt, b0) * self.fps), f, e, False))
                else:                                        # in the loop's first beat: it grows over the loop's end
                    leads.append((round(self.at_beat(bt, self.nbeats + b0) * self.fps), nframes, e, True))
        for i in range(nframes):
            ground, bower, placed, last_land = "paper", "hero", [], None
            view, style = None, None
            prev_ground, last_f = "paper", None
            fig, variant = self.fig0, "planted"              # opt-in: another figure in the Bower's place
            stg, stf, stc = [], None, {}                     # opt-in: stippled grounds (stacked), figure, cards
            for e, f in zip(evs, frames):
                if f > i:
                    break
                if f != last_f:                              # the ground showing just before this beat
                    prev_ground, last_f = ground, f
                if "style" in e:                             # opt-in: the film drawn from another of the recipe's "films"
                    style = None if e["style"] in (None, "film") else e["style"]
                    if style and style not in self.r.get("films", {}):
                        raise SystemExit("event at beat %g: no film called %r in the recipe's films" % (e["beat"], style))
                if "view" in e:                              # the film seen whole, or a crop of it
                    view = None if e["view"] in (None, "wide") else tuple(e["view"])
                if "figure" in e:                            # opt-in: the central figure changes (one at a time)
                    v = e["figure"]
                    if v != "bower" and v not in self.fig_spec:
                        raise SystemExit("event at beat %g: no figure called %r" % (e["beat"], v))
                    fig, variant = (None if v == "bower" else v), "planted"
                    if not ("bower" in e and "stipple" in e):
                        stf = None
                if "ground" in e:
                    ground = e["ground"]
                    if "stipple" in e and ground != "paper":  # opt-in: it arrives as dots, growing from the bottom
                        st = {"src": ("ground", ground), "f": f, "n": nb(e["beat"], e["stipple"]), "thin": None, "from": e.get("from", self.r.get("stipple_from", 0.0)), "hide": ()}
                        if "lead" in e:                      # it has grown in the beats before: whole on its beat
                            st["n"] = 0
                            if e.get("stack"):               # what was there stays, hidden where this one lies
                                for x in stg + [stf] + list(stc.values()):
                                    if x is not None:
                                        x["hide"] = x["hide"] + (st["src"],)
                            else:                            # everything in dots before it is gone
                                if stf is not None:
                                    bower = ("none",)
                                stf, stc = None, {}
                        stg = (stg if e.get("stack") else []) + [st]   # stack: the ones before stay
                    else:
                        stg = []
                if "bower" in e:
                    v = e["bower"]
                    if fig is not None:                      # another figure: as it is, bare, filled, or hidden
                        if v in ("hero", "planted"):
                            variant, bower = "planted", ("fig", fig, "planted")
                        elif v == "bare":
                            if "bare" not in self.fig_spec[fig]:
                                raise SystemExit("event at beat %g: figure %s has no bare twin" % (e["beat"], fig))
                            variant, bower = "bare", ("fig", fig, "bare")
                        elif v == "none":
                            bower = ("none",)
                        elif v == "film":
                            raise SystemExit("event at beat %g: a film belongs to the six-bay Bower, not figure %s" % (e["beat"], fig))
                        else:
                            src = prev_ground if v == "relay" else v
                            bower = ("fig", fig, variant) if src == "paper" else ("fig", fig, variant, src)
                    elif v == "hero":
                        bower = "hero"
                    elif v == "none":                        # opt-in: no figure at all
                        bower = ("none",)
                    elif v == "film":
                        if not self.film:
                            raise SystemExit("event at beat %g: bower film, but the recipe has no film" % e["beat"])
                        bower = "film"
                    else:
                        src = prev_ground if v == "relay" else v
                        bower = "hero" if src == "paper" else ("cut", src)
                    stf = None
                    if "stipple" in e and bower not in (("none",), "film"):
                        stf = {"src": bower, "f": f, "n": nb(e["beat"], e["stipple"]), "thin": None, "from": e.get("from", self.r.get("stipple_from", 0.0)), "hide": ()}
                        if "lead" in e:                      # grown in the beats before: whole on its beat
                            stf["n"] = 0
                            if e.get("stack"):
                                for x in stg + list(stc.values()):
                                    x["hide"] = x["hide"] + (stf["src"],)
                            else:
                                stg, stc = [], {}
                                ground = "paper"
                elif "figure" in e and fig is not None:
                    bower = ("fig", fig, "planted")
                elif "figure" in e:
                    bower = "hero"
                if "land" in e:
                    if e["land"] in self.cards and "stipple" in e:   # opt-in: a card arriving as dots
                        stc[e["land"]] = {"src": ("card", e["land"]), "f": f, "n": nb(e["beat"], e["stipple"]), "thin": None, "from": e.get("from", self.r.get("stipple_from", 0.0)), "hide": ()}
                        if "lead" in e:                      # grown in the beats before; what is there stays, hidden under it
                            stc[e["land"]]["n"] = 0
                            for x in stg + [stf] + [v for k, v in stc.items() if k != e["land"]]:
                                if x is not None:
                                    x["hide"] = x["hide"] + (("card", e["land"]),)
                    else:
                        if e["land"] not in placed:
                            placed.append(e["land"])
                        if "mix" not in e and e["land"] not in self.plain:   # a mixed landing fades in, without the poses
                            last_land = (e["land"], f)
                if "clear" in e:
                    c = e["clear"]
                    placed = [] if c == "all" else [x for x in placed if x not in c]
                    stc = {} if c == "all" else {k: v for k, v in stc.items() if k not in c}
                if "thin" in e:                              # opt-in: what is in dots thins away, from the top down
                    what = e.get("what", ["ground", "figure", "cards"])
                    for slot, st in tuple(("ground", s) for s in stg) + (("figure", stf),) + tuple(("cards", s) for s in stc.values()):
                        if slot in what and st is not None and st["thin"] is None:
                            st["thin"] = (f, nb(e["beat"], e["thin"]))
            overlays = []                                    # (slot, picture, progress, time, masks) of what is drawn in dots
            inc = None                                       # an arrival growing now, before its beat, over what is there
            for fs, fe, e, wraps in leads:
                if (wraps and i >= fs) or (not wraps and fs <= i < fe):
                    if "ground" in e:
                        inc = ("ground", ("ground", e["ground"]))
                    elif "bower" in e:
                        fid = e.get("figure", fig)
                        fid = None if fid == "bower" else fid
                        inc = ("figure", ("fig", fid, "bare" if e["bower"] == "bare" else "planted") if fid else "hero")
                    elif "land" in e:
                        inc = ("card", ("card", e["land"]))
                    p0 = e.get("from", 0.0)
                    inc = inc + (round(p0 + (1 - p0) * ease_out((i - fs + 0.5) / max(1, fe - fs)), 4), bool(e.get("stack")), (i - nframes) if wraps else i)
                    break
            if stg or stf or stc or inc:
                def prog(st):
                    p0 = st.get("from", 0.0)
                    p = 1.0 if st["n"] <= 0 else p0 + (1 - p0) * ease_out((i - st["f"] + 0.5) / st["n"])
                    if st["thin"] is not None:
                        tf, tn = st["thin"]
                        u = 1.0 if tn <= 0 else (i - tf + 0.5) / tn
                        if u >= 1:
                            return None
                        p = min(p, 1 - ease_out(u))
                    return round(p, 4)
                tt = round(i / self.fps + self.r.get("stipple_time", 0.0), 3)
                front = ((("within" if inc[3] else "front"), inc[1], inc[2]),) if inc else ()   # stacked: only where it lies
                for slot, st in tuple(("ground", s) for s in stg) + (("figure", stf),) + tuple(("card", s) for s in stc.values()):
                    if st is None:
                        continue
                    p = prog(st)
                    if p is not None and p > 0:
                        overlays.append((slot, st["src"], p, tt, tuple(("region", h) for h in st.get("hide", ())) + front))
                if inc:
                    overlays.append((inc[0], inc[1], inc[2], round(inc[4] / self.fps + self.r.get("stipple_time", 0.0), 3), ()))   # wrapping: its own time runs on into frame 0
                    order_ = {"ground": 0, "figure": 1, "card": 2}
                    overlays.sort(key=lambda o: order_[o[0]])
                if stg or (inc and inc[0] == "ground"):
                    ground = "paper"                         # the dots lie on paper
                if stf or (inc and inc[0] == "figure"):
                    bower = ("none",)
            landing = None
            if last_land and last_land[0] in placed:
                n = i - last_land[1]; acc = 0
                for pi, ps in enumerate(poses):
                    if acc <= n < acc + ps["frames"]:
                        landing = (last_land[0], pi)
                    acc += ps["frames"]
            cyc = (i // self.boil_every) % 3 if self.boil else 0
            if bower == "film":
                bower = ("film", self.film_frame(bt, i), view) + ((style,) if style else ())
            key = (ground, bower, tuple(sorted(placed, key=order.index)), landing, cyc)
            keys.append(key + (tuple(overlays),) if overlays else key)   # a sixth part only when something is in dots
        return keys

    def piece_at(self, pid):
        if pid in self.plants:
            rgba, x, y = self.plant(pid)
            return rgba, x, y, self.plants[pid].get("layer", "front")
        return self.still[pid]

    def put_plain(self, canvas, cid):
        c = self.plain[cid]
        plain_mark(canvas, c["a"], c["ink"], c["x"], c["y"], c["over"], self.F)

    def put(self, canvas, pid, landing, cyc, i):
        if pid in self.plain:                                # a plain name: there on its beat, no pose, boil or shadow
            self.put_plain(canvas, pid)
            return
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
        ground, bower, placed, landing, cyc = key[:5]
        overlays = key[5] if len(key) > 5 else ()
        canvas = self.paper.copy() if ground == "paper" else self.ground(ground).astype(np.float32)
        for slot, src, p, t, *m in overlays:
            if slot == "ground":
                self.lay_stipple(canvas, src, p, t, m[0] if m else ())
        layer = {pid: self.piece_at(pid)[3] for pid in placed}
        for i, pid in enumerate(placed):
            if layer[pid] == "back":
                self.put(canvas, pid, landing, cyc, i)
        if bower[0] == "film":
            self.lay_film(canvas, bower[1], bower[2], *bower[3:])
        elif bower[0] == "none":
            pass
        elif bower[0] == "fig":
            rgba, x, y = self.fig_rgba(bower)
            over(canvas, rgba, x, y)
        else:
            over(canvas, self.bower(bower), self.bx, self.by)
        for slot, src, p, t, *m in overlays:
            if slot == "figure":
                self.lay_stipple(canvas, src, p, t, m[0] if m else ())
        for i, pid in enumerate(placed):
            if layer[pid] != "back":
                self.put(canvas, pid, landing, cyc, i)
        for slot, src, p, t, *m in overlays:
            if slot == "card":
                self.lay_stipple(canvas, src, p, t, m[0] if m else ())
        np.clip(canvas, 0, 255, out=canvas)
        return cv2.resize(canvas.astype(np.uint8), (self.fw, self.fh), interpolation=cv2.INTER_AREA)

_S2L = ((np.arange(256) / 255.0) ** 1.0)
_S2L = np.where(_S2L <= 0.04045, _S2L / 12.92, ((_S2L + 0.055) / 1.055) ** 2.4).astype(np.float32)
_L2S = np.linspace(0, 1, 4096)
_L2S = np.clip(255 * np.where(_L2S <= 0.0031308, _L2S * 12.92, 1.055 * _L2S ** (1 / 2.4) - 0.055) + 0.5, 0, 255).astype(np.uint8)

def plain_mark(canvas, a, ink0, x, y, ov, unit=1):
    """A name drawn plain (garden.py's and moving.py's cards): a = its shape 0..1, ink0 its own colours (BGR), at
    x, y on canvas (float BGR, 0..255), unit = px per frame px: the mark's own dark green on a light picture, a warm paper white on a dark one (or the
    recipe's "ink": "green", "white" or [R, G, B]); where the letters would not read, the picture behind them is
    shaded very softly and widely, no more than it takes."""
    h, w = a.shape
    H, W = canvas.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    a = a[y0 - y:y1 - y, x0 - x:x1 - x]
    reg = canvas[y0:y1, x0:x1]
    lum = lambda im: im[..., 0] * 0.114 + im[..., 1] * 0.587 + im[..., 2] * 0.299
    near = cv2.dilate((a > 0.3).astype(np.uint8), np.ones((9 * unit, 9 * unit), np.uint8)) > 0
    L = lum(reg)[near]
    white = (ov == "white") if isinstance(ov, str) else (float(np.mean(L)) < 150 if ov is None else None)
    if isinstance(ov, list):
        col = np.array(ov[::-1], np.float32)
        white = lum(col[None, None])[0, 0] > 128
    else:
        col = np.array((228, 238, 246), np.float32) if white else None   # warm paper white (BGR)
    # how far the picture under the letters must move so they read (the thin line is the hard case): white letters
    # want it no brighter than 135 at its brightest twentieth, green ones no darker than 180 at its darkest
    hi, lo = np.percentile(L, 95), np.percentile(L, 5)
    need = (hi - 135) / max(1.0, hi) if white else (180 - lo) / max(1.0, 255 - lo)
    if need > 0.02:
        sig = 0.05 * W
        pad = int(3 * sig)
        X0, Y0, X1, Y1 = max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)
        m = np.zeros((Y1 - Y0, X1 - X0), np.float32)
        m[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] = cv2.dilate(a, np.ones((15 * unit, 15 * unit), np.uint8))
        m = cv2.GaussianBlur(m, (0, 0), sig)
        lt = m[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0][a > 0.3]       # full strength under every letter, the thin line too,
        m = np.clip(m / max(1e-3, np.percentile(lt, 5)), 0, 1)[..., None] * min(0.75, need * 1.1)   # fading out wide
        area = canvas[Y0:Y1, X0:X1]
        canvas[Y0:Y1, X0:X1] = area * (1 - m) if white else area * (1 - m) + 250 * m
        reg = canvas[y0:y1, x0:x1]
    ink = col if col is not None else ink0[y0 - y:y1 - y, x0 - x:x1 - x]
    reg[:] = reg * (1 - a[..., None]) + ink * a[..., None]


def blend(a, b, w, light="linear"):
    """Two finished uint8 frames mixed, w of b: in linear light (sRGB decoded and encoded again) or as sRGB."""
    if light == "srgb":
        return np.clip(a.astype(np.float32) * (1 - w) + b.astype(np.float32) * w + 0.5, 0, 255).astype(np.uint8)
    m = _S2L[a] * (1 - w) + _S2L[b] * w
    return _L2S[np.clip(m * 4095 + 0.5, 0, 4095).astype(np.int32)]

def describe(e):
    for k in ("ground", "bower", "land", "clear", "figure"):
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
        if k[1][0] == "film" or len(k) > 5:                  # film and stipple frames mostly show once: keep only the last few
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

    strip = {}                                               # opt-in: "strip": {"beat": b, "frames": n}, one arrival frame by frame
    if G.r.get("strip"):
        f0 = round(G.at_beat(bt, G.r["strip"]["beat"]) * G.fps)
        strip = {f: j for j, f in enumerate(range(f0, min(nframes, f0 + G.r["strip"].get("frames", 12))))}
    def strip_sheet(imgs):
        if imgs:
            b = G.r["strip"]["beat"]
            ts = [label_tile(imgs[j], "beat %g +%d" % (b, j), 238) for j in sorted(imgs)]
            cv2.imwrite(os.path.join(out, "contact-arrival.jpg"), contact(ts, min(8, len(ts)), 238), [cv2.IMWRITE_JPEG_QUALITY, 90])

    if keys_only:
        thumbs = {}
        for f, b in half.items():
            thumbs[b] = get(keys[f])
        for k, nm in named.items():
            cv2.imwrite(os.path.join(fdir, nm + ".jpg"), get(k), [cv2.IMWRITE_JPEG_QUALITY, 92])
        sheets(thumbs)
        strip_sheet({j: get(keys[f]) for f, j in strip.items()})
        report(G, cache, worst, nframes, t_start)
        return

    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    enc = ["-c:v", "libx264", "-crf", "14", "-preset", "slow", "-pix_fmt", "yuv420p", "-r", str(G.fps), "-movflags", "+faststart"]
    if G.r.get("encode"):                                    # opt-in: delivery bitrates, as moving.py's "encode"
        enc = venc(G.r["encode"]) + ["-r", str(G.fps), "-movflags", "+faststart"]
    def pipe(dst):
        return subprocess.Popen([ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "%dx%d" % (G.fw, G.fh),
                                 "-r", str(G.fps), "-i", "-"] + enc + [dst], stdin=subprocess.PIPE)
    silent = os.path.join(out, G.name + "-silent.mp4")
    proc = pipe(silent)
    thumbs, strips = {}, {}
    for i, k in enumerate(keys):
        img = get(k)
        if k in named and not os.path.exists(os.path.join(fdir, named[k] + ".jpg")):
            cv2.imwrite(os.path.join(fdir, named[k] + ".jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 92])
        if i in half:
            thumbs[half[i]] = img
        if i in strip:
            strips[strip[i]] = img
        proc.stdin.write(img.tobytes())
    proc.stdin.close(); proc.wait()
    sheets(thumbs)
    strip_sheet(strips)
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

def venc(spec):
    """x264 at a recipe's delivery bitrates ({"crf", "maxrate", "bufsize"}), as moving.py encodes them."""
    return ["-c:v", "libx264", "-crf", str(spec["crf"]), "-maxrate", spec["maxrate"], "-bufsize", spec["bufsize"],
            "-preset", "slow", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
            "-color_trc", "bt709", "-color_range", "tv"]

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
        subprocess.run([ff, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav3, "-map", "0:v", "-map", "1:a"] +
                       (venc(G.r["encode_x3"]) if G.r.get("encode_x3") else ["-c:v", "copy"]) + aac + ["-t", "%.4f" % (3 * dur), "-movflags", "+faststart", os.path.join(out, G.name + "-x3.mp4")], check=True)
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
    over_srcs = [o[1] for k in cache if len(k) > 5 for o in k[5]]          # what was drawn in dots (opt-in)
    plants, seen = [], set()
    for pid in [p["id"] for p in G.r.get("plants", [])] + list(G.still):
        if pid not in used or pid in G.cards or pid in G.pieces:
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
    grounds, kinds = [], {}
    gkeys = [k[0] for k in cache if k[0] != "paper"] + [s[1] for s in over_srcs if s[0] == "ground"]
    for k in cache:                                          # grounds that only fill a figure
        if isinstance(k[1], tuple) and k[1][0] == "cut":
            gkeys.append(k[1][1])
        elif isinstance(k[1], tuple) and k[1][0] == "fig" and len(k[1]) == 4:
            gkeys.append(k[1][3])
    for gk in dict.fromkeys(gkeys):
        info = G.ground_info[gk]
        side = picture_meta(os.path.join(HERE, info["photo"]))
        kinds[gk] = picture_kind(side)
        grounds.append({"ground": gk, "photo": info["photo"], "credit": side.get("credit", ""), "licence": side.get("licence", "")})
        if kinds[gk] != "photograph":                        # opt-in sources only: say what it is
            grounds[-1]["kind"] = kinds[gk]
            if "crop" in info:
                grounds[-1]["crop"] = info["crop"]
    pieces = [dict(G.pieces[pid], piece=pid) for pid in G.pieces if pid in used]
    caption_rows = plants + [{"asset": "%s (ground)" % g["ground"], "credit": g["credit"], "licence": g["licence"]} for g in grounds]
    caption_rows += [{"asset": "%s (torn piece)" % p["piece"], "credit": p["credit"], "licence": p["licence"]} for p in pieces]
    cr = {"film": G.name, "song": G.r["song"], "song_start_beat": G.k0,
          "buildings": [{"building": G.bname, "snapshot": marks["snapshot"], "variant": marks["variant"]}],
          "patches": load(os.path.join(HERE, "textures", "textures.json")),
          "plants": caption_rows, "plant_pieces": plants, "grounds": grounds}
    # opt-in parts: other figures, torn pieces, stipple
    figs = sorted({k[1][1] for k in cache if isinstance(k[1], tuple) and k[1][0] == "fig"} |
                  {s[1] for s in over_srcs if s[0] == "fig"})
    hero_shown = any(k[1] == "hero" or (isinstance(k[1], tuple) and k[1][0] == "cut") for k in cache) or \
                 any(s == "hero" or (isinstance(s, tuple) and s[0] == "cut") for s in over_srcs)
    film_shown = any(isinstance(k[1], tuple) and k[1][0] == "film" for k in cache)
    if figs:
        cr["figures"] = [{"figure": f, **{k: G.fig_spec[f][k] for k in ("image", "bare", "plate") if k in G.fig_spec[f]}} for f in figs]
        if not hero_shown:
            cr["buildings"] = []
    if pieces:
        cr["torn_pieces"] = pieces
    if over_srcs:
        cr["stipple"] = "a port of the website's stipple field (styles.py), drawn here frame by frame"
    if G.film:
        cr["bower_film"] = {"frames": G.film["dir"], "meta": G.film["meta"]}
        if G.film.get("styles"):                             # opt-in: the other folders of the same camera, as made
            cr["bower_films"] = {k: {"frames": v["wide"]["dir"], "frames_close": v["close"]["dir"], "style": v["wide"]["meta"].get("style"),
                                     "made_from": v["wide"]["meta"].get("made_from"), "partial_close": v["close"]["meta"].get("partial")}
                                 for k, v in G.film["styles"].items()}
    if G.cut:
        cr["song_cut"] = G.cut
    if "beats_file" in G.r:                                  # opt-in, so credits for existing recipes are unchanged
        cr["beats_file"] = G.r["beats_file"]
    write_credits(out, cr)
    p = os.path.join(out, "caption-credits.txt")
    allkinds = list(kinds.values()) + [pc["kind"] for pc in pieces]
    honest = bool(figs or over_srcs or pieces or any(v != "photograph" for v in allkinds)
                  or any(isinstance(k[1], tuple) and k[1][0] == "none" for k in cache))
    if honest:                                               # opt-in sources: the header says truly what is in it
        own = [r["asset"] for r in plants if r["licence"] == OWN]
        photos = bool(plants) or "photograph" in allkinds or hero_shown
        arts = sorted({v for v in allkinds if v not in ("photograph", "generated")})
        gen = "generated" in allkinds
        what = []
        if photos:
            what.append("real photographs")
        if arts:
            what.append(" and ".join(KIND_PLURAL.get(a, a + "s") for a in arts))
        if figs or film_shown or (hero_shown and not photos):
            what.append("drawings rendered from Bower's own building models")
        if gen:
            what.append("Bower's visualisations")
        say = ", ".join(what[:-1]) + (" and " if len(what) > 1 else "") + what[-1] if what else "paper"
        head = [("Stipple collage of " if over_srcs and not (hero_shown or plants) else "Collage of ") + say +
                ("." if gen else "; nothing AI-generated.")]
        if hero_shown:
            head.append("Bower's own photographs: the building's cladding" + (", " + ", ".join(own) if own else "") + ".")
        elif own:
            head.append("Bower's own photographs: " + ", ".join(own) + ".")
        if gen:
            head.append("Visualisations: Bower")
        rows = []
        others = {}
        gen_assets = {"%s (ground)" % g for g, v in kinds.items() if v == "generated"} | \
                     {"%s (torn piece)" % pc["piece"] for pc in pieces if pc["kind"] == "generated"}
        for r in caption_rows:
            if r["licence"] != OWN and r["asset"] not in gen_assets:
                others.setdefault((r["credit"], r["licence"]), []).append(r["asset"])
        for (c, lic), assets in others.items():
            rows.append("%s: %s, %s" % (", ".join(assets), c.removeprefix("Photo: "), lic.split(" http")[0].strip()))
        if G.r.get("caption_lines"):
            head = list(G.r["caption_lines"])
        open(p, "w", encoding="utf8").write("\n".join(head + rows) + "\n")
    elif G.r.get("caption_lines"):                           # opt-in: the caption's opening lines in the recipe's words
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
