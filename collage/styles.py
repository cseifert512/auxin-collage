r"""Drawing and printing styles for the Bower, made from the studio's passes, and the stipple field as a general effect.

The studio (drawings-in-code) draws a frame and writes it taken apart into passes, each a folder of NNNN.png:
  beauty  the picture as drawn            id      what is in front (R category, G material), exact bytes
  depth   metres along the camera axis    normal  surface facing, camera axes
  shade   light falling on it, own colour taken out          lines   R timber edges, G training lines
(drawings-in-code/studio/src/passes.ts says exactly how each is written). A style here is a function of those passes
that returns an RGBA picture the same size, registered pixel for pixel to the beauty frame, so a styled film drops
into a reel where the rising frames were.

Make passes (from drawings-in-code/, one heavy job at a time):
  node pipeline/passes.mjs six-bay-meadow-v2 --run=place-10y-reel --eye=17,3.4,19 --at=0,2.6,0 --fov=34 \
       --days=../collage/out/growth/six-bay-meadow-v2-rising/frames/frames.json --out=../collage/out/passes/meadow
  node pipeline/passes.mjs --glb=../collage/out/buildings/basket/basket.glb --eye=.. --at=.. --fov=34 \
       --out=../collage/out/passes/basket
Style them (from collage/):
  python -P styles.py <passes folder> <style> [--frames=0,51,150 | --all] [--out=out/styles/<style>] [--sheet]
  python -P styles.py sheet                       # out/styles/sheet.jpg from what has been made
  python -P styles.py reveal                      # the stipple reveal tests in out/styles/stipple-reveal/
Output: <out>/frames/NNNN.png (RGBA) and <out>/meta.json, the layout garden.py reads as a film.

The stipple field (stipple(), at the end) is a port of the website's stipple-field.js and works on any picture.
"""
import json
import math
import os
import sys
from functools import lru_cache

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CATS = ['none', 'timber', 'line', 'cable', 'stem', 'leaf', 'flower', 'fruit', 'appendage', 'band', 'litter', 'other']
C = {k: i for i, k in enumerate(CATS)}


# ---------------------------------------------------------------------------------------------------- reading passes
class Frame:
    """One frame's passes as float arrays, H x W."""

    def __init__(self, folder, name, legend=None):
        rd = lambda k: cv2.imread(os.path.join(folder, k, name), cv2.IMREAD_UNCHANGED)
        self.names = list((legend or {}).get('materials', []))
        b = rd('beauty')
        self.H, self.W = b.shape[:2]
        self.rgb = b[..., 2::-1].astype(np.float32) / 255           # RGB, straight
        self.alpha = b[..., 3].astype(np.float32) / 255
        i = rd('id')
        self.cat = i[..., 2].astype(np.int32) * (i[..., 3] > 0)        # BGRA: R is index 2
        self.mat = i[..., 1].astype(np.int32)
        d = rd('depth').astype(np.float64)
        rng = (legend or {}).get('depthRangeM', 256)
        self.depth = ((d[..., 2] * 65536 + d[..., 1] * 256 + d[..., 0]) / 16777215 * rng).astype(np.float32)
        self.depth[self.cat == 0] = np.inf
        n = rd('normal')
        self.normal = (n[..., 2::-1].astype(np.float32) / 255 - 0.5) * 2 if n is not None else None
        s = rd('shade')
        self.shade = (s[..., 2].astype(np.float32) / 255) ** 2 * 8.0 if s is not None else None
        self.shade_a = s[..., 3].astype(np.float32) / 255 if s is not None else None
        ln = rd('lines')
        if ln is not None:
            a = ln[..., 3].astype(np.float32) / 255
            self.tline = ln[..., 2].astype(np.float32) / 255 * a
            self.cline = ln[..., 1].astype(np.float32) / 255 * a
        else:
            self.tline = self.cline = np.zeros((self.H, self.W), np.float32)

    def mask(self, *names):
        m = np.zeros((self.H, self.W), bool)
        for k in names:
            m |= self.cat == C[k]
        return m

    @property
    def leafy(self):
        return self.mask('leaf', 'appendage', 'litter')

    @property
    def bloom(self):
        return self.mask('flower', 'fruit')

    def named(self, pattern):
        """Pixels whose material's name (passes.json legend) matches a pattern: glass, faces, ..."""
        import re
        ids = [i for i, n in enumerate(self.names) if re.search(pattern, n, re.I)]
        return np.isin(self.mat, ids) & (self.cat > 0) if ids else np.zeros((self.H, self.W), bool)

    @property
    def glass(self):
        return self.named('glass')

    @property
    def wood(self):
        # a building's own surfaces that are not plants ('other': its faces, glass) are drawn as its structure is
        return self.mask('timber', 'line', 'band', 'other')


def load_passes(folder):
    meta = json.load(open(os.path.join(folder, 'passes.json'), encoding='utf8'))
    return meta


# -------------------------------------------------------------------------------------------------- shared materials
def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def blur(x, s):
    return cv2.GaussianBlur(x, (0, 0), s) if s > 0 else x


@lru_cache(maxsize=8)
def field(H, W, sigma, seed):
    """A smooth random field, mean 0, sd about 1: for wobble and unevenness. Fixed by seed, so steady across frames."""
    rng = np.random.default_rng(seed)
    h, w = max(2, int(H / sigma * 3) + 2), max(2, int(W / sigma * 3) + 2)
    n = rng.normal(0, 1, (h, w)).astype(np.float32)
    n = cv2.resize(n, (W, H), interpolation=cv2.INTER_CUBIC)
    n = blur(n, sigma / 3)
    return (n - n.mean()) / (n.std() + 1e-6)


