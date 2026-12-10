"""the-seasons: the grown Bower on the salt flat through one year, high summer to high summer, a breeze in the leaves.

    blender --background --factory-startup --python collage/cine/seasons.py -- [frames=a-b | list=f,f,..] [samples=16]
        [res=720x1280] [folder=frames]

456 frames at 30 fps (15.2 s), for "Alien Love Call" (63 bpm): 16 beats, four a season. Frame 1 and frame 457 are the
same moment, so the film loops.

The year. The stems stay as they are on day 3415 (6 July 2036, the last day grown). The leaves are the ones out on that
day, and the simulator's own leaf-season data says what they do: each leaf turns and falls on a date drawn from its own
species' turning and falling in the year before (the reveal glb's _TURN, _TURNED, _DIED of last year's leaves), then
unfolds again on its own unfold and open days a year on (_BORN + 365, _OPEN + 365). Evergreens hold. So the last frame
holds the same leaves as the first. Autumn colour is the simulator's palette (autumnA to autumnB by the leaf's random,
as the exporter documents); young leaves lean to the palette's young colour as they unfold. About one leaf in seven
that falls drops to the water and lies there through the winter; the rest shrink away over a few days. Flowers come
back on their own days a year on.

The wind. One gust field, a noise drifting on a circle so that it comes back to where it began on frame 457, its fronts
crossing the Bower at about 5 m/s. Leaves sway with it and flutter about their own centres; thin unsupported shoots
sway a little; the timber does not move. The water's ripple follows the same field: it shivers under a gust and is glass
between them.

The light follows the year: summer dusk as in the-build, a lower golden autumn sun, a flat cool winter light in mist,
a clear spring morning, blended continuously. The camera sways slowly out and back on a sine, so it loops too.
"""
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import scene as S  # noqa: E402
import film as F  # noqa: E402

ARGS = S.ARGS
FPS = 30
NFR = 456
OUTF = S.OUT / "the-seasons"
BLEND = OUTF / "the-seasons.blend"
D0 = 3415.0          # 6 July 2036, the last day grown
YEAR = 365.0
NEVER = 99999.0
FALL_DAYS = 4.0      # a falling leaf reaches the water in this many days of the film's calendar (about 5 frames)
LIFT = D0 + YEAR - 100.0   # leaves on the water are gone by about the end of March
FALLERS = 0.0     # leaves on the water read as a dark line at the waterline from this low eye: none
GUST_R = 12.0        # metres: the gust field's circle; 2 pi R per 15.2 s is about 5 m/s
GUST_S = 0.07        # gust features about 14 m
SWAY_R = 1.3         # sway wobble, about half a cycle a second
FLUT_R = 5.0         # leaf flutter, about two a second
YOUNG_DAYS = 35.0    # a new leaf keeps its light spring colour this many days after it is fully open
FRESH = (0.30, 0.44, 0.06)   # linear: a light, yellower green, mixed into the palette's young colour for spring
LEAF_FLAP = 4.0      # radians per unit of flutter noise at full gust: about 35 degrees each way in a gust, 5 in a lull
                     # (at 1.6 a leaf tip moved under a pixel at this distance and the wind did not read at all)
LEAF_SWAY = 0.015    # metres: a leaf rides its twig, about as far as a loose shoot swings
WIND_DIR = Vector((math.cos(math.radians(30)), math.sin(math.radians(30)), 0.0))


# the film's calendar: frame -> days after D0. Not even: each beat's middle lands on its season's moment (autumn's on the
# data's peak of turned leaves still on, about 3 November; winter mid February; spring about 20 May)
CAL = [(1, 0.0), (57, 45.0), (171, 120.0), (285, 225.0), (399, 318.0), (NFR + 1, YEAR)]


def vday(f):
    return D0 + float(np.interp(f, [k for k, _ in CAL], [d for _, d in CAL]))


def vday_gn(g, frame):
    """vday as nodes: a sum of clamped linear pieces."""
    acc = D0
    for (fa, da), (fb, db) in zip(CAL, CAL[1:]):
        mr = g.N.new("ShaderNodeMapRange")
        mr.clamp = True
        mr.inputs["From Min"].default_value = fa
        mr.inputs["From Max"].default_value = fb
        mr.inputs["To Min"].default_value = 0.0
        mr.inputs["To Max"].default_value = db - da
        g.L.new(frame, mr.inputs["Value"])
        acc = g.m("ADD", acc, mr.outputs["Result"]) if not isinstance(acc, float) else g.m("ADD", mr.outputs["Result"], acc)
    return acc


# --- the year's light ------------------------------------------------------------------------------------------------

