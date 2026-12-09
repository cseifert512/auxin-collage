"""Leaf silhouettes drawn in code (numpy), for the grown planting's leaf cards: an alpha with a midrib and veins.

The exporter's leaf cards span the blade with UV 0..1, the tip at v = 1 (export_growth.mjs). Compound leaves (wisteria,
rose, the clematises, akebia) get one card for the whole leaf, so their picture is the whole leaf: leaflets on a stalk.
Nothing here is a photograph or a downloaded texture.
"""
import math

import numpy as np

N = 256


def _blade(u, v, width=0.42, tip=1.0, base=0.18):
    """Signed inside test for one ovate blade over u (-0.5..0.5 across), v (0..1 along). Returns 0..1 coverage."""
    t = np.clip(v, 0, 1)
    half = width * np.power(np.sin(np.pi * np.power(t, 0.75)), 0.85) * (1 - base * (1 - t))
    d = half - np.abs(u)
    return np.clip(d * N * 0.9 + 0.5, 0, 1) * (v > 0) * (v < tip)


def _veins(u, v, w):
    """Darker midrib and side veins, as a multiplier near 1."""
    mid = np.exp(-(u / 0.012) ** 2)
    side = np.abs(np.sin((v * 9.0 - np.abs(u) * 7.0) * np.pi))
    side = np.exp(-(1 - side) ** 2 / 0.004) * (np.abs(u) < w)
    return 1.0 - 0.28 * mid - 0.10 * side


def ovate():
    y, x = np.mgrid[0:N, 0:N] / (N - 1.0)
    u, v = x - 0.5, y
    a = _blade(u, v)
    shade = _veins(u, v, 0.4)
    return a, shade


def pinnate(pairs=3):
    """Leaflets in pairs along a rachis and one at the tip (wisteria, rose, clematis)."""
    y, x = np.mgrid[0:N, 0:N] / (N - 1.0)
    u, v = x - 0.5, y
    a = np.zeros_like(u)
    shade = np.ones_like(u)
    rach = (np.abs(u) < 0.012) * (v < 0.82)
    a = np.maximum(a, rach.astype(float))
    for k in range(pairs):
        vc = 0.15 + k * (0.62 / pairs)
        for s in (-1, 1):
            # a leaflet leaning out at 50 degrees from the rachis
            ang = math.radians(55) * s
            du, dv = u, v - vc
            lu = du * math.cos(ang) - dv * math.sin(ang)
            lv = du * math.sin(ang) + dv * math.cos(ang)
            # its own frame: along = |lu| outward
            along = (lu * s) / 0.30
            across = lv / 0.30
            b = _blade(across, along, width=0.32)
            a = np.maximum(a, b)
            shade = np.minimum(shade, np.where(b > 0, _veins(across, along, 0.3), 1))
    tipb = _blade((u) / 0.34, (v - 0.68) / 0.32, width=0.34)
    a = np.maximum(a, tipb)
    return a, shade


def palmate(n=5):
    """Five leaflets from one point (akebia)."""
    y, x = np.mgrid[0:N, 0:N] / (N - 1.0)
    u, v = x - 0.5, y - 0.12
    a = (np.abs(u) < 0.01) * (v < 0.0) * (v > -0.12)
    a = a.astype(float)
    shade = np.ones_like(u)
    for k in range(n):
        ang = math.radians(-70 + 140 * k / (n - 1))
        lu = u * math.cos(ang) - v * math.sin(ang)
        lv = u * math.sin(ang) + v * math.cos(ang)
        b = _blade(lu / 0.5, lv / 0.62, width=0.36)
        a = np.maximum(a, b)
        shade = np.minimum(shade, np.where(b > 0, _veins(lu / 0.5, lv / 0.62, 0.3), 1))
    return a, shade


SHAPES = {"ovate": ovate, "pinnate": pinnate, "palmate": palmate}
SPECIES_SHAPE = {"wisteria": "pinnate", "rosa": "pinnate", "clematis": "pinnate", "akebia": "palmate"}


def shape_for(taxon):
    for k, s in SPECIES_SHAPE.items():
        if taxon.startswith(k):
            return s
    return "ovate"


def rgba(shape):
    """An N x N x 4 float array: rgb = vein shading (grey), a = coverage. Row 0 is the leaf's base (v = 0)."""
    a, shade = SHAPES[shape]()
    out = np.ones((N, N, 4), np.float32)
    out[..., 0] = out[..., 1] = out[..., 2] = np.clip(shade, 0, 1)
    out[..., 3] = np.clip(a, 0, 1)
    return out