@lru_cache(maxsize=4)
def photo(name, H, W):
    """One of Bower's own photographs (textures/), grey, high-passed and stretched to the frame: real unevenness."""
    im = cv2.imread(os.path.join(HERE, 'textures', name + '.jpg'), cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255
    im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
    im = im - blur(im, max(H, W) / 6)
    return (im - im.mean()) / (im.std() + 1e-6)


@lru_cache(maxsize=4)
def paper_fibre(H, W, seed=3):
    """Paper's own surface, as a height map about 0 (sd ~1): short fibres laid every way, a fine tooth, and slow
    cloudiness. Built once a size and kept."""
    cache = os.path.join(HERE, 'out', 'styles', '_cache', 'fibre-%dx%d-%d.npy' % (W, H, seed))
    if os.path.exists(cache):
        return np.load(cache)
    rng = np.random.default_rng(seed)
    f = np.zeros((H, W), np.float32)
    n = int(H * W / 260)
    x0, y0 = rng.uniform(0, W, n), rng.uniform(0, H, n)
    ang = rng.uniform(0, np.pi, n)
    ln = rng.gamma(2.0, 7.0, n)
    bend = rng.normal(0, 0.25, n)
    val = rng.choice([-1.0, 1.0], n) * rng.uniform(0.3, 1.0, n)
    for sign in (-1.0, 1.0):
        img = np.zeros((H, W), np.uint8)
        sel = np.nonzero(np.sign(val) == sign)[0]
        pts = []
        for k in sel:
            t = np.linspace(-0.5, 0.5, 5) * ln[k]
            a = ang[k] + bend[k] * t / max(ln[k], 1)
            px = x0[k] + np.cumsum(np.cos(a)) * ln[k] / 5
            py = y0[k] + np.cumsum(np.sin(a)) * ln[k] / 5
            pts.append(np.stack([px, py], 1).astype(np.int32))
        cv2.polylines(img, pts, False, 255, 1, cv2.LINE_AA)
        f += sign * img.astype(np.float32) / 255
    f = blur(f, 0.7) * 0.8
    tooth = blur(rng.normal(0, 1, (H, W)).astype(np.float32), 0.9)
    f = f / (f.std() + 1e-6) + 0.8 * tooth / (tooth.std() + 1e-6)
    f = f / (f.std() + 1e-6)
    os.makedirs(os.path.dirname(cache), exist_ok=True)
    np.save(cache, f.astype(np.float32))
    return f.astype(np.float32)


def paper_sheet(H, W, rgb, seed=3, cloud=1.0, fibre=1.0):
    """A sheet of paper of colour rgb (0..1): fibres, tooth and the slow unevenness of a real photograph of sky."""
    f = paper_fibre(H, W, seed)
    c = photo('sky', H, W)
    g = 1 + 0.018 * fibre * f + 0.012 * cloud * blur(c, 30)
    return np.clip(np.array(rgb, np.float32)[None, None, :] * g[..., None], 0, 1)


def warp(img, H, W, amp=1.5, sigma=60, seed=11):
    """Move a picture by a smooth field a pixel or two: a hand is never as true as a camera."""
    fx = field(H, W, sigma, seed) * amp
    fy = field(H, W, sigma, seed + 1) * amp
    gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    return cv2.remap(img, gx + fx, gy + fy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def shift(img, dx, dy):
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)


# ---------------------------------------------------------------------------------------------------------- edges
def edges(fr, crease_deg=40, depth_rel=0.035):
    """Thin edges (0..1) where the drawing would put a line: outlines where what is in front changes or jumps in
    depth, and creases where a surface turns sharply; plus the timber's own drawn edges from the lines pass."""
    d = fr.depth.copy()
    fin = np.isfinite(d)
    far = d[fin].max() * 4 if fin.any() else 1000
    d[~fin] = far
    out = np.zeros((fr.H, fr.W), bool)
    for dy, dx in ((0, 1), (1, 0)):
        a, b = d, np.roll(np.roll(d, -dy, 0), -dx, 1)
        jump = np.abs(a - b) > depth_rel * np.minimum(a, b)
        ca, cb = fr.cat, np.roll(np.roll(fr.cat, -dy, 0), -dx, 1)
        ma, mb = fr.mat, np.roll(np.roll(fr.mat, -dy, 0), -dx, 1)
        e = jump | (ca != cb) | ((ma != mb) & (ca > 0) & (cb > 0))
        # the line goes on the nearer side, so it belongs to what is in front
        near_a = a <= b
        ea = e & near_a
        eb = np.roll(np.roll(e & ~near_a, dy, 0), dx, 1)
        out |= ea | eb
    sil = out.astype(np.float32)
    cr = np.zeros_like(sil)
    if fr.normal is not None and crease_deg:
        n = fr.normal
        c = math.cos(math.radians(crease_deg))
        for dy, dx in ((0, 1), (1, 0)):
            nb = np.roll(np.roll(n, -dy, 0), -dx, 1)
            same = (fr.cat == np.roll(np.roll(fr.cat, -dy, 0), -dx, 1)) & (fr.cat > 0)
            cr = np.maximum(cr, ((np.sum(n * nb, -1) < c) & same).astype(np.float32))
    return sil, cr


def ink_from_edges(e, width, soft=0.6):
    """Ink of a width that varies over the picture (width a map, in px) round thin edges e."""
    dist = cv2.distanceTransform((e < 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    w = np.maximum(width, 0.3) * 0.5
    return np.clip((w + soft - dist) / (2 * soft), 0, 1)


# ------------------------------------------------------------------------------------------------------- hatching
@lru_cache(maxsize=32)
def hatch_layer(H, W, angle_deg, spacing, length, seed, taper=True, curl=0.0):
    """A sheet of hand-drawn hatching: strokes of uneven length and pressure, a little curved, laid at an angle with
    uneven spacing, each with its own start; ink 0..1. Drawn once a size and kept."""
    rng = np.random.default_rng(seed)
    S = 4  # strokes drawn at four times the size, then brought down, so they are smooth
    img = np.zeros((H, W), np.float32)
    a = math.radians(angle_deg)
    ux, uy = math.cos(a), math.sin(a)
    vx, vy = -uy, ux
    diag = math.hypot(H, W)
    offs = np.arange(-diag / 2, diag / 2, spacing)
    offs = offs + rng.normal(0, spacing * 0.18, offs.size)
    cx, cy = W / 2, H / 2
    big = np.zeros((H, W), np.uint8)
    for o in offs:
        t = -diag / 2 + rng.uniform(0, length)
        while t < diag / 2:
            L = length * rng.uniform(0.55, 1.25)
            gap = length * rng.uniform(0.05, 0.4)
            px0 = cx + ux * t + vx * o
            py0 = cy + uy * t + vy * o
            k = rng.normal(0, curl)
            ts = np.linspace(0, L, 6)
            bow = k * (ts / L) * (1 - ts / L) * L * 0.25
            xs = px0 + ux * ts + vx * bow
            ys = py0 + uy * ts + vy * bow
            if -L < xs.mean() < W + L and -L < ys.mean() < H + L:
                p = rng.uniform(0.55, 1.0)
                pts = np.stack([xs, ys], 1)
                if taper:
                    # pressure falls off at both ends of a stroke: three nested lengths
                    for frac, val in ((1.0, 0.45), (0.8, 0.75), (0.55, 1.0)):
                        m = (1 - frac) / 2
                        sub = pts[int(round(m * 5)):6 - int(round(m * 5))]
                        if len(sub) >= 2:
                            cv2.polylines(big, [np.int32(sub * 1)], False, int(255 * p * val), 1, cv2.LINE_AA)
                else:
                    cv2.polylines(big, [np.int32(pts)], False, int(255 * p), 1, cv2.LINE_AA)
            t += L + gap
    img = big.astype(np.float32) / 255
    return img


def hatch(H, W, angle, spacing, length, seed, weight=1.0, **kw):
    h = hatch_layer(H, W, angle, spacing, length, seed, **kw)
    if weight != 1.0:
        h = np.clip(blur(h, 0.35 * (weight - 1)) * weight if weight > 1 else h * weight, 0, 1)
    return h


def over(dst_rgb, dst_a, src_rgb, src_a):
    """src over dst, straight alpha."""
    a = src_a + dst_a * (1 - src_a)
    rgb = (src_rgb * src_a[..., None] + dst_rgb * (dst_a * (1 - src_a))[..., None]) / np.maximum(a, 1e-6)[..., None]
    return rgb, a


def ink_rgba(ink_rgb, cover):
    """A single ink at a coverage, as RGBA."""
    H, W = cover.shape
    rgb = np.empty((H, W, 3), np.float32)
    rgb[:] = np.array(ink_rgb, np.float32)
    return rgb, np.clip(cover, 0, 1)


def hexrgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


# ------------------------------------------------------------------------------------------------ the stipple field
# A port of the website's stipple field (daniel-web-new src/components/site/stipple-field.js, Daniel's tuning of
# 2026-12-08): the picture cut into square cells; each cell at most one round dot: a cell mostly of colour ("paint")
# always gets a dot of its own colour, pushed; a cell of neutral line work ("ink") gets a graphite dot with a chance
# that follows how much line it holds; paper gets nothing. Every dot has a jitter, a size spread and a reveal
# threshold, drawn from one seeded sequence in the same order as the website's, so the same cell is always the same
# dot. The dots grow up from the bottom edge behind a noisy front whose top thins into a spray; afterwards a slow
# wobble keeps them alive. Lengths in the website's are CSS px; here they are CSS px times `scale` frame pixels.
STIPPLE = dict(dotSize=3.6, density=3, noiseScale=7.5, edgeSoftness=0.48, noiseAmp=0.22,
               ink=(0.365, 0.369, 0.408), inkGain=4.4, paintSat=0.06, paintBoost=3.1, paintDepth=0.9)
REEL_SCALE = 2.0   # frame px per CSS px for a 1080 x 1920 reel frame: a phone shows it about 540 CSS px across


@lru_cache(maxsize=16)
def _lcg(n, seed=9173):
    """The website's rng(seed): s = s * 1664525 + 1013904223 mod 2^32, value s / 2^32, n values."""
    out = np.empty(n, np.float64)
    s = seed & 0xFFFFFFFF
    for i in range(n):
        s = (s * 1664525 + 1013904223) & 0xFFFFFFFF
        out[i] = s / 4294967296.0
    return out


def stipple_dots(image, scale=None, **opt):
    """The dots of a picture: computed once per picture (and again only if the picture changes). image: RGB or RGBA,
    uint8 or float 0..1 (alpha is laid on white, as the website lays its picture on a white canvas). scale: frame px
    per CSS px; None takes the picture's width over 540 (2.0 for a 1080-wide reel frame). Returns a dict for
    stipple_draw()."""
    o = {**STIPPLE, **opt}
    im = image.astype(np.float32) / (255.0 if image.dtype == np.uint8 else 1.0)
    H, W = im.shape[:2]
    if scale is None:
        scale = W / 540.0
    if im.shape[2] == 4:
        a = im[..., 3:4]
        im = im[..., :3] * a + (1 - a)
    rgb = im[..., :3]
    c = max(2, int(round(max(2, o['density']) * scale)))
    cols, rows = -(-W // c), -(-H // c)
    pad = lambda x: np.pad(x, ((0, rows * c - H), (0, cols * c - W)) + ((0, 0),) * (x.ndim - 2))
    valid = pad(np.ones((H, W), np.float32))
    R, G, B = (pad(rgb[..., k]) for k in range(3))
    L = 0.2126 * R + 0.7152 * G + 0.0722 * B
    sat = np.maximum(np.maximum(R, G), B) - np.minimum(np.minimum(R, G), B)
    paint = (sat >= o['paintSat']) & (L < 0.97) & (valid > 0)
    inkv = np.where(~paint & (L < 0.93) & (valid > 0), 1 - L, 0)
    cell = lambda x: x.reshape(rows, c, cols, c).sum(axis=(1, 3)).ravel()
    n = cell(valid)
    npaint = cell(paint.astype(np.float32))
    PR, PG, PB = cell(R * paint), cell(G * paint), cell(B * paint)
    ink = cell(inkv)
    r6 = _lcg(rows * cols * 6).reshape(rows * cols, 6)          # jit1, jit2, size, seed, threshold, keep
    pf = npaint / np.maximum(n, 1)
    is_paint = pf >= 0.3
    chance = np.minimum(1, ((ink / np.maximum(n, 1)) * o['inkGain']) ** 1.25)
    keep = (n > 0) & (is_paint | (r6[:, 5] < chance))
    mean = np.stack([PR, PG, PB], 1) / np.maximum(npaint, 1)[:, None]
    g = mean.mean(1, keepdims=True)
    pushed = np.clip((g + (mean - g) * o['paintBoost']) * o['paintDepth'], 0, 1)
    col = np.where(is_paint[:, None], pushed, np.array(o['ink'])[None, :])
    d = np.where(is_paint, o['dotSize'] * (0.72 + 0.28 * pf), o['dotSize'] * 0.7) * scale
    jj, ii = np.divmod(np.arange(rows * cols), cols)
    px = ii * c + c / 2 + (r6[:, 0] - 0.5) * c * 0.7
    py = jj * c + c / 2 + (r6[:, 1] - 0.5) * c * 0.7
    k = keep
    return {'H': H, 'W': W, 'scale': scale, 'cell': c, 'x': px[k].astype(np.float32), 'y': py[k].astype(np.float32),
            'col': col[k].astype(np.float32), 'size': (d * (0.82 + r6[:, 2] * 0.36))[k].astype(np.float32),
            'seed': r6[k, 3].astype(np.float32), 'thr': r6[k, 4].astype(np.float32), 'opt': o}


def _hash(px, py):
    return np.modf(np.sin(px * 127.1 + py * 311.7) * 43758.5453)[0] % 1.0


def _vnoise(px, py):
    ix, iy = np.floor(px), np.floor(py)
    fx, fy = px - ix, py - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = _hash(ix, iy), _hash(ix + 1, iy)
    c, d = _hash(ix, iy + 1), _hash(ix + 1, iy + 1)
    return (a + (b - a) * fx) + ((c + (d - c) * fx) - (a + (b - a) * fx)) * fy


def _fbm(px, py):
    s, a = 0.0, 0.5
    for _ in range(3):
        s = s + a * _vnoise(px, py)
        px, py, a = px * 2.03, py * 2.03, a * 0.5
    return s / 0.875


try:   # the same splatting compiled, about ten times quicker; numpy below is the fallback and the reference
    from numba import njit

    @njit(cache=False)
    def _splat(H, W, cx, cy, size, va, col):
        lg = np.zeros(H * W)
        sa = np.zeros(H * W)
        sc = np.zeros((H * W, 3))
        for i in range(cx.shape[0]):
            hs = size[i] / 2
            x0 = int(np.floor(cx[i] - hs - 1))
            x1 = int(np.ceil(cx[i] + hs + 1))
            y0 = int(np.floor(cy[i] - hs - 1))
            y1 = int(np.ceil(cy[i] + hs + 1))
            for y in range(max(0, y0), min(H, y1)):
                dy = y + 0.5 - cy[i]
                if abs(dy) > hs:
                    continue
                for x in range(max(0, x0), min(W, x1)):
                    dx = x + 0.5 - cx[i]
                    if abs(dx) > hs:
                        continue
                    d = np.sqrt(dx * dx + dy * dy) / hs
                    t = min(1.0, max(0.0, (d - 0.78) / 0.22))
                    a = (1 - t * t * (3 - 2 * t)) * va[i]
                    if a <= 0.002:
                        continue
                    k = y * W + x
                    lg[k] += np.log1p(-min(a, 0.999))
                    sa[k] += a
                    sc[k, 0] += a * col[i, 0]
                    sc[k, 1] += a * col[i, 1]
                    sc[k, 2] += a * col[i, 2]
        return lg, sa, sc
except Exception:   # no numba: numpy does it
    _splat = None


def stipple_draw(dots, progress=1.0, t=0.0, idle=None, **opt):
    """Draw the dots at a moment: progress 0..1 is the reveal from the bottom (run it from 1 back to 0 and the dots
    thin away from the top down); t, in seconds, drives the drift of the front and the idle wobble; idle 0..1 is how
    much the dots wobble (the website's: equal to progress). Returns RGBA float 0..1, straight alpha, the dots alone
    on a clear ground."""
    o = {**dots['opt'], **opt}
    H, W, sc = dots['H'], dots['W'], dots['scale']
    p = float(np.clip(progress, 0, 1))
    idle = p if idle is None else idle
    x, y = dots['x'], dots['y']
    hb = 1 - y / H
    n = _fbm((x / W) * o['noiseScale'], np.full_like(x, t * 0.045 + 3.7)) - 0.5
    soft = o['edgeSoftness']
    front = (-0.12 + (1 + 0.15 * soft + 0.12) * p) + n * o['noiseAmp'] * (1 - 0.55 * p)
    reveal = (front - hb) / max(soft, 0.02)
    thr = dots['thr']
    grow = np.clip((reveal - thr) / 0.35, 0, 1)
    grow = grow * grow * (3 - 2 * grow)
    seed = dots['seed']
    shimmer = 1 + idle * 0.09 * np.sin(t * 1.7 + seed * 40.0)
    size = dots['size'] * grow * shimmer
    vis = size > 0.25
    out = np.zeros((H, W, 4), np.float32)
    if not vis.any():
        return out
    size, grow, seed = size[vis], grow[vis], seed[vis]
    cx = x[vis] + idle * 0.5 * sc * np.sin(t * 1.3 + seed * 6.283)
    cy = y[vis] + idle * 0.5 * sc * np.cos(t * 1.1 + seed * 9.17)
    col = dots['col'][vis]
    va = np.minimum(grow * 1.6, 1)
    if _splat is not None:
        lg, sa, sc = _splat(H, W, cx.astype(np.float64), cy.astype(np.float64), size.astype(np.float64), va.astype(np.float64), col.astype(np.float64))
        A = 1 - np.exp(lg)
        out[..., :3] = (sc / np.maximum(sa, 1e-9)[:, None]).reshape(H, W, 3)
        out[..., 3] = A.reshape(H, W)
        return out
    K = int(math.ceil(size.max())) + 2
    x0 = np.floor(cx - K / 2).astype(np.int32)
    y0 = np.floor(cy - K / 2).astype(np.int32)
    off = np.arange(K, dtype=np.int32)
    gxi = x0[:, None, None] + off[None, None, :]                # (N, 1, K) pixel columns
    gyi = y0[:, None, None] + off[None, :, None]                # (N, K, 1) pixel rows
    hs = (size / 2).astype(np.float32)[:, None, None]
    ddx = (gxi.astype(np.float32) + 0.5) - cx.astype(np.float32)[:, None, None]
    ddy = (gyi.astype(np.float32) + 0.5) - cy.astype(np.float32)[:, None, None]
    # the website's point sprite: a square of side `size` round the centre, its corners cut off by the disc
    dist = np.sqrt(ddx * ddx + ddy * ddy) / hs
    t_ = np.clip((dist - 0.78) / 0.22, 0, 1)
    a = (1 - t_ * t_ * (3 - 2 * t_)) * va.astype(np.float32)[:, None, None] * ((np.abs(ddx) <= hs) & (np.abs(ddy) <= hs))
    ok = (gxi >= 0) & (gxi < W) & (gyi >= 0) & (gyi < H) & (a > 0.002)
    idx = (np.broadcast_to(gyi, a.shape).astype(np.int64) * W + np.broadcast_to(gxi, a.shape))[ok]
    aa = a[ok].astype(np.float64)
    nd = np.broadcast_to(np.arange(a.shape[0])[:, None, None], a.shape)[ok]
    tot = H * W
    # overlapping dots: coverage as if each lay over the others, colour by their shares (order does not matter)
    lg = np.bincount(idx, weights=np.log1p(-np.minimum(aa, 0.999)), minlength=tot)
    sa = np.bincount(idx, weights=aa, minlength=tot)
    A = 1 - np.exp(lg)
    for k in range(3):
        out[..., k].flat[:] = np.bincount(idx, weights=aa * col[nd, k], minlength=tot) / np.maximum(sa, 1e-9)
    out[..., 3].flat[:] = A
    return out


def stipple(image, progress=1.0, t=0.0, idle=None, scale=None, dots=None, **opt):
    """Any picture as the stipple field: RGB or RGBA in (uint8 or 0..1), RGBA float 0..1 out, the dots on a clear
    ground. progress 0..1 reveals from the bottom (backwards, thins away from the top down); t in seconds drives the
    drift and wobble. Pass dots=stipple_dots(image) to reuse the dots across frames of one picture (the costly part)."""
    if dots is None:
        dots = stipple_dots(image, scale=scale, **{k: v for k, v in opt.items() if k in ('dotSize', 'density', 'ink', 'inkGain', 'paintSat', 'paintBoost', 'paintDepth')})
    return stipple_draw(dots, progress, t, idle, **{k: v for k, v in opt.items() if k in ('noiseScale', 'edgeSoftness', 'noiseAmp')})


def ease_out_cubic(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def cover_crop(im, W, H, focus=(0.5, 0.5)):
    """A picture cropped and scaled to fill W x H round a focus point, as CSS's cover does."""
    h, w = im.shape[:2]
    s = max(W / w, H / h)
    r = cv2.resize(im, (int(math.ceil(w * s)), int(math.ceil(h * s))), interpolation=cv2.INTER_AREA)
    x0 = int(np.clip(focus[0] * r.shape[1] - W / 2, 0, r.shape[1] - W))
    y0 = int(np.clip(focus[1] * r.shape[0] - H / 2, 0, r.shape[0] - H))
    return r[y0:y0 + H, x0:x0 + W]


def encode_mp4(frames_dir, mp4, fps=30, ground=(236, 233, 226)):
    """frames_dir/NNNN.png (RGBA) laid on paper of colour `ground` and encoded as a small H.264 mp4."""
    import subprocess
    import imageio_ffmpeg
    files = sorted(f for f in os.listdir(frames_dir) if f.endswith(('.png', '.jpg')))
    first = cv2.imread(os.path.join(frames_dir, files[0]), cv2.IMREAD_UNCHANGED)
    H, W = first.shape[:2]
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H),
           '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-preset', 'medium', mp4]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    g = np.array(ground[::-1], np.float32)
    for f in files:
        im = cv2.imread(os.path.join(frames_dir, f), cv2.IMREAD_UNCHANGED).astype(np.float32)
        a = im[..., 3:4] / 255 if im.shape[2] == 4 else 1.0
        pr.stdin.write(np.clip(im[..., :3] * a + g * (1 - a), 0, 255).astype(np.uint8).tobytes())
    pr.stdin.close()
    pr.wait()


def save_rgba(path, rgba):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    out = np.clip(rgba * 255 + 0.5, 0, 255).astype(np.uint8)
    cv2.imwrite(path, out[..., [2, 1, 0, 3]])


def reveal_tests(out=None, fps=30, reveal_s=1.5, idle_s=1.0):
    """The stipple field arriving on a reel frame (1080 x 1920): the grown Bower, a photograph, and the Bower leaving
    (progress run backwards). Each a folder of RGBA frames and an mp4 on the reel's paper."""
    import time
    out = out or os.path.join(HERE, 'out', 'styles', 'stipple-reveal')
    W, H = 1080, 1920
    bower = cv2.imread(os.path.join(HERE, 'out', 'growth', 'six-bay-meadow-v2-rising', 'frames', '0150.png'), cv2.IMREAD_UNCHANGED)
    ys, xs = np.nonzero(bower[..., 3] > 8)
    pad = 40
    crop = bower[max(0, ys.min() - pad):ys.max() + pad, max(0, xs.min() - pad):xs.max() + pad]
    s = W / crop.shape[1]
    crop = cv2.resize(crop, (W, int(crop.shape[0] * s)), interpolation=cv2.INTER_AREA)
    canvas = np.zeros((H, W, 4), np.uint8)
    y0 = int(H * 0.52 - crop.shape[0] / 2)
    canvas[y0:y0 + crop.shape[0]] = crop
    ph = cv2.imread(os.path.join(HERE, 'photos', 'commons', 'Bloemen_en_knoppen_van_Vingerhoedskruid_Digitalis_purpurea_._Locatie_Tuinreservaat_Jonkervallei_01.jpg'))
    ph = cover_crop(ph, W, H)
    ph = np.dstack([ph, np.full((H, W), 255, np.uint8)])
    n_rev, n_idle = int(round(reveal_s * fps)), int(round(idle_s * fps))
    report = {}
    # Daniel's paint push (3.1) is tuned for a line plate with one coloured place; a photograph is colour all over and
    # goes neon under it, so the photograph is pushed less
    for name, pic, backwards, push in (('bower', canvas, False, {}), ('photo', ph, False, {'paintBoost': 1.5, 'paintDepth': 0.95}), ('bower-leaving', canvas, True, {})):
        d = os.path.join(out, name)
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            if f.endswith('.png'):
                os.remove(os.path.join(d, f))
        t0 = time.time()
        dots = stipple_dots(pic[..., [2, 1, 0, 3]], scale=REEL_SCALE, **push)
        t_dots = time.time() - t0
        times = []
        for i in range(n_rev + n_idle):
            t = i / fps
            if not backwards:
                p = ease_out_cubic(t / reveal_s)
            else:   # idles first, then thins away: progress run from 1 back to 0
                p = 1.0 if i < n_idle else ease_out_cubic(1 - (t - idle_s) / reveal_s)
            t1 = time.time()
            rgba = stipple_draw(dots, p, t)
            times.append(time.time() - t1)
            save_rgba(os.path.join(d, '%04d.png' % i), rgba)
        encode_mp4(d, os.path.join(out, name + '.mp4'), fps)
        report[name] = {'dots': int(len(dots['x'])), 'dots_s': round(t_dots, 3), 'draw_s_mean': round(float(np.mean(times)), 3), 'draw_s_max': round(float(np.max(times)), 3), 'frames': n_rev + n_idle}
        print(name, report[name])
    json.dump(report, open(os.path.join(out, 'timing.json'), 'w'), indent=1)
    return report


# ---------------------------------------------------------------------------------------------------- the styles
# Each takes a Frame and returns RGBA float 0..1 (straight alpha), registered to the beauty frame. Print styles are
# worked out as ink on white and given back as marks on a clear ground (from_white), so they can be laid over any
# paper in a reel; sheet=True lays them on their own paper instead.
INK_BLACK = (0.075, 0.07, 0.065)


def from_white(M):
    """A picture printed on white, as marks on a clear ground: laid back over white it is the same picture."""
    a = np.clip(1 - M.min(-1), 0, 1)
    rgb = 1 - (1 - M) / np.maximum(a, 1e-4)[..., None]
    return np.dstack([np.clip(rgb, 0, 1), a])


def tone(fr):
    """How lit each pixel is, 0 dark to 1 full light, from the shade pass; where the object is not, 1."""
    if fr.shade is None:
        L = fr.rgb.mean(-1)
    else:
        L = fr.shade
    obj = fr.cat > 0
    ref = np.percentile(L[obj], 92) if obj.any() else 1
    t = np.clip(L / max(ref, 1e-3), 0, 1)
    t[~obj] = 1
    return t


def scale_of(fr):
    """Marks are sized for 2400 px across; a 4800 frame gets them twice as big, so its close-ups match its wides."""
    return max(fr.W, fr.H) / 2400.0


def depth_weight(fr):
    """Nearer is heavier: 1 at the object's middle distance, more in front, less behind."""
    d = fr.depth
    fin = np.isfinite(d)
    ref = np.median(d[fin]) if fin.any() else 1
    w = np.ones_like(d)
    w[fin] = np.clip(ref / d[fin], 0.6, 1.6)
    return blur(w, 2)


def obj_mask(fr, grow=0):
    m = (fr.cat > 0).astype(np.uint8)
    if grow:
        m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1)))
    return m.astype(np.float32)