SEASON_KEYS = [  # frame, look. The sun stays within a degree or two of the horizon all year, so the sky keeps its
    # structure (deeper above, a glowing band at the horizon, the water darkening towards the eye); only colour,
    # strength and a little mist change. A higher sun or thicker haze flattened it to one milky tone.
    (1, dict(elev=0.35, bearing=165.0, sun=3.5, rgb=(1.0, 0.48, 0.24), sky=0.35, dusk=1.1, haze=0.0006, exp=0.9)),
    (60, dict(elev=0.35, bearing=165.0, sun=3.5, rgb=(1.0, 0.48, 0.24), sky=0.35, dusk=1.1, haze=0.0006, exp=0.9)),
    (171, dict(elev=0.7, bearing=160.0, sun=4.6, rgb=(1.0, 0.52, 0.22), sky=0.38, dusk=1.45, haze=0.0008, exp=0.92)),
    (285, dict(elev=0.5, bearing=168.0, sun=1.8, rgb=(1.0, 0.70, 0.55), sky=0.42, dusk=0.9, haze=0.0014, exp=0.9)),
    (399, dict(elev=1.2, bearing=155.0, sun=3.4, rgb=(1.0, 0.80, 0.58), sky=0.45, dusk=0.7, haze=0.0007, exp=0.82)),
    (NFR + 1, None),  # = frame 1
]


def light_at(f):
    keys = [(k, v if v is not None else SEASON_KEYS[0][1]) for k, v in SEASON_KEYS]
    for (fa, a), (fb, b) in zip(keys, keys[1:]):
        if fa <= f <= fb:
            u = (f - fa) / max(fb - fa, 1)
            u = u * u * (3 - 2 * u)
            out = {}
            for k in a:
                if isinstance(a[k], tuple):
                    out[k] = tuple(x + (y - x) * u for x, y in zip(a[k], b[k]))
                else:
                    out[k] = a[k] + (b[k] - a[k]) * u
            return out
    return keys[0][1]


def set_light(f):
    L = light_at(f)
    w = bpy.context.scene.world
    nodes = w.node_tree.nodes
    sky = next(n for n in nodes if n.bl_idname == "ShaderNodeTexSky")
    sky.sun_elevation = math.radians(L["elev"])
    sky.sun_rotation = math.radians(90.0 - L["bearing"])
    bgs = [n for n in nodes if n.bl_idname == "ShaderNodeBackground"]
    for n in bgs:
        fed = n.inputs["Color"].links[0].from_node.bl_idname if n.inputs["Color"].links else ""
        n.inputs["Strength"].default_value = L["sky"] if fed == "ShaderNodeTexSky" else L["dusk"]
    sun = bpy.data.objects["CINE_sun"]
    sun.data.energy = L["sun"]
    sun.data.color = L["rgb"]
    el, br = math.radians(L["elev"]), math.radians(L["bearing"])
    to_sun = Vector((math.cos(el) * math.cos(br), math.cos(el) * math.sin(br), math.sin(el)))
    sun.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler()
    hz = bpy.data.objects.get("CINE_haze")
    if hz:
        hz.hide_render = False
        vs = next(n for n in hz.data.materials[0].node_tree.nodes if n.bl_idname == "ShaderNodeVolumeScatter")
        if not vs.inputs["Density"].links:
            vs.inputs["Density"].default_value = L["haze"]
    bpy.context.scene.view_settings.exposure = L["exp"]


# --- the camera: a slow sway out and back ------------------------------------------------------------------------------

def cam_at(f):
    base = S.SETTING_CAMS["salt"]
    a = math.radians(4.5 * math.sin(2 * math.pi * (f - 1) / NFR))
    R = Matrix.Rotation(a, 4, "Z")
    return dict(base, eye=(R @ Vector(base["eye"]).to_4d()).to_3d(), at=(R @ Vector(base["at"]).to_4d()).to_3d())


# --- geometry-node helpers -----------------------------------------------------------------------------------------------