def soft_mask(m, s):
    return np.clip(blur(m.astype(np.float32), s), 0, 1)


def clean_shapes(m, s, thr=0.5):
    """A mask with its pixel steps rounded off, as a cut or carved shape: blurred and thresholded softly."""
    b = blur(m.astype(np.float32), s)
    return smooth(b, thr - 0.12, thr + 0.12)


def combine(*covers):
    """Several inks of one colour: coverage as if laid one over another."""
    out = np.zeros_like(covers[0])
    for c in covers:
        out = 1 - (1 - out) * (1 - np.clip(c, 0, 1))
    return out


# ---- 1. pen and ink -------------------------------------------------------------------------------------------
def style_pen(fr, sheet=False):
    H, W, k = fr.H, fr.W, scale_of(fr)
    T = tone(fr)
    dark = 1 - T
    sil, cr = edges(fr, crease_deg=50, depth_rel=0.05)
    leafy = fr.leafy | fr.bloom
    # outlines: heavier near and on the shade side, lighter in the foliage, a living line
    wfield = 1 + 0.3 * field(H, W, 90, 21)
    w = (1.7 * depth_weight(fr) * (0.8 + 0.7 * smooth(dark, 0.3, 0.9)) * wfield) * k
    w = np.where(cv2.dilate(leafy.astype(np.uint8), None) > 0, w * 0.62, w)
    sil_w = warp(sil, H, W, 1.2 * k, 70 * k, 31)
    outline = ink_from_edges(sil_w > 0.35, w)
    crease = ink_from_edges(warp(cr, H, W, 1.2 * k, 70 * k, 31) > 0.35, 1.0 * k) * 0.9
    tl = warp(fr.tline, H, W, 1.2 * k, 70 * k, 31)
    timber_lines = smooth(tl, 0.15, 0.6)
    cable = smooth(warp(fr.cline, H, W, 1.0 * k, 70 * k, 32), 0.1, 0.5) * 0.75
    # hatching only in the shade, by what it is: long strokes on the timber, short ones in the leaves
    wood = blur(fr.wood.astype(np.float32), 0.7)
    lv = blur(leafy.astype(np.float32), 0.7)
    stem = blur(fr.mask('stem').astype(np.float32), 0.7)
    h1 = hatch(H, W, 62, 5.0 * k, 46 * k, 1) * smooth(dark, 0.35, 0.5)
    h2 = hatch(H, W, -28, 5.5 * k, 40 * k, 2) * smooth(dark, 0.62, 0.78)
    h3 = hatch(H, W, 20, 3.6 * k, 30 * k, 3) * smooth(dark, 0.84, 0.95)
    g1 = hatch(H, W, 118, 3.6 * k, 9 * k, 4, curl=0.8) * smooth(dark, 0.42, 0.58)
    g2 = hatch(H, W, 35, 3.6 * k, 8 * k, 5, curl=0.8) * smooth(dark, 0.7, 0.85)
    hatching = combine(combine(h1, h2, h3) * wood, combine(g1, g2) * lv, combine(h1, h2) * stem)
    cover = combine(outline, crease, timber_lines, cable, hatching * 0.92)
    # a dip pen leaves a little more ink where the stroke is heavy and starves it now and then
    cover = cover * (0.88 + 0.12 * smooth(field(H, W, 24, 41), -1.5, 0.5))
    rgb, a = ink_rgba((0.07, 0.06, 0.06), cover)
    out = np.dstack([rgb, a])
    return lay_on(out, (0.965, 0.95, 0.915)) if sheet else out