class G:
    def __init__(self, ng):
        self.N, self.L = ng.nodes, ng.links

    def m(self, op, a, b=None, clamp=False):
        return F._gn_math(self.N, self.L, op, a, b, clamp)

    def v(self, op, a, b=None, scale=None):
        n = self.N.new("ShaderNodeVectorMath")
        n.operation = op
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (tuple, list, Vector)):
                n.inputs[i].default_value = tuple(x)
            else:
                self.L.new(x, n.inputs[i])
        if scale is not None:
            if isinstance(scale, (int, float)):
                n.inputs["Scale"].default_value = scale
            else:
                self.L.new(scale, n.inputs["Scale"])
        return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs["Vector"]

    def named(self, name, kind="FLOAT"):
        return F._named(self.N, name, kind)

    def xyz(self, x, y, z):
        c = self.N.new("ShaderNodeCombineXYZ")
        for k, s in zip((x, y, z), ("X", "Y", "Z")):
            if isinstance(k, (int, float)):
                c.inputs[s].default_value = k
            else:
                self.L.new(k, c.inputs[s])
        return c.outputs[0]

    def sep(self, v):
        s = self.N.new("ShaderNodeSeparateXYZ")
        self.L.new(v, s.inputs[0])
        return s.outputs["X"], s.outputs["Y"], s.outputs["Z"]

    def noise(self, vec, scale, detail=1.0):
        n = self.N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        self.L.new(vec, n.inputs["Vector"])
        return n.outputs["Fac"], n.outputs["Color"]

    def smooth(self, x, a, b):
        n = self.N.new("ShaderNodeMapRange")
        n.interpolation_type = "SMOOTHSTEP"
        n.inputs["From Min"].default_value = a
        n.inputs["From Max"].default_value = b
        self.L.new(x, n.inputs["Value"])
        return n.outputs["Result"]

    def ratio(self, num, den, clamp=True):
        return self.m("DIVIDE", num, self.m("MAXIMUM", den, 1.0), clamp=clamp)


def circle(g, frame, R):
    """(R cos t, R sin t, 0) with t going once round over the film: a noise offset that comes back on frame 457."""
    t = g.m("MULTIPLY", g.m("SUBTRACT", frame, 1.0), 2 * math.pi / NFR)
    return g.xyz(g.m("MULTIPLY", g.m("COSINE", t), R), g.m("MULTIPLY", g.m("SINE", t), R), 0.0)


def wind(g, p, frame):
    """Gust strength (0.25 calm .. 1) at p, and a sway vector (metres for amplitude 1)."""
    gf, _ = g.noise(g.v("ADD", p, circle(g, frame, GUST_R)), GUST_S, 2.0)
    strength = g.m("ADD", 0.15, g.m("MULTIPLY", g.smooth(gf, 0.42, 0.68), 0.85))
    _, wc = g.noise(g.v("ADD", g.v("SCALE", p, None, 0.6), circle(g, frame, SWAY_R)), 1.0, 1.0)
    wob = g.v("SUBTRACT", wc, (0.5, 0.5, 0.5))
    wob = g.v("MULTIPLY", wob, (1.0, 1.0, 0.3))
    sway = g.v("SCALE", g.v("ADD", g.v("SCALE", WIND_DIR, None, 0.5), wob), None, strength)
    return strength, sway


def island_centre(g, geo_pos):
    isl = g.N.new("GeometryNodeInputMeshIsland")
    acc = g.N.new("GeometryNodeAccumulateField")
    acc.data_type = "FLOAT_VECTOR"
    acc.domain = "POINT"
    g.L.new(geo_pos, acc.inputs[0])
    g.L.new(isl.outputs["Island Index"], acc.inputs[1])
    cnt = g.N.new("GeometryNodeAccumulateField")
    cnt.data_type = "FLOAT"
    cnt.domain = "POINT"
    cnt.inputs[0].default_value = 1.0
    g.L.new(isl.outputs["Island Index"], cnt.inputs[1])
    return g.v("SCALE", acc.outputs["Total"], None, g.m("DIVIDE", 1.0, cnt.outputs["Total"]))


def new_group(name):
    if name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[name])
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gin, gout = ng.nodes.new("NodeGroupInput"), ng.nodes.new("NodeGroupOutput")
    return ng, G(ng), gin, gout


def scene_frame(g):
    return g.N.new("GeometryNodeInputSceneTime").outputs["Frame"]


def store(g, geo, name, val):
    st = g.N.new("GeometryNodeStoreNamedAttribute")
    st.data_type = "FLOAT"
    st.domain = "POINT"
    st.inputs["Name"].default_value = name
    g.L.new(geo, st.inputs["Geometry"])
    g.L.new(val, st.inputs["Value"])
    return st.outputs["Geometry"]


# --- the groups ------------------------------------------------------------------------------------------------------------

def leaves_group():
    ng, g, gin, gout = new_group("CINE_season_leaves")
    frame = scene_frame(g)
    V = vday_gn(g, frame)
    b, o, d = g.named("_BORN"), g.named("_OPEN"), g.named("_DIED")
    t0, t1, f2, faller = g.named("_T0"), g.named("_T1"), g.named("_F2"), g.named("_FALLER")
    # the leaves out on day 3415 only; the rest never show in this year (a fixed choice, so the mesh keeps its size)
    never = g.m("MAXIMUM", g.m("GREATER_THAN", b, D0), g.m("LESS_THAN", d, D0 + 0.5))
    dele = g.N.new("GeometryNodeDeleteGeometry")
    dele.domain = "POINT"
    g.L.new(gin.outputs["Geometry"], dele.inputs["Geometry"])
    g.L.new(never, dele.inputs["Selection"])
    geo = dele.outputs[0]
    pos = g.N.new("GeometryNodeInputPosition").outputs[0]
    c = g.named("_STALK", "FLOAT_VECTOR")
    rel = g.v("SUBTRACT", pos, c)
    span = g.m("SUBTRACT", o, b)
    u1 = g.ratio(g.m("SUBTRACT", V, b), span)
    u2 = g.ratio(g.m("SUBTRACT", V, g.m("ADD", b, YEAR)), span)
    fresh2 = g.ratio(g.m("SUBTRACT", V, g.m("ADD", b, YEAR)), g.m("ADD", span, YOUNG_DAYS))  # new leaves stay light a while
    fade1 = g.m("DIVIDE", g.m("SUBTRACT", g.m("ADD", f2, 3.0), V), 3.0, clamp=True)
    s1 = g.m("MULTIPLY", u1, fade1)
    s = g.m("MAXIMUM", s1, u2)
    first = g.m("LESS_THAN", V, f2)
    young = g.m("ADD", g.m("MULTIPLY", first, g.m("SUBTRACT", 1.0, u1)),
                g.m("MULTIPLY", g.m("SUBTRACT", 1.0, first), g.m("SUBTRACT", 1.0, fresh2)))
    back = g.m("GREATER_THAN", V, g.m("ADD", b, YEAR))
    turn = g.m("MULTIPLY", g.ratio(g.m("SUBTRACT", V, t0), g.m("SUBTRACT", t1, t0)), g.m("SUBTRACT", 1.0, back))
    p1 = g.v("ADD", c, g.v("SCALE", rel, None, s))
    # a faller: drops to the water in FALL_DAYS, lies flat on it, and is gone by LIFT
    cx, cy, cz = g.sep(c)
    zw = g.m("ADD", g.m("ADD", g.m("MULTIPLY", cx, 0.0387), g.m("MULTIPLY", cy, 0.0103)), 0.065 - 0.240)
    tf = g.m("DIVIDE", g.m("SUBTRACT", V, f2), FALL_DAYS, clamp=True)
    drop = g.m("MULTIPLY", g.m("SUBTRACT", cz, zw), g.m("MULTIPLY", tf, tf))
    flat = g.m("SUBTRACT", g.m("SUBTRACT", V, f2), FALL_DAYS - 1.0, clamp=True)
    rx, ry, rz = g.sep(rel)
    relf = g.xyz(rx, ry, g.m("MULTIPLY", rz, g.m("SUBTRACT", 1.0, g.m("MULTIPLY", flat, 0.92))))
    sf = g.m("DIVIDE", g.m("SUBTRACT", LIFT + 10.0, V), 10.0, clamp=True)
    pf = g.v("ADD", g.v("SUBTRACT", c, g.xyz(0.0, 0.0, drop)), g.v("SCALE", relf, None, sf))
    w = g.m("MULTIPLY", g.m("MULTIPLY", faller, g.m("SUBTRACT", 1.0, first)), g.m("LESS_THAN", V, LIFT + 10.0))
    pw = g.v("ADD", g.v("SCALE", p1, None, g.m("SUBTRACT", 1.0, w)), g.v("SCALE", pf, None, w))
    turn = g.m("MAXIMUM", turn, w)  # a leaf on the water keeps its colour
    # the breeze: sway with the gust field; flutter about the leaf's own centre; none once it lies on the water
    strength, sway = wind(g, c, frame)
    calm = g.m("SUBTRACT", 1.0, g.m("MULTIPLY", w, flat))
    fl, fc = g.noise(g.v("ADD", g.v("SCALE", c, None, 5.0), circle(g, frame, FLUT_R)), 1.0, 1.0)
    # a leaf flaps on its stalk (about the base edge) and twists a little about its midrib
    ang = g.m("MULTIPLY", g.m("MULTIPLY", g.m("SUBTRACT", fl, 0.5), LEAF_FLAP), g.m("MULTIPLY", strength, calm))
    _, _, tw = g.sep(fc)
    hinge = g.named("_HINGE", "FLOAT_VECTOR")
    mid = g.v("NORMALIZE", g.v("CROSS_PRODUCT", hinge, (0.0, 0.0, 1.0)))
    axis = g.v("NORMALIZE", g.v("ADD", hinge, g.v("SCALE", mid, None, g.m("MULTIPLY", g.m("SUBTRACT", tw, 0.5), 1.2))))
    rot = g.N.new("ShaderNodeVectorRotate")
    rot.rotation_type = "AXIS_ANGLE"
    g.L.new(pw, rot.inputs["Vector"])
    centre_now = g.v("ADD", g.v("SCALE", c, None, g.m("SUBTRACT", 1.0, w)), g.v("SCALE", g.v("SUBTRACT", c, g.xyz(0.0, 0.0, drop)), None, w))
    g.L.new(centre_now, rot.inputs["Center"])
    g.L.new(axis, rot.inputs["Axis"])
    g.L.new(ang, rot.inputs["Angle"])
    final = g.v("ADD", rot.outputs["Vector"], g.v("SCALE", sway, None, g.m("MULTIPLY", LEAF_SWAY, calm)))
    sp = g.N.new("GeometryNodeSetPosition")
    g.L.new(geo, sp.inputs["Geometry"])
    g.L.new(final, sp.inputs["Position"])
    geo = store(g, sp.outputs["Geometry"], "cine_turn", turn)
    geo = store(g, geo, "cine_young", g.m("MULTIPLY", young, 0.85))
    g.L.new(geo, gout.inputs[0])
    return ng