def lay_on(rgba, paper_rgb, seed=3):
    H, W = rgba.shape[:2]
    p = paper_sheet(H, W, paper_rgb, seed)
    rgb = rgba[..., :3] * rgba[..., 3:] + p * (1 - rgba[..., 3:])
    return np.dstack([rgb, np.ones((H, W), np.float32)])


# ---- 2. cyanotype ---------------------------------------------------------------------------------------------
def coating(H, W, seed=7, inset=0.035):
    """Where the sensitiser was brushed on: the sheet less a ragged border of brush ends."""
    k = W / 2400
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.minimum.reduce([xs, W - 1 - xs, ys, H - 1 - ys]) - inset * H
    # brush strokes run across the sheet: their ends wander in and out
    # brush ends: long along the stroke (across the sheet), short across it, so the edge is combed, not torn
    comb = blur(np.random.default_rng(seed).normal(0, 1, (H, W)).astype(np.float32), (1.5 * k, 0)[0])
    comb = cv2.GaussianBlur(comb, (0, 0), sigmaX=40 * k, sigmaY=1.6 * k)
    comb = comb / (comb.std() + 1e-6)
    rag = 30 * k * field(H, W, 120 * k, seed + 1) + 16 * k * comb + 4 * k * field(H, W, 10 * k, seed + 2)
    return smooth(d + rag, -2 * k, 2 * k)


CUT_MARGIN = 40          # a cut-out cyanotype's coated margin, px at 2400 (styles.py ... --margin=)


def style_cyanotype(fr, sheet=True, margin_px=None):
    H, W, k = fr.H, fr.W, scale_of(fr)
    A = fr.alpha
    # what stops the light: timber all of it, leaves and petals most of it, thinner where the light comes through
    T = tone(fr)
    block = A.copy()
    leafy = fr.leafy | fr.bloom | fr.mask('stem')
    block = np.where(leafy, A * (0.78 + 0.22 * (1 - T)), block)
    # an object off the glass prints soft: the further it is, the softer its edge
    d = fr.depth
    fin = np.isfinite(d)
    near = np.percentile(d[fin], 5) if fin.any() else 1
    far = np.percentile(d[fin], 95) if fin.any() else 2
    lift = np.zeros_like(A)
    lift[fin] = np.clip((d[fin] - near) / max(far - near, 1e-3), 0, 1)
    lift = cv2.dilate(blur(lift, 3), None)
    b_sharp = blur(block, 0.8 * k)
    b_soft = blur(block, 3.5 * k)
    blk = b_sharp * (1 - 0.5 * lift) + b_soft * 0.5 * lift
    halo = blur(block, 14 * k) * 0.18
    blk = np.clip(np.maximum(blk, halo), 0, 1)
    # the timber's edges let a hair of light through, so the frame reads as pieces, not one blot
    blk = blk * (1 - 0.55 * smooth(blur(fr.tline, 0.6 * k), 0.2, 0.7)) * (1 - 0.35 * smooth(fr.cline, 0.2, 0.6) * 0)
    blk = np.maximum(blk, smooth(fr.cline, 0.15, 0.5) * 0.85)
    # the blue: Prussian, never even: a real sky photograph for the wash, brush strokes across, and the paper's tooth
    wash = 0.55 * blur(photo('sky', H, W), 5 * k) + 0.45 * field(H, W, 260 * k, 71)
    strokes = cv2.GaussianBlur(np.random.default_rng(5).normal(0, 1, (H, W)).astype(np.float32), (0, 0), sigmaX=90 * k, sigmaY=5 * k)
    strokes = strokes / (strokes.std() + 1e-6)
    fib = paper_fibre(H, W, 5)
    deep = np.array(hexrgb('#0e2f5a'), np.float32)
    mid = np.array(hexrgb('#1d4f86'), np.float32)
    light = np.array(hexrgb('#3f73a8'), np.float32)
    v = np.clip(0.45 + 0.22 * wash + 0.07 * strokes + 0.05 * fib, 0, 1)
    blue = np.where(v[..., None] < 0.5, deep + (mid - deep) * (v[..., None] / 0.5), mid + (light - mid) * ((v[..., None] - 0.5) / 0.5))
    white = np.array([0.95, 0.95, 0.92], np.float32)
    # where the object lay the paper stays white, faintly stained blue where a little light got in
    unexposed = white[None, None, :] * (1 - 0.04 * smooth(-fib, 0.5, 2.5))[..., None]
    rgb = blue * (1 - blk[..., None]) + unexposed * blk[..., None]
    coat = coating(H, W)
    if not sheet:
        # a cut-out: the coated paper torn round the object, a brushed margin wide
        mw = CUT_MARGIN if margin_px is None else margin_px
        margin = obj_mask(fr, max(1, int(mw * k)))
        rag = (14 * mw / 40) * k * field(H, W, 60 * k, 77) + 6 * k * field(H, W, 8 * k, 78)
        dist = cv2.distanceTransform((margin < 0.5).astype(np.uint8), cv2.DIST_L2, 5)
        coat = smooth(-dist + rag + 4 * k, -1.5 * k, 1.5 * k) * margin + smooth(-dist + rag, -1.5 * k, 1.5 * k) * (1 - margin)
        coat = np.maximum(coat, margin)
    paper = paper_sheet(H, W, (0.94, 0.93, 0.89), 6)
    rgb = rgb * coat[..., None] + paper * (1 - coat[..., None])
    return np.dstack([rgb, np.ones((H, W), np.float32) if sheet else coat])


# ---- 3. engraving ---------------------------------------------------------------------------------------------
SEPIA = (0.27, 0.17, 0.10)


def form_angle(fr):
    """The way an engraver's lines would run round each surface: across its slope, from the normal pass; 0..180."""
    n = fr.normal
    if n is None:
        return np.full((fr.H, fr.W), 45.0, np.float32)
    ang = np.degrees(np.arctan2(-n[..., 1], n[..., 0]))
    ang = blur(np.cos(np.radians(2 * ang)), 2), blur(np.sin(np.radians(2 * ang)), 2)
    return (np.degrees(np.arctan2(ang[1], ang[0])) / 2) % 180


def oriented_hatch(fr, angle, spacing, length, seed, steps=8, mask=None, **kw):
    """Hatching whose direction follows an angle map, from a few sheets at fixed angles blended where they meet."""
    H, W = fr.H, fr.W
    out = np.zeros((H, W), np.float32)
    wsum = np.zeros((H, W), np.float32)
    for i in range(steps):
        a0 = i * 180 / steps
        diff = np.abs(((angle - a0) + 90) % 180 - 90)
        w = np.clip(1 - diff / (180 / steps), 0, 1)
        if mask is not None:
            w = w * mask
        if w.max() <= 0:
            continue
        out += hatch_layer(H, W, a0 + 90, spacing, length, seed + i, **kw) * w
        wsum += w
    return out / np.maximum(wsum, 1e-6) * (wsum > 0)


def style_engraving(fr, sheet=True):
    H, W, k = fr.H, fr.W, scale_of(fr)
    T = tone(fr)
    dark = 1 - T
    obj = obj_mask(fr)
    ang = form_angle(fr)
    leafy = fr.leafy | fr.bloom
    wood = fr.wood | fr.mask('stem')
    # burin lines: long, even, swelling where the tone is dark
    l1 = oriented_hatch(fr, ang, 5.0 * k, 140 * k, 100, mask=obj, taper=False)
    l2 = hatch_layer(H, W, 35, 4.6 * k, 120 * k, 120, taper=False)
    l3 = hatch_layer(H, W, -40, 3.4 * k, 60 * k, 130, taper=False)

    def swell(h, d0, d1):
        b = blur(h, 0.7 * k)
        b = b / (b.max() + 1e-6)
        thr = 0.62 - 0.4 * smooth(dark, d0, d1)
        return smooth(b, thr - 0.1, thr + 0.1) * smooth(dark, d0 - 0.08, d0 + 0.02)
    wood_f = blur(wood.astype(np.float32), 0.6)
    leaf_f = blur(leafy.astype(np.float32), 0.6)
    lines = combine(swell(l1, 0.3, 1.0) * wood_f, swell(l2, 0.72, 1.0) * wood_f, swell(l3, 0.9, 1.05) * wood_f)
    # leaves: short flicked lines and a stipple of dots in the shade, as an engraver does foliage
    fl = hatch(H, W, 125, 3.2 * k, 7 * k, 140, curl=1.0)
    fl2 = hatch(H, W, 30, 3.2 * k, 6 * k, 141, curl=1.0)
    rng = np.random.default_rng(150)
    dots = (rng.random((H, W)) < 0.02).astype(np.float32)
    dots = smooth(blur(dots, 0.6 * k) * 6, 0.3, 0.8)
    leaf_marks = combine(fl * smooth(dark, 0.3, 0.55), fl2 * smooth(dark, 0.6, 0.8), dots * smooth(dark, 0.2, 0.5) * 0.7) * leaf_f
    sil, cr = edges(fr, crease_deg=55, depth_rel=0.06)
    outline = ink_from_edges(sil > 0.5, np.where(leafy, 0.9, 1.4) * k * depth_weight(fr))
    tl = smooth(fr.tline, 0.2, 0.6) * 0.9
    cable = smooth(fr.cline, 0.1, 0.5) * 0.6
    cover = combine(lines, leaf_marks, outline, tl, cable)
    # the plate printed a little unevenly: ink wiped thinner here and there
    cover = cover * (0.9 + 0.1 * field(H, W, 160 * k, 151))
    # hand colouring, for the plants only: a pale wash of their own colour, laid by brush, not quite in the lines
    col = fr.rgb
    g = col.mean(-1, keepdims=True)
    tint = np.clip(g + (col - g) * 0.85, 0, 1) * 0.55 + 0.45
    # the colour carried out past the leaves' edge, so a brush that strays still lays leaf colour, not black
    lw = blur(leafy.astype(np.float32), 4 * k)[..., None]
    tint = np.where(leafy[..., None], tint, blur(tint * leafy[..., None], 4 * k) / np.maximum(lw, 1e-3))
    tint = np.where(lw > 0.01, tint, 1.0)
    wmask = blur(leafy.astype(np.float32) * fr.alpha, 2.5 * k)
    near_leaf = blur(cv2.dilate(leafy.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(9 * k) | 1, int(9 * k) | 1))).astype(np.float32), 2 * k)
    wmask = smooth(wmask + 0.18 * field(H, W, 40 * k, 160), 0.3, 0.55) * near_leaf
    wmask = shift(wmask, 3 * k, -2 * k)
    tint_s = shift(blur(tint, 3 * k), 3 * k, -2 * k)
    rim = np.clip(wmask - blur(wmask, 3 * k), 0, 1) * 1.3          # pigment gathers at the wash's edge
    wash = 1 - (1 - tint_s) * np.clip(wmask + rim * 0.5, 0, 1)[..., None]
    ink = 1 - (1 - np.array(SEPIA, np.float32)) * cover[..., None]
    M = wash * ink
    out = from_white(M)
    if not sheet:
        return out
    return on_plate(out, H, W)