def flowers_group():
    ng, g, gin, gout = new_group("CINE_season_flowers")
    frame = scene_frame(g)
    V = vday_gn(g, frame)
    b, o, d = g.named("_BORN"), g.named("_OPEN"), g.named("_DIED")
    dd = g.m("MINIMUM", d, D0 + 40.0)
    never = g.m("MAXIMUM", g.m("GREATER_THAN", b, D0), g.m("MULTIPLY", g.m("LESS_THAN", dd, D0), g.m("LESS_THAN", b, D0 - YEAR + 0.5)))
    dele = g.N.new("GeometryNodeDeleteGeometry")
    dele.domain = "POINT"
    g.L.new(gin.outputs["Geometry"], dele.inputs["Geometry"])
    g.L.new(never, dele.inputs["Selection"])
    geo = dele.outputs[0]
    Vp = g.m("ADD", V, 0.001)
    on1 = g.m("MULTIPLY", g.m("LESS_THAN", o, Vp), g.m("LESS_THAN", V, dd))
    ox, dx = g.m("ADD", o, YEAR), g.m("ADD", dd, YEAR)
    on2 = g.m("MULTIPLY", g.m("GREATER_THAN", b, D0 - YEAR), g.m("MULTIPLY", g.m("LESS_THAN", ox, Vp), g.m("LESS_THAN", V, dx)))
    s = g.m("MAXIMUM", on1, on2)
    pos = g.N.new("GeometryNodeInputPosition").outputs[0]
    c = island_centre(g, pos)
    p = g.v("ADD", c, g.v("SCALE", g.v("SUBTRACT", pos, c), None, s))
    strength, sway = wind(g, c, frame)
    p = g.v("ADD", p, g.v("SCALE", sway, None, 0.02))
    sp = g.N.new("GeometryNodeSetPosition")
    g.L.new(geo, sp.inputs["Geometry"])
    g.L.new(p, sp.inputs["Position"])
    g.L.new(sp.outputs[0], gout.inputs[0])
    return ng


def stems_wind_group(swap):
    """After the stems' reveal (fixed at day 3415): thin shoots with nothing holding them sway a little."""
    ng, g, gin, gout = new_group("CINE_season_stems")
    frame = scene_frame(g)
    pos = g.N.new("GeometryNodeInputPosition").outputs[0]
    away = g.named("_AWAY", "FLOAT_VECTOR")
    held = g.m("MINIMUM", g.v("LENGTH", away), 1.0)
    thin = g.m("SUBTRACT", 1.0, g.m("DIVIDE", g.named("_RFINAL"), 0.008), clamp=True)
    amp = g.m("MULTIPLY", g.m("MULTIPLY", g.m("SUBTRACT", 1.0, held), thin), 0.05)
    strength, sway = wind(g, pos, frame)
    sp = g.N.new("GeometryNodeSetPosition")
    g.L.new(gin.outputs["Geometry"], sp.inputs["Geometry"])
    g.L.new(g.v("SCALE", sway, None, amp), sp.inputs["Offset"])
    g.L.new(sp.outputs[0], gout.inputs[0])
    return ng


# --- the leaves' year from last year's data ---------------------------------------------------------------------------------

def attr(me, name):
    a = me.attributes.get(name)
    if a is None:
        return None
    out = np.empty(len(a.data))
    a.data.foreach_get("value", out)
    return out


def point_random(me):
    """The leaf random (second UV map, x), per point."""
    if len(me.uv_layers) < 2:
        return np.random.default_rng(len(me.vertices)).random(len(me.vertices))
    uv = np.empty(len(me.loops) * 2)
    me.uv_layers[1].data.foreach_get("uv", uv)
    vi = np.empty(len(me.loops), dtype=np.int64)
    me.loops.foreach_get("vertex_index", vi)
    r = np.zeros(len(me.vertices))
    r[vi] = uv[0::2]
    return r


def plan_year(objs, habits):
    """Write _T0, _T1, _F2, _FALLER on each leaf mesh. Returns a per-taxon summary for the report."""
    summary = {}
    for o in objs:
        if not o.name.startswith("leaves."):
            continue
        taxon = o.name.split(".")[1]
        me = o.data
        b, op, tu, td, d = (attr(me, k) for k in ("_BORN", "_OPEN", "_TURN", "_TURNED", "_DIED"))
        n = len(b)
        rnd = point_random(me)
        # last year's leaves, per point (each card's four corners agree)
        alive_then = (b <= D0 - YEAR) & (d > D0 - YEAR)
        fell = alive_then & (d < D0)
        p_fall = float(fell.sum()) / max(float(alive_then.sum()), 1.0)
        turned = (tu > D0 - YEAR) & (tu < D0) & (d < NEVER)
        if turned.sum() >= 8:
            samp = np.c_[tu[turned], td[turned], d[turned]]
        else:
            gone = (d > D0 - YEAR) & (d < D0) & (b > D0 - 2 * YEAR)
            samp = np.c_[d[gone] - 14, d[gone] - 4, d[gone]] if gone.sum() >= 8 else np.zeros((0, 3))
        samp = samp[np.argsort(samp[:, 2])] if len(samp) else samp
        now = (b <= D0) & (d > D0)
        habit = habits.get(taxon, "")
        evergreen = habit == "evergreen" or (habit == "" and p_fall < 0.5)
        h = np.modf(rnd * 7919.0)[0]          # a second random from the first
        h3 = np.modf(rnd * 104729.0)[0]
        falls = now & (b > D0 - YEAR) & (len(samp) > 0)
        if evergreen:  # only the share that went last year (an evergreen's own turnover)
            falls &= h < p_fall
        T0 = np.full(n, NEVER)
        T1 = np.full(n, NEVER + 1)
        F2 = np.full(n, NEVER)
        if len(samp):
            idx = np.minimum((rnd * len(samp)).astype(int), len(samp) - 1)
            T0[falls] = samp[idx[falls], 0] + YEAR
            T1[falls] = samp[idx[falls], 1] + YEAR
            F2[falls] = samp[idx[falls], 2] + YEAR
        bad = falls & (F2 >= b + YEAR)  # must be gone before it comes again
        F2[bad] = b[bad] + YEAR - 5
        FA = (falls & (h3 < FALLERS)).astype(float)
        for k, v in (("_T0", T0), ("_T1", T1), ("_F2", F2), ("_FALLER", FA)):
            a = me.attributes.get(k) or me.attributes.new(k, "FLOAT", "POINT")
            a.data.foreach_set("value", v.astype(np.float32))
        # each card is 4 vertices, base left, base right, tip left, tip right (export_growth.mjs): the stalk is the
        # middle of the base edge, the hinge the base edge's direction; a leaf turns and grows about its stalk
        co = np.empty(n * 3)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 4, 3)
        stalk = (co[:, 0] + co[:, 1]) * 0.5
        hinge = co[:, 1] - co[:, 0]
        hinge /= np.maximum(np.linalg.norm(hinge, axis=1, keepdims=True), 1e-9)
        if taxon not in summary:
            wid = np.median(np.linalg.norm(co[:, 1] - co[:, 0], axis=1))
            lng = np.median(np.linalg.norm(co[:, 2] - co[:, 0], axis=1))
            print(f"CINE card check {o.name}: base edge {wid * 100:.1f} cm, side {lng * 100:.1f} cm")
        for k, v in (("_STALK", stalk), ("_HINGE", hinge)):
            a = me.attributes.get(k) or me.attributes.new(k, "FLOAT_VECTOR", "POINT")
            a.data.foreach_set("vector", np.repeat(v, 4, axis=0).astype(np.float32).ravel())
        cards_now = int(now.sum() // 4)
        s = summary.setdefault(taxon, {"habit": habit or "?", "leaves_out_3415": 0, "fall": 0, "turn_samples": 0,
                                       "last_year_fall_share": round(p_fall, 2)})
        s["leaves_out_3415"] += cards_now
        s["fall"] += int(falls.sum() // 4)
        s["turn_samples"] += int(turned.sum() // 4)
        if len(samp):
            import datetime as dt
            day = lambda x: (dt.date(2027, 3, 1) + dt.timedelta(days=int(x + YEAR))).strftime("%d %b")
            s["turn_from"], s["fall_median"] = day(np.median(samp[:, 0]) if turned.sum() else samp[0, 0]), day(np.median(samp[:, 2]))
    return summary


# --- the leaf and water materials -------------------------------------------------------------------------------------------

def lin(c):
    return tuple(c[:3])


def season_leaf_materials(palettes):
    """Mix each leaf material's colour towards young and towards autumn by the attributes the geometry writes."""
    for mat in bpy.data.materials:
        if not mat.name.startswith("CINE_leaf_") or mat.get("season"):
            continue
        taxon = mat.name[len("CINE_leaf_"):]
        pal = next((v for k, v in palettes.items() if k.split(".")[1] == taxon), None) if palettes else None
        if pal is None:
            continue
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        vc = next(n for n in nodes if n.bl_idname == "ShaderNodeVertexColor")
        targets = [l.to_socket for l in vc.outputs["Color"].links]  # where the summer colour went
        at_t = nodes.new("ShaderNodeAttribute")
        at_t.attribute_name = "cine_turn"
        at_y = nodes.new("ShaderNodeAttribute")
        at_y.attribute_name = "cine_young"
        uv = nodes.new("ShaderNodeUVMap")
        uv.uv_map = mat.get("uv1", "UVMap.001")
        sep = nodes.new("ShaderNodeSeparateXYZ")
        links.new(uv.outputs[0], sep.inputs[0])
        r2 = S._math(nodes, links, "MULTIPLY", sep.outputs["X"], sep.outputs["X"])
        autumn = S._mix(nodes, links, r2, (*lin(pal["autumnA"]), 1), (*lin(pal["autumnB"]), 1))
        hs = nodes.new("ShaderNodeHueSaturation")  # the palette's autumn read garish at dusk: a little less, a little darker
        hs.inputs["Saturation"].default_value = 0.72
        hs.inputs["Value"].default_value = 0.8
        links.new(autumn, hs.inputs["Color"])
        autumn = hs.outputs["Color"]
        young = (*(0.4 * a + 0.6 * b for a, b in zip(lin(pal["young"]), FRESH)), 1)
        c = S._mix(nodes, links, at_y.outputs["Fac"], vc.outputs["Color"], young)
        c = S._mix(nodes, links, at_t.outputs["Fac"], c, autumn)
        for sock in targets:
            links.new(c, sock)
        mat["season"] = 1


def season_water():
    """The salt flat's ripple: moving with the same gust field (drivers on the frame), glass between gusts."""
    mat = bpy.data.materials["CINE_salt"]
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bump = next(n for n in nodes if n.bl_idname == "ShaderNodeBump")
    add = bump.inputs["Height"].links[0].from_node
    rip_term = add.inputs[1].links[0].from_node  # rip * 0.02
    rip = rip_term.inputs[0].links[0].from_node
    tc = next(n for n in nodes if n.bl_idname == "ShaderNodeTexCoord")

    def driven(expr):
        v = nodes.new("ShaderNodeValue")
        fc = v.outputs[0].driver_add("default_value")
        fc.driver.type = "SCRIPTED"
        fc.driver.expression = expr
        return v.outputs[0]

    def circ(R):
        cx = driven(f"{R}*cos(2*pi*(frame-1)/{NFR})")
        cy = driven(f"{R}*sin(2*pi*(frame-1)/{NFR})")
        c = nodes.new("ShaderNodeCombineXYZ")
        links.new(cx, c.inputs["X"])
        links.new(cy, c.inputs["Y"])
        return c.outputs[0]

    def vadd(a, b):
        n = nodes.new("ShaderNodeVectorMath")
        n.operation = "ADD"
        links.new(a, n.inputs[0])
        links.new(b, n.inputs[1])
        return n.outputs[0]

    links.new(vadd(tc.outputs["Object"], circ(FLUT_R / 3.0)), rip.inputs["Vector"])
    gust = nodes.new("ShaderNodeTexNoise")
    gust.inputs["Scale"].default_value = GUST_S
    gust.inputs["Detail"].default_value = 2.0
    links.new(vadd(tc.outputs["Object"], circ(GUST_R)), gust.inputs["Vector"])
    mr = nodes.new("ShaderNodeMapRange")
    mr.interpolation_type = "SMOOTHSTEP"
    mr.inputs["From Min"].default_value = 0.42
    mr.inputs["From Max"].default_value = 0.68
    links.new(gust.outputs["Fac"], mr.inputs["Value"])
    amp = S._math(nodes, links, "ADD", 0.002, S._math(nodes, links, "MULTIPLY", mr.outputs["Result"], 0.03))
    links.new(amp, rip_term.inputs[1])


# --- build, render ------------------------------------------------------------------------------------------------------

def build():
    if BLEND.exists() and BLEND.stat().st_mtime < Path(__file__).stat().st_mtime:
        BLEND.unlink()  # the code changed since the scene was saved
    if BLEND.exists():
        bpy.ops.wm.open_mainfile(filepath=str(BLEND))
        return
    site, _ = S.build_setting("salt", 0)
    plants = F.build_reveal()
    rig = bpy.data.objects["CINE_rig"]
    T = S.tilt_matrix_cached()
    for o in plants:
        o.parent = rig
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = T @ o.matrix_basis
    S.apply_look("salt", site)
    meta = json.loads((S.GROWTH / f"reveal-{int(D0)}.json").read_text(encoding="utf-8"))
    palettes = meta.get("palettes") or next((v.get("palettes") for v in meta.values() if isinstance(v, dict) and v.get("palettes")), {})
    taxa = meta.get("taxa") or {}
    habits = {k: (v.get("leafHabit") or "") for k, v in taxa.items()} if isinstance(taxa, dict) else {}
    summary = plan_year(plants, habits)
    OUTF.mkdir(parents=True, exist_ok=True)
    (OUTF / "year.json").write_text(json.dumps({"day0": D0, "species": summary}, indent=1), encoding="utf-8")
    print("CINE year plan: " + json.dumps(summary))
    swap = bool(next((F.axis_swap_needed(o) for o in plants if o.name.startswith("stems.")), False))
    lg, fg, sg = leaves_group(), flowers_group(), stems_wind_group(swap)
    for o in plants:
        kind = o.name.split(".")[0]
        mod = o.modifiers.get("reveal")
        if kind == "stems":
            F.set_day([o], D0)
            o.modifiers.new("wind", "NODES").node_group = sg
        elif mod is not None:
            mod.node_group = lg if kind == "leaves" else fg
            o.hide_render = False
    for o in plants:
        if o.name.startswith("leaves.") and len(o.data.uv_layers) > 1 and o.data.materials:
            o.data.materials[0]["uv1"] = o.data.uv_layers[1].name
    season_leaf_materials(palettes)
    season_water()
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, NFR
    sc.render.fps = FPS
    cam = None
    for f in range(1, NFR + 1):
        cam = S.set_camera(cam_at(f))
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), compress=True)


def render_frames(frames, samples, res, folder):
    build()
    S.ARGS["res"] = res
    S.render_settings("cycles", samples, 100, motion=True)
    sc = bpy.context.scene
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    sc.cycles.adaptive_threshold = 0.03
    out = OUTF / folder
    out.mkdir(parents=True, exist_ok=True)

    def whole(p):
        if not p.exists() or p.stat().st_size < 2000:
            return False
        with p.open("rb") as fh:
            fh.seek(-2, 2)
            return fh.read(2) == b"\xff\xd9"

    done = []
    for f in frames:
        path = out / f"f{f:04d}.jpg"
        if whole(path):
            continue
        path.unlink(missing_ok=True)
        sc.frame_set(f)
        set_light(f)
        t0 = time.time()
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        if not whole(path):
            path.unlink(missing_ok=True)
            print(f"CINE Error: frame {f} was not written whole (disk full?): stopping", flush=True)
            raise SystemExit(4)
        done.append((f, round(time.time() - t0, 1)))
        print(f"CINE FRAME {f} day {vday(f):.0f} in {done[-1][1]} s", flush=True)
    return done


def main():
    S.take_lock()
    a, b = (int(x) for x in ARGS.get("frames", f"1-{NFR}").split("-"))
    frames = list(range(a, b + 1))
    if ARGS.get("list"):
        frames = [int(x) for x in ARGS["list"].split(",")]
    t0 = time.time()
    done = render_frames(frames, int(ARGS.get("samples", 16)), ARGS.get("res", "720x1280"), ARGS.get("folder", "frames"))
    with (S.OUT / "timings.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"film": "the-seasons", "frames": f"{frames[0]}-{frames[-1]}", "rendered": len(done),
                             "seconds": round(time.time() - t0, 1), "per_frame": done}) + "\n")
    print(f"CINE CHUNK DONE {frames[0]}-{frames[-1]}: {len(done)} frames in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    try:
        main()
    finally:
        S.drop_lock()