def on_plate(marks, H, W):
    """Marks printed from a plate on old laid paper: toned edges, foxing, and the plate's pressed rectangle."""
    k = W / 2400
    paper = paper_sheet(H, W, (0.925, 0.87, 0.75), 9, cloud=2.0)
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    edge = np.minimum.reduce([xs, W - xs, ys, H - ys]) / (0.12 * H)
    paper *= (0.9 + 0.1 * np.clip(edge, 0, 1))[..., None]
    rng = np.random.default_rng(91)
    fox = np.zeros((H, W), np.float32)
    for _ in range(int(45 * k * k)):
        x, y, r = rng.uniform(0, W), rng.uniform(0, H), rng.gamma(1.3, 1.4 * k)
        cv2.circle(fox, (int(x), int(y)), max(1, int(r)), float(rng.uniform(0.3, 1)), -1, cv2.LINE_AA)
    fox = blur(fox, 1.5 * k)
    paper = paper * (1 - 0.18 * fox[..., None] * (1 - np.array([0.62, 0.42, 0.25], np.float32)))
    # the plate mark: the paper inside a little smoother and paler, its edge a pressed groove
    m = 0.04
    x0, x1, y0, y1 = m * W, (1 - m) * W, m * H * 1.4, (1 - m * 1.4) * H
    inside = smooth(np.minimum.reduce([xs - x0, x1 - xs, ys - y0, y1 - ys]), -1.5 * k, 1.5 * k)
    groove = np.exp(-(np.minimum.reduce([np.abs(xs - x0), np.abs(xs - x1), np.abs(ys - y0), np.abs(ys - y1)]) / (2.2 * k)) ** 2) * inside.clip(0.2, 1)
    paper = paper * (1 + 0.02 * inside)[..., None] * (1 - 0.07 * groove)[..., None]
    # plate tone: a film of ink left on the plate, inside the mark only
    paper = paper * (1 - 0.03 * inside * (0.6 + 0.4 * field(H, W, 200 * k, 92)))[..., None]
    rgb = marks[..., :3] * marks[..., 3:] + paper * (1 - marks[..., 3:])
    return np.dstack([rgb, np.ones((H, W), np.float32)])


# ---- 4. Japanese woodblock ------------------------------------------------------------------------------------
@lru_cache(maxsize=4)
def wood_grain(H, W, seed=0):
    """The grain of a cherry block printed in its flat colour: a real photograph of bark smeared along the block."""
    im = cv2.imread(os.path.join(HERE, 'textures', 'bark.jpg' if seed % 2 == 0 else 'pine.jpg'), cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255
    im = cv2.rotate(im, cv2.ROTATE_90_CLOCKWISE) if seed % 3 == 1 else im
    im = cv2.resize(im, (max(8, W // 28), H), interpolation=cv2.INTER_AREA)       # crushed along the grain ...
    im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)                     # ... and drawn out again
    im = im - blur(im, 40)
    im = blur(im, 0.8)
    return (im - im.mean()) / (im.std() + 1e-6)


def style_woodblock(fr, sheet=True):
    H, W, k = fr.H, fr.W, scale_of(fr)
    T = tone(fr)
    A = fr.alpha
    fib = paper_fibre(H, W, 13)
    # each colour block: a clean carved shape, printed a hair off true, ink pressed unevenly with the baren
    blocks = []
    wood = (fr.wood | fr.mask('stem')).astype(np.float32) * A
    leafy = (fr.leafy).astype(np.float32) * A
    bloom = fr.bloom.astype(np.float32) * A
    lit_t = clean_shapes(wood * (T > 0.55), 1.0 * k)
    all_t = clean_shapes(wood, 0.8 * k)
    blocks.append((all_t, hexrgb('#e6cfa2'), (2, -1), 1))           # timber, its yellow ochre
    blocks.append((all_t * (1 - lit_t) * smooth(1 - T, 0.35, 0.5) * 0.75, hexrgb('#b39472'), (2, -1), 2))  # its shade, a second block
    # foliage massed as the printmakers did: a light green over all of it, two darker greens over its shade
    mass = clean_shapes(leafy, 2.2 * k, 0.4)
    blocks.append((mass, hexrgb('#9fb36a'), (-2, 1), 3))
    blocks.append((mass * clean_shapes(leafy * (T < 0.62), 1.8 * k), hexrgb('#5c7f4a'), (-1, 2), 4))
    blocks.append((mass * clean_shapes(leafy * (T < 0.35), 1.5 * k), hexrgb('#2f4f3a'), (-2, 2), 5))
    # flowers in a few printers' colours, nearest to their own
    pal = np.array([hexrgb(h) for h in ('#d9667f', '#8b6aa8', '#efe6d0', '#e8b84a', '#c8453a')], np.float32)
    lab = np.argmin(((fr.rgb[..., None, :] - pal[None, None]) ** 2).sum(-1), -1)
    for i, c in enumerate(pal):
        m = bloom * (lab == i)
        if m.sum() > 20:
            blocks.append((clean_shapes(m, 1.2 * k, 0.4), tuple(c), (1, 2), 6 + i))
    M = np.ones((H, W, 3), np.float32)
    for m, col, (dx, dy), seed in blocks:
        m = shift(m, dx * k, dy * k)
        g = wood_grain(H, W, seed)
        press = np.clip(0.86 + 0.07 * g + 0.05 * field(H, W, 70 * k, 200 + seed) + 0.04 * fib, 0, 1)
        # where the baren pressed lightly the paper's tooth stays white
        press *= 0.75 + 0.25 * smooth(fib + 3.2 + 0.8 * field(H, W, 50 * k, 300 + seed), 0, 1.2)
        cov = (m * press)[..., None]
        M = M * (1 - cov * (1 - np.array(col, np.float32)))
    # bokashi: a graded wash at the top of the sheet, as for a sky, wiped on the block by hand
    ys = np.arange(H, dtype=np.float32)[:, None] / H
    sky = smooth(0.3 - ys + 0.008 * field(H, W, 400 * k, 400), 0.0, 0.26) * 0.5
    sky = sky * (1 - blur(obj_mask(fr, int(6 * k)), 4 * k))
    M = M * (1 - sky[..., None] * (1 - np.array(hexrgb('#7f9fbf'), np.float32)))
    # the keyline: sumi, carved, of even weight with the slight wobble of a knife
    sil = np.zeros((H, W), np.float32)
    outer = (clean_shapes(leafy, 5 * k, 0.3) > 0.5).astype(np.uint8)
    n_, lab_, st_, _ = cv2.connectedComponentsWithStats(outer, connectivity=8)
    outer = np.isin(lab_, [i for i in range(1, n_) if st_[i, cv2.CC_STAT_AREA] >= 900 * k * k]).astype(np.float32)
    for m in (all_t, outer):
        e = cv2.morphologyEx((m > 0.5).astype(np.uint8), cv2.MORPH_GRADIENT, None).astype(np.float32)
        sil = np.maximum(sil, e)
    key = ink_from_edges(warp(sil, H, W, 1.0 * k, 50 * k, 410) > 0.3, 1.6 * k)
    key = combine(key, smooth(warp(fr.tline, H, W, 1.0 * k, 50 * k, 410), 0.2, 0.55))
    key = combine(key, smooth(fr.cline, 0.15, 0.5) * 0.7)
    key *= np.clip(0.9 + 0.1 * wood_grain(H, W, 20), 0, 1)
    M = M * (1 - key[..., None] * (1 - np.array(hexrgb('#24201f'), np.float32)))
    out = from_white(M)
    return lay_on(out, (0.95, 0.925, 0.86), 14) if sheet else out


# ---- 5. risograph ---------------------------------------------------------------------------------------------
RISO = {'blue': '#0078bf', 'pink': '#ff48b0', 'yellow': '#ffe800', 'green': '#00a95c', 'orange': '#ff6c2f'}


def halftone(cov, angle, cell, phase=(0.0, 0.0)):
    """Round dots on a turned grid, their area the coverage asked for; soft-edged by a pixel."""
    H, W = cov.shape
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    a = math.radians(angle)
    u = (xs * math.cos(a) + ys * math.sin(a)) / cell + phase[0]
    v = (-xs * math.sin(a) + ys * math.cos(a)) / cell + phase[1]
    fu, fv = u - np.floor(u) - 0.5, v - np.floor(v) - 0.5
    r = np.hypot(fu, fv) * cell                              # px from the dot's centre
    R = np.sqrt(np.clip(cov, 0, 1) / math.pi) * cell * 1.02  # the radius that gives that area
    dots = np.clip(R - r + 0.5, 0, 1)
    # above about 78% the dots join: let the grid close up into solid
    return np.maximum(dots, smooth(cov, 0.8, 0.95))


def separate(rgb, inks):
    """Coverages of a few spot inks that, printed over one another on white, come nearest a colour (multiply)."""
    D = -np.log(np.clip(np.array(inks, np.float32), 0.02, 1))       # (n, 3) density of each ink
    t = -np.log(np.clip(rgb, 0.02, 1)).reshape(-1, 3)               # (N, 3)
    c = np.linalg.lstsq(D.T, t.T, rcond=None)[0].T                   # (N, n)
    for _ in range(4):   # no ink below nothing: refit the others with any negative one held at zero
        c = np.clip(c, 0, None)
        resid = t - c @ D
        c = c + resid @ np.linalg.pinv(D) * 0.5
    return np.clip(c, 0, 1).reshape(rgb.shape[0], rgb.shape[1], len(inks))


def style_riso(fr, sheet=True):
    """Three drums, separated by hand as a riso printer would: the timber on orange, the plants on green, and the
    shade and the line work on blue over both. Coarse dots, a little off register, speckled ink."""
    H, W, k = fr.H, fr.W, scale_of(fr)
    A = fr.alpha
    T = tone(fr)
    dark = 1 - T
    wood = blur((fr.wood | fr.mask('band')).astype(np.float32) * A, 0.7)
    plant = blur((fr.leafy | fr.mask('stem')).astype(np.float32) * A, 0.7)
    bloom = blur(fr.bloom.astype(np.float32) * A, 0.7)
    lines = combine(smooth(fr.tline, 0.15, 0.55), smooth(fr.cline, 0.1, 0.5) * 0.8)
    drums = [
        ('orange', wood * (0.45 + 0.25 * T) + bloom * 0.9, 15, (2.5, -1.5)),
        ('green', plant * (0.55 + 0.35 * smooth(dark, 0.2, 0.8)), 75, (-2.0, 2.0)),
        ('blue', combine(smooth(dark, 0.45, 1.0) * (wood * 0.55 + plant * 0.45)), 45, (0.0, 0.0)),
    ]
    M = np.ones((H, W, 3), np.float32)
    rng = np.random.default_rng(520)
    for i, (ink, cov, ang, (dx, dy)) in enumerate(drums):
        dots = halftone(blur(cov, 1.5 * k), ang, 11.0 * k, (0.13 * i, 0.31 * i))
        if ink == 'blue':
            dots = np.maximum(dots, lines * 0.95)
        dots = shift(dots, dx * k, dy * k)
        # the drum's ink: a fine speckle where it missed the paper, heavier where the drum ran dry
        speck = blur((rng.random((H, W)) > 0.07).astype(np.float32), 0.5 * k)
        dry = smooth(field(H, W, 120 * k, 530 + i), -2.0, 0.0) * 0.25 + 0.75
        band = 0.93 + 0.07 * cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), sigmaX=600 * k, sigmaY=30 * k) * 20
        d = (dots * speck * dry * np.clip(band, 0.8, 1))[..., None]
        M = M * (1 - d * (1 - np.array(hexrgb(RISO[ink]), np.float32))) * (1 - 0.03 * d)
    out = from_white(M)
    return lay_on(out, (0.96, 0.95, 0.92), 18) if sheet else out


# ---- 6. linocut -----------------------------------------------------------------------------------------------
def style_linocut(fr, sheet=False):
    H, W, k = fr.H, fr.W, scale_of(fr)
    T = tone(fr)
    dark = 1 - T
    obj = fr.alpha
    leafy = fr.leafy | fr.bloom
    wood = fr.wood | fr.mask('stem')
    # the block: black where the shade is, the keyline left standing round every piece
    sil, cr = edges(fr, crease_deg=55, depth_rel=0.06)
    key = ink_from_edges(warp(sil, H, W, 1.6 * k, 40 * k, 600) > 0.3, 3.2 * k * depth_weight(fr))
    key = combine(key, smooth(blur(warp(fr.tline, H, W, 1.6 * k, 40 * k, 600), 1.0 * k), 0.08, 0.3))
    key = combine(key, smooth(fr.cline, 0.1, 0.4))
    shade = smooth(blur(dark, 1.2 * k) + 0.08 * field(H, W, 30 * k, 601), 0.6, 0.68) * obj
    # carving: where it is half lit the gouge cuts long marks out of the black, more and wider as the light grows
    g1 = hatch(H, W, 70, 7.0 * k, 26 * k, 610)
    g1 = smooth(blur(g1, 1.0 * k) / 0.35, 0.25, 0.6)
    cut_w = smooth(dark, 0.85, 0.5)
    carved = smooth(g1 - (1 - cut_w), 0.0, 0.25) * wood
    # in the foliage, short V-gouge flicks
    f1 = hatch(H, W, 115, 6.0 * k, 9 * k, 620, curl=1.2)
    f1 = smooth(blur(f1, 0.9 * k) / 0.35, 0.25, 0.6)
    leaf_black = smooth(blur(leafy.astype(np.float32), 1.2 * k), 0.4, 0.6) * smooth(dark, 0.42, 0.55)
    leaf_cut = smooth(f1 - smooth(dark, 0.95, 0.5), 0.0, 0.25)
    black = np.maximum(shade * (1 - carved), leaf_black * (1 - leaf_cut))
    black = combine(black, key)
    # the edge of a cut is never a printer's straight line
    black = smooth(blur(black, 0.8 * k) + 0.12 * field(H, W, 4 * k, 630), 0.4, 0.6)
    # chatter: a few ridges of the cleared ground the gouge left standing near the work
    near = blur(obj_mask(fr, int(26 * k)), 8 * k) * (1 - obj_mask(fr, int(6 * k)))
    ch = hatch(H, W, 8, 10 * k, 22 * k, 640)
    ch = smooth(blur(ch, 1.4 * k) / 0.3, 0.4, 0.7) * smooth(field(H, W, 50 * k, 641), 1.2, 1.8) * near
    black = combine(black, ch * 0.5 * 0)
    # rolled ink: salt of paper showing through the black
    fib = paper_fibre(H, W, 23)
    black *= smooth(fib + 2.2 + 0.7 * field(H, W, 30 * k, 650), 0, 0.6)
    rgb, a = ink_rgba((0.06, 0.06, 0.065), black)
    out = np.dstack([rgb, a])
    return lay_on(out, (0.95, 0.94, 0.91), 24) if sheet else out


# ---- 7. graphite ----------------------------------------------------------------------------------------------
def construction(fr, k):
    """A draughtsman's construction: the timber's straight edges carried on past their ends, and the eye level."""
    H, W = fr.H, fr.W
    out = np.zeros((H, W), np.uint8)
    tl = (fr.tline > 0.35).astype(np.uint8) * 255
    segs = cv2.HoughLinesP(tl, 1, np.pi / 360, threshold=int(60 * k), minLineLength=int(70 * k), maxLineGap=int(4 * k))
    rng = np.random.default_rng(700)
    if segs is not None:
        segs = segs.reshape(-1, 4)
        ln = np.hypot(segs[:, 2] - segs[:, 0], segs[:, 3] - segs[:, 1])
        for (x0, y0, x1, y1), L in sorted(zip(segs, ln), key=lambda s: -s[1])[:70]:
            ux, uy = (x1 - x0) / L, (y1 - y0) / L
            e0, e1 = rng.uniform(0.15, 0.6) * L, rng.uniform(0.15, 0.6) * L
            p0 = (int(x0 - ux * e0), int(y0 - uy * e0))
            p1 = (int(x1 + ux * e1), int(y1 + uy * e1))
            cv2.line(out, p0, p1, int(rng.uniform(90, 180)), max(1, int(round(k))), cv2.LINE_AA)
    # eye level: the camera stands 3.4 m up looking a little down; the horizon crosses above the middle
    cam = getattr(fr, 'camera', None)
    hy = int(H * 0.449)
    if cam:
        eye, at = np.array(cam['eye']), np.array(cam['at'])
        pitch = math.atan2(at[1] - eye[1], math.hypot(at[0] - eye[0], at[2] - eye[2]))
        hy = int(H / 2 + math.tan(pitch) / math.tan(math.radians(cam['fovDeg'] / 2)) * H / 2)
    x = 0
    while x < W:
        L = int(rng.uniform(300, 900) * k)
        cv2.line(out, (x, hy + int(rng.normal(0, 1))), (min(W, x + L), hy + int(rng.normal(0, 1.5))), int(rng.uniform(80, 150)), max(1, int(round(k))), cv2.LINE_AA)
        x += L + int(rng.uniform(-20, 40) * k)
    return blur(out.astype(np.float32) / 255, 0.6 * k)


def style_graphite(fr, sheet=False):
    H, W, k = fr.H, fr.W, scale_of(fr)
    T = tone(fr)
    dark = 1 - T
    obj = blur(fr.alpha, 0.8)
    fib = paper_fibre(H, W, 29)
    tooth = smooth(fib, -1.2, 1.4)          # graphite catches the paper's peaks first
    # soft pencil strokes, laid by a right hand at one angle, then crossed where it is darker
    s1 = blur(hatch(H, W, 52, 3.0 * k, 34 * k, 710, curl=0.6), 0.6 * k)
    s2 = blur(hatch(H, W, -15, 3.2 * k, 30 * k, 711, curl=0.6), 0.6 * k)
    tone1 = smooth(dark, 0.25, 0.75) * obj
    tone2 = smooth(dark, 0.6, 0.95) * obj
    strokes = combine(s1 * 1.6 * tone1, s2 * 1.4 * tone2)
    # rubbed with a finger: a smudge that does not keep to the lines
    smudge = blur(dark * fr.alpha, 6 * k) * 0.32 + blur(dark * fr.alpha, 18 * k) * 0.08
    cover = combine(strokes * (0.45 + 0.55 * tooth), smudge * (0.6 + 0.4 * tooth))
    # outlines: drawn twice, never quite on top of each other
    sil, cr = edges(fr, crease_deg=50, depth_rel=0.05)
    e = np.maximum(sil, cr * 0.8)
    w = 1.25 * k * depth_weight(fr)
    o1 = ink_from_edges(warp(e, H, W, 1.6 * k, 80 * k, 720) > 0.3, w) * 0.75
    o2 = ink_from_edges(warp(e, H, W, 1.6 * k, 80 * k, 725) > 0.3, w * 0.8) * 0.45
    t1 = smooth(warp(fr.tline, H, W, 1.6 * k, 80 * k, 720), 0.15, 0.6) * 0.7
    cb = smooth(fr.cline, 0.1, 0.5) * 0.4
    lines = combine(o1, o2, t1, cb) * (0.6 + 0.4 * tooth)
    cons = construction(fr, k) * 0.32 * (0.5 + 0.5 * tooth)
    cover = combine(cover, lines, cons)
    rgb, a = ink_rgba((0.19, 0.19, 0.21), cover)
    # graphite shines a little where it is heavy: a cooler, lighter grey there
    rgb = rgb + (np.array([0.06, 0.06, 0.08], np.float32) * smooth(cover, 0.6, 1.0)[..., None])
    out = np.dstack([rgb, a])
    return lay_on(out, (0.965, 0.96, 0.94), 30) if sheet else out


# ---- 8. cut paper ---------------------------------------------------------------------------------------------
def style_cutpaper(fr, sheet=False):
    H, W, k = fr.H, fr.W, scale_of(fr)
    T = tone(fr)
    A = fr.alpha
    pieces = []          # (mask, colour, fibre seed)
    wood = (fr.wood).astype(np.float32) * A
    lit = clean_shapes(wood * (T > 0.5), 1.0 * k)
    allw = clean_shapes(wood, 0.8 * k)
    pieces.append((allw * (1 - lit), hexrgb('#9c6b43'), 801))
    pieces.append((allw * lit, hexrgb('#c99a64'), 802))
    gl = fr.glass
    if gl.any():
        pieces.append((clean_shapes(gl.astype(np.float32) * A, 0.8 * k) * (1 - lit * 0), hexrgb('#aebfc4'), 807))
    stem = clean_shapes(fr.mask('stem').astype(np.float32) * A, 0.7 * k)
    pieces.append((stem, hexrgb('#6b4a35'), 803))
    leafy = fr.leafy.astype(np.float32) * A
    lv = clean_shapes(leafy, 1.3 * k, 0.45)
    pieces.append((lv * clean_shapes(leafy * (T >= 0.62), 1.2 * k), hexrgb('#8fae5a'), 804))
    pieces.append((lv * clean_shapes(leafy * (T < 0.62) * (T >= 0.34), 1.2 * k), hexrgb('#5b8045'), 805))
    pieces.append((lv * clean_shapes(leafy * (T < 0.34), 1.2 * k), hexrgb('#34533a'), 806))
    pal = np.array([hexrgb(h) for h in ('#e07a92', '#8c6fb3', '#f3ead6', '#f0c24f', '#d0503f')], np.float32)
    bloom = fr.bloom.astype(np.float32) * A
    lab = np.argmin(((fr.rgb[..., None, :] - pal[None, None]) ** 2).sum(-1), -1)
    for i, c in enumerate(pal):
        m = bloom * (lab == i)
        if m.sum() > 10:
            pieces.append((clean_shapes(m, 0.9 * k, 0.4), tuple(c), 810 + i))
    rgb = np.zeros((H, W, 3), np.float32)
    a = np.zeros((H, W), np.float32)
    for m, c, seed in pieces:
        f = paper_fibre(H, W, 3)
        f = np.roll(f, (seed * 37) % H, 0)   # each paper its own patch of fibre
        piece = np.array(c, np.float32)[None, None, :] * (1 + 0.035 * f)[..., None]
        rgb, a = over(rgb, a, piece, m)
    # thread for the training lines
    th = smooth(fr.cline, 0.15, 0.5) * 0.85
    rgb, a = over(rgb, a, np.full((H, W, 3), 0.25, np.float32), th)
    # a hair of shadow under every piece that lies over another, and under the whole on the ground
    d = fr.depth.copy()
    d[~np.isfinite(d)] = 1e4
    dx, dy = 3.0 * k, 4.0 * k
    ds = cv2.warpAffine(d, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), flags=cv2.INTER_NEAREST, borderValue=1e4)
    sh = (ds < d * 0.985).astype(np.float32)
    sh = blur(sh, 1.6 * k) * 0.42
    rgb = rgb * (1 - sh * a)[..., None]
    # on the ground: the shadow of the whole, laid under it
    ga = blur(shift(a, dx * 1.2, dy * 1.2), 2.2 * k) * 0.38
    out_rgb, out_a = over(np.zeros((H, W, 3), np.float32), ga, rgb, a)
    out = np.dstack([out_rgb, out_a])
    return lay_on(out, (0.96, 0.95, 0.92), 31) if sheet else out


# ---- 9. stipple (the website's field) -------------------------------------------------------------------------
def stipple_source(fr):
    """What the stipple field is given for the Bower: the website's kind of plate, line work in grey on white with
    one coloured place. The timber as graphite (its edges and its shade), the plants in their own colour."""
    H, W, k = fr.H, fr.W, scale_of(fr)
    T = tone(fr)
    dark = 1 - T
    wood = (fr.wood | fr.mask('band')).astype(np.float32) * fr.alpha
    lines = combine(smooth(fr.tline, 0.15, 0.55), smooth(fr.cline, 0.1, 0.5) * 0.6)
    grey = combine(wood * (0.015 + 0.07 * smooth(dark, 0.3, 1.0)), lines * 0.45)
    img = np.ones((H, W, 3), np.float32) * (1 - grey[..., None])
    plant = ((fr.leafy | fr.bloom | fr.mask('stem')).astype(np.float32) * fr.alpha)[..., None]
    img = img * (1 - plant) + fr.rgb * plant
    return img


def style_stipple(fr, sheet=False, t=0.0, progress=1.0, scale=None):
    img = stipple_source(fr)
    out = stipple(img, progress=progress, t=t, scale=scale if scale else 2.4 * scale_of(fr))
    return lay_on(out, (0.965, 0.955, 0.93)) if sheet else out


STYLES = {'pen': style_pen, 'cyanotype': style_cyanotype, 'engraving': style_engraving, 'woodblock': style_woodblock,
          'riso': style_riso, 'linocut': style_linocut, 'graphite': style_graphite, 'cutpaper': style_cutpaper,
          'stipple': style_stipple}
# whether a style is a sheet of its own (its paper is part of it) or marks laid on whatever paper the reel has
SHEETS = {'cyanotype': True, 'engraving': True, 'woodblock': False, 'riso': False}


# ------------------------------------------------------------------------------------------------------ running
KEY_FRAMES = [0, 51, 96, 122, 141, 150]


def run_style(passes, style, frames=None, out=None, sheet=None, t_per_frame=1 / 30, partial_meta=False):
    """Style frames of a passes folder into <out>/frames/NNNN.png; meta.json beside them once every frame is there."""
    meta = load_passes(passes)
    names = [f['file'] for f in meta['frames']]
    if frames is not None:
        names = [n for n in names if int(n[:4]) in frames]
    out = out or os.path.join(HERE, 'out', 'styles', style)
    fn = STYLES[style]
    sheet = SHEETS.get(style, False) if sheet is None else sheet
    import time
    for n in names:
        t0 = time.time()
        fr = Frame(passes, n, meta['legend'])
        fr.camera = meta['camera']
        kw = {'t': int(n[:4]) * t_per_frame} if style == 'stipple' else {}
        rgba = fn(fr, sheet=sheet, **kw)
        save_rgba(os.path.join(out, 'frames', n), rgba)
        print('  %s %s %.1f s' % (style, n, time.time() - t0), flush=True)
    have = sorted(f for f in os.listdir(os.path.join(out, 'frames')) if f.endswith('.png'))
    full = len(meta['frames'])
    if len(have) < full and partial_meta:
        H, W = meta['height'], meta['width']
        json.dump({'frames': full, 'frame_count': full, 'complete': False, 'partial': [int(f[:4]) for f in have],
                   'width': W, 'height': H, 'scale': max(W, H) / 2400.0,
                   'background': 'alpha (%s)' % ('its own sheet of paper, opaque' if sheet else 'marks on a clear ground'),
                   'style': style, 'made_from': os.path.relpath(passes, HERE).replace(os.sep, '/'),
                   'frames_note': 'only the frames listed in "partial" exist; a reel must hold on those (film "holds")'},
                  open(os.path.join(out, 'meta.json'), 'w'), indent=1)
    if len(have) == full:
        H, W = meta['height'], meta['width']
        json.dump({'frames': full, 'frame_count': full, 'width': W, 'height': H, 'scale': max(W, H) / 2400.0,
                   'background': 'alpha (%s)' % ('its own sheet of paper, opaque' if sheet else 'marks on a clear ground'),
                   'style': style, 'made_from': os.path.relpath(passes, HERE).replace(os.sep, '/'),
                   'frames_note': 'registered pixel for pixel to the passes\' beauty frames; frames/frames.json of the source set gives days'},
                  open(os.path.join(out, 'meta.json'), 'w'), indent=1)
    return out


def _thumb(path, w, ground=(236, 233, 226)):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im is None:
        return None
    im = im.astype(np.float32)
    a = im[..., 3:4] / 255 if im.shape[2] == 4 else 1
    rgb = im[..., :3] * a + np.array(ground[::-1], np.float32) * (1 - a)
    return rgb, (cv2.resize(rgb, (w, int(round(im.shape[0] * w / im.shape[1]))), interpolation=cv2.INTER_AREA))


def make_sheet(out=None, styles=None, crop=(1010, 560, 400, 400), frames=(0, 96, 150)):
    """One row a style: bare, mid-growth, fully grown, and a 1:1 crop of the grown frame (the marks themselves);
    then the stipple reveals, four frames each."""
    base = os.path.join(HERE, 'out', 'styles')
    out = out or os.path.join(base, 'sheet.jpg')
    styles = styles or [s for s in STYLES if os.path.isdir(os.path.join(base, s, 'frames'))]
    TW, pad, lab = 600, 12, 30
    rows = []
    font = cv2.FONT_HERSHEY_SIMPLEX
    for s in ['(beauty)'] + styles:
        cells = []
        for f in frames:
            p = os.path.join(HERE, 'out', 'growth', 'six-bay-meadow-v2-rising', 'frames', '%04d.png' % f) if s == '(beauty)' else os.path.join(base, s, 'frames', '%04d.png' % f)
            r = _thumb(p, TW)
            cells.append(r[1] if r else np.full((400, TW, 3), 200, np.float32))
        p = os.path.join(HERE, 'out', 'growth', 'six-bay-meadow-v2-rising', 'frames', '0150.png') if s == '(beauty)' else os.path.join(base, s, 'frames', '0150.png')
        r = _thumb(p, TW)
        x, y, w, h = crop
        cells.append(r[0][y:y + h, x:x + w] if r else np.full((400, 400, 3), 200, np.float32))
        hh = max(c.shape[0] for c in cells)
        row = np.full((hh + lab, sum(c.shape[1] for c in cells) + pad * (len(cells) + 1), 3), 250, np.uint8)
        xx = pad
        for c in cells:
            row[lab:lab + c.shape[0], xx:xx + c.shape[1]] = np.clip(c, 0, 255).astype(np.uint8)
            xx += c.shape[1] + pad
        cv2.putText(row, s + '   bare | mid-growth (0096) | grown (0150) | 1:1 detail', (pad, 22), font, 0.7, (40, 40, 40), 1, cv2.LINE_AA)
        rows.append(row)
    rv = os.path.join(base, 'stipple-reveal')
    for name, idx in (('bower', (6, 14, 24, 74)), ('photo', (6, 14, 24, 74)), ('bower-leaving', (30, 40, 46, 54))):
        cells = []
        for i in idx:
            r = _thumb(os.path.join(rv, name, '%04d.png' % i), 225)
            if r:
                cells.append(r[1])
        if not cells:
            continue
        row = np.full((cells[0].shape[0] + lab, rows[0].shape[1], 3), 250, np.uint8)
        xx = pad
        for c in cells:
            row[lab:lab + c.shape[0], xx:xx + c.shape[1]] = np.clip(c, 0, 255).astype(np.uint8)
            xx += c.shape[1] + pad
        cv2.putText(row, 'stipple reveal: %s, frames %s at 30 fps' % (name, ', '.join(map(str, idx))), (pad, 22), font, 0.7, (40, 40, 40), 1, cv2.LINE_AA)
        rows.append(row)
    Wd = max(r.shape[1] for r in rows)
    rows = [np.pad(r, ((0, 0), (0, Wd - r.shape[1]), (0, 0)), constant_values=250) for r in rows]
    cv2.imwrite(out, np.clip(np.vstack(rows), 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])
    return out


LENS = dict(
    aperture=110.0,     # blur, px at 1080 wide, per dioptre away from focus: radius = aperture * |1/d - 1/focus|
    max_blur=22.0,      # px at 1080 wide: no more than this, however near or far
    haze_m=95.0,        # metres over which the air takes 63% of its full paleness
    haze=0.5,           # the most the air can pale a thing (the far tree line, the sky is given sky_haze)
    sky_haze=0.18,
    haze_rgb=(232, 236, 238),
    grain=2.2,          # grey levels of film grain, finest scale, a new grain each frame
    vignette=0.11,      # how much the corners darken
)


def _decode_depth(path, rng=256.0):
    d = cv2.imread(path, cv2.IMREAD_UNCHANGED).astype(np.float64)
    m = (d[..., 2] * 65536 + d[..., 1] * 256 + d[..., 0]) / 16777215 * rng
    if d.shape[2] == 4:
        m[d[..., 3] == 0] = rng
    return m.astype(np.float32)


def lens(rgb, depth, focus, index=0, **opt):
    """A camera's lens and air on a drawn frame, from its depth pass (metres along the camera's axis).

    rgb     H x W x 3 float, 0..255, the beauty pass laid on its paper
    depth   H x W float, metres (the far sky about 240)
    focus   metres from the lens that are sharp
    index   the frame's number: the grain is new each frame, the same each time the frame is made
    opt     LENS's keys, to change any of them

    Depth of field is drawn in layers by how far from focus each pixel is (soft bins, so nothing jumps between them as
    the camera moves), far to near: a layer behind the focus is blurred with its holes (where something nearer hides
    it) filled from round them, so no halo of what is further still shows round a sharp thing in front; a layer in
    front of the focus is blurred over what is behind it, as a near grass blade is. Then haze by distance, a fine grain
    and a slight darkening of the corners."""
    o = dict(LENS, **opt)
    H, W = depth.shape
    k = W / 1080.0
    d = np.maximum(depth, 0.05)
    sky = depth > 225
    # the air: paler and a little cooler with distance
    h = o['haze'] * (1 - np.exp(-d / o['haze_m']))
    h[sky] = o['sky_haze']
    rgb = rgb * (1 - h[..., None]) + np.array(o['haze_rgb'][::-1], np.float32) * h[..., None]
    # signed blur: + nearer than focus, - further
    c = np.clip(o['aperture'] * k * (1 / d - 1 / focus), -o['max_blur'] * k, o['max_blur'] * k).astype(np.float32)
    # layers closer together near the focus, where a small change of blur shows, and wider apart far from it
    def ladder(top):
        out_, v = [0.0], 0.0
        while v < top:
            v += max(1.5 * k, 0.3 * v)
            out_.append(v)
        return out_
    centres = np.array(sorted(set([-v for v in ladder(-c.min())] + ladder(c.max()))), np.float32)
    # the layers are worked at half size (blur hides it), and what is in focus gets its full-size detail back after
    full_rgb, full_c, FH, FW = rgb, c, H, W
    H, W = H // 2, W // 2
    rgb = cv2.resize(full_rgb, (W, H), interpolation=cv2.INTER_AREA)
    c = cv2.resize(full_c, (W, H), interpolation=cv2.INTER_AREA) / 2
    centres = centres / 2
    pos = np.interp(c, centres, np.arange(len(centres))).astype(np.float32)
    out = np.zeros_like(rgb)
    done_a = np.zeros((H, W), np.float32)

    def blur(img, sig):
        if sig < 0.6:
            return img
        f = 1 if sig < 2.5 else 2 if sig < 8 else 4
        if f == 1:
            return cv2.GaussianBlur(img, (0, 0), sig)
        small = cv2.resize(img, (W // f, H // f), interpolation=cv2.INTER_AREA)
        small = cv2.GaussianBlur(small, (0, 0), sig / f)
        return cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)

    for li, cc in enumerate(centres):                    # far (most negative) first
        w = np.clip(1 - np.abs(pos - li), 0, 1)
        if not w.any():
            continue
        sig = abs(float(cc)) / 2.0
        if cc < 0:
            # behind the focus: fill where nearer things hide it, from round about
            nearer = (pos > li + 1).astype(np.float32)
            bw = blur(w, sig)
            bk = blur(np.clip(w + nearer, 0, 1), sig)
            col = blur(rgb * w[..., None], sig) / np.maximum(bw, 1e-4)[..., None]
            a = np.clip(bw / np.maximum(bk, 1e-4), 0, 1) * (bk > 1e-3)
        else:
            a = blur(w, sig)
            col = blur(rgb * w[..., None], sig) / np.maximum(a, 1e-4)[..., None]
        out = col * a[..., None] + out * (1 - a[..., None])
        done_a = a + done_a * (1 - a)
    out = out / np.maximum(done_a, 1e-4)[..., None] * (done_a > 1e-4)[..., None] + rgb * (done_a <= 1e-4)[..., None]
    H, W = FH, FW
    up = lambda a: cv2.resize(a, (W, H), interpolation=cv2.INTER_LINEAR)
    detail = full_rgb - up(rgb)
    keep = np.clip(1.6 - np.abs(full_c) / (1.6 * k), 0, 1)
    out = up(out) + detail * keep[..., None]
    # a fine grain, new each frame, strongest in the middle tones
    r = np.random.default_rng(1000 + index)
    g = cv2.GaussianBlur(r.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 0.6 * k)
    lum = out.mean(axis=2) / 255
    out = out + (o['grain'] * 2.2 * g * (0.4 + 2.4 * lum * (1 - lum)))[..., None]
    # the corners a little darker
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    rr = ((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2
    out = out * (1 - o['vignette'] * np.clip(rr / 2, 0, 1) ** 1.5)[..., None]
    return np.clip(out, 0, 255)


def lens_move(raw, outdir, name, quality=94, chunk=False):
    """A move drawn with --passes=beauty,depth (moves.mjs) through the lens: focus per frame from its move.json.
    With chunk, each pass frame is deleted once it is through and no film is made yet: a long move can then be drawn
    and lensed a stretch at a time (moves.mjs --from --to) without its passes ever all being on disk."""
    import time
    mv = json.load(open(os.path.join(raw, 'move.json')))
    os.makedirs(os.path.join(outdir, 'frames'), exist_ok=True)
    g = np.array(STUDIO_PAPER[::-1], np.float32)
    t0 = time.time()
    files = sorted(os.listdir(os.path.join(raw, 'beauty')))
    for n, f in enumerate(files):
        i = int(f[:4])
        im = cv2.imread(os.path.join(raw, 'beauty', f), cv2.IMREAD_UNCHANGED).astype(np.float32)
        if im.shape[2] == 4:
            a = im[..., 3:] / 255
            im = im[..., :3] * a + g * (1 - a)
        depth = _decode_depth(os.path.join(raw, 'depth', f))
        focus = mv['frames'][i].get('focus', 12.0)
        res = lens(im, depth, focus, i, **(mv.get('move') or {}).get('lens', {}))
        dst = os.path.join(outdir, 'frames', f[:4] + '.jpg')
        if not cv2.imwrite(dst, res.astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, quality]):
            if os.path.exists(dst):
                os.remove(dst)
            raise IOError('could not write %s (disk full?)' % dst)
        if chunk:
            os.remove(os.path.join(raw, 'beauty', f))
            os.remove(os.path.join(raw, 'depth', f))
        if n % 60 == 0:
            print('  lens %s %s, focus %.1f m, %.2f s a frame' % (name, f[:4], focus, (time.time() - t0) / (n + 1)), flush=True)
    import shutil
    shutil.copy(os.path.join(raw, 'move.json'), os.path.join(outdir, 'move.json'))
    if not chunk:
        move_film(name)


STUDIO_PAPER = (253, 252, 249)     # the studio's paper, #fdfcf9 (drawings-in-code/studio/src/paper.ts)


def move_film(name, mp4=True, frames_dir=None, n_sheet=12):
    """A camera move drawn by drawings-in-code/pipeline/moves.mjs into out/moves/<name>/frames/: the frames laid on
    the studio's paper and encoded beside them as <name>.mp4, and a contact sheet of n_sheet frames in
    out/moves/sheet-<name>.jpg (each labelled with its frame and second)."""
    base = os.path.join(HERE, 'out', 'moves')
    d = frames_dir or os.path.join(base, name, 'frames')
    if mp4:
        encode_mp4(d, os.path.join(base, name, name + '.mp4'), ground=STUDIO_PAPER)
    files = sorted(f for f in os.listdir(d) if f.endswith(('.png', '.jpg')))
    pick = [files[int(round(i * (len(files) - 1) / (n_sheet - 1)))] for i in range(n_sheet)]
    TW, pad = 270, 6
    g = np.array(STUDIO_PAPER[::-1], np.float32)
    cells = []
    for f in pick:
        im = cv2.imread(os.path.join(d, f), cv2.IMREAD_UNCHANGED).astype(np.float32)
        h = int(round(im.shape[0] * TW / im.shape[1]))
        im = cv2.resize(im, (TW, h), interpolation=cv2.INTER_AREA)
        a = im[..., 3:] / 255 if im.shape[2] == 4 else 1
        c = np.clip(im[..., :3] * a + g * (1 - a), 0, 255).astype(np.uint8)
        c = cv2.copyMakeBorder(c, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=(60, 60, 60))
        cv2.putText(c, '%s  %.1f s' % (f[:4], int(f[:4]) / 30), (pad + 6, pad + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (90, 40, 40), 1, cv2.LINE_AA)
        cells.append(c)
    half = n_sheet // 2
    sheet = np.vstack([np.hstack(cells[:half]), np.hstack(cells[half:])])
    out = os.path.join(base, 'sheet-%s.jpg' % name)
    cv2.imwrite(out, sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(out)


BUILDING_STYLES = ['pen', 'cyanotype', 'cutpaper', 'stipple', 'riso', 'graphite']


def style_building(b, view='portrait'):
    """A street building's passes, with plants and without, in the keeper styles, as registered RGBA cut-outs:
    out/buildings/<b>/styled/<style>.png and <style>-bare.png."""
    out = os.path.join(HERE, 'out', 'buildings', b, 'styled')
    os.makedirs(out, exist_ok=True)
    for suffix in ('', '-bare'):
        d = os.path.join(HERE, 'out', 'passes', '%s-%s%s' % (b, view, suffix))
        meta = load_passes(d)
        for s in BUILDING_STYLES:
            import time
            t0 = time.time()
            fr = Frame(d, '0000.png', meta['legend'])
            fr.camera = meta['camera']
            rgba = STYLES[s](fr, sheet=False)
            save_rgba(os.path.join(out, s + suffix + '.png'), rgba)
            print('  %s %s%s %.1f s' % (b, s, suffix, time.time() - t0), flush=True)


def building_sheet(buildings=('clt-block', 'banyan'), view='portrait'):
    """One row a building and a state (with plants, bare): the Blender render, then each style."""
    base = os.path.join(HERE, 'out', 'buildings')
    TW, pad, lab = 300, 10, 28
    rows = []
    font = cv2.FONT_HERSHEY_SIMPLEX
    for b in buildings:
        for suffix in ('', '-bare'):
            cells = [(os.path.join(base, b, '%s-%s%s.png' % (b, view, suffix)), 'Blender render')]
            cells += [(os.path.join(base, b, 'styled', s + suffix + '.png'), s) for s in BUILDING_STYLES]
            ims = []
            for p, name in cells:
                r = _thumb(p, TW)
                ims.append((r[1] if r else np.full((533, TW, 3), 200, np.float32), name))
            hh = max(i.shape[0] for i, _ in ims)
            row = np.full((hh + lab, len(ims) * (TW + pad) + pad, 3), 250, np.uint8)
            for j, (im, name) in enumerate(ims):
                x = pad + j * (TW + pad)
                row[lab:lab + im.shape[0], x:x + TW] = np.clip(im, 0, 255).astype(np.uint8)
                cv2.putText(row, name, (x, 20), font, 0.55, (40, 40, 40), 1, cv2.LINE_AA)
            cv2.putText(row, '%s %s' % (b, 'bare' if suffix else 'with plants'), (pad, hh + lab - 8), font, 0.6, (120, 40, 40), 1, cv2.LINE_AA)
            rows.append(row)
    out = os.path.join(base, 'styled-sheet.jpg')
    cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(out)


def main(argv):
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__)
        return
    opts = {a[2:].split('=')[0]: (a.split('=', 1)[1] if '=' in a else True) for a in argv if a.startswith('--')}
    if 'margin' in opts:
        global CUT_MARGIN
        CUT_MARGIN = float(opts['margin'])
    pos = [a for a in argv if not a.startswith('--')]
    if pos[0] == 'sheet':
        print(make_sheet())
        return
    if pos[0] == 'lens':
        # styles.py lens <move name> [--raw=<passes folder>] [--keep-raw]: out/moves/<name>/raw (beauty, depth) through
        # the lens into out/moves/<name>/frames as JPEG, then the mp4 and the contact sheet. --chunk: only the frames
        # there now, each pass frame deleted once through, no film (run once more without it at the end)
        name = pos[1]
        raw = os.path.join(HERE, opts['raw']) if 'raw' in opts else os.path.join(HERE, 'out', 'moves', name, 'raw')
        lens_move(raw, os.path.join(HERE, 'out', 'moves', name), name, chunk='chunk' in opts)
        if 'keep-raw' not in opts and 'chunk' not in opts:
            import shutil
            shutil.rmtree(raw)
        return
    if pos[0] == 'move':
        for name in pos[1:]:
            move_film(name, mp4='no-mp4' not in opts)
        return
    if pos[0] == 'building':
        for b in pos[1:]:
            style_building(b)
        building_sheet()
        return
    if pos[0] == 'reveal':
        reveal_tests()
        return
    passes, style = pos[0], pos[1]
    frames = None if opts.get('all') else ([int(x) for x in opts['frames'].split(',')] if 'frames' in opts else KEY_FRAMES)
    for s in (STYLES if style == 'all' else style.split(',')):
        run_style(passes, s, frames, opts.get('out') if style != 'all' and ',' not in style else None,
                  sheet=False if 'cut' in opts else (None if 'sheet' not in opts else True), partial_meta='partial-meta' in opts)


if __name__ == '__main__':
    main(sys.argv[1:])
