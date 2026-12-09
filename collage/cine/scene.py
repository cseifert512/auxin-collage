"""Cinematic stills and moves of the real Bower in its real landscape, for 1080 x 1920 reels.

    blender --background --factory-startup --python collage/cine/scene.py -- shots=golden:three_quarter,mist:low_grass
        [day=3415] [engine=cycles|eevee] [samples=64] [pct=100] [tag=name] [move=arc:three_quarter:golden:48:10]
        [people=1] [save=1]

What it assembles (nothing in bower-blender, the hollow study or releases/ is written):
  building   releases/six-bay-meadow-v2/bower.glb, the snapshot the planting was grown on, given a glulam finish here
             (lamination lines from centrelines.json's depth axes, end grain, member-to-member colour), and tilted
             2.3 degrees so that its feet, cut to a 1-in-25 slope, stand on the hollow's level ground at the piers
  plants     collage/out/cine/growth/day-NNNN.glb from export_growth.mjs: the simulator's own stems and leaves for that
             day (nothing added); leaf silhouettes drawn in code (leaves.py)
  landscape  the hollow study (bower-blender/studies/hollow/hollow.py), its functions called in place, set out round
             the same Bower: land, pool, seep, deck, gravel paths, timber seats, stones, the planting stand-ins, the
             woodland edge's trees and the city pocket round it; the Poly Haven models it borrows are read from the
             shared folder in the main checkout (read only)
  added      grass clumps (Poly Haven grass_medium_01/02) scattered off the gravel, near the camera denser; street
             trees outside the pocket; sky, sun, haze, lamps and the camera
Looks: golden, overcast (after rain, wet), mist (dawn), blue (blue hour, lamps), model (an architect's model on a table).
Cameras: inside_up, foot_along, low_grass, three_quarter, top_down, detail.
Outputs go to collage/out/cine/ (git-ignored); 8-bit PNG, then post.py adds grain and writes JPEG.
"""
import atexit
import importlib.util
import json
import math
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Matrix, Vector, kdtree

HERE = Path(__file__).resolve().parent
TOP = HERE.parents[1]
sys.path.insert(0, str(HERE))
import leaves as LEAF  # noqa: E402

BB = TOP / "bower-blender"
HOLLOW = BB / "studies" / "hollow"
SNAP = TOP / "releases" / "six-bay-meadow-v2"
_LOCAL_ASSETS = BB / "studies" / "inhabited-room" / "assets"
ASSETS = _LOCAL_ASSETS if _LOCAL_ASSETS.exists() else Path(r"C:\dev\BOWER\Auxin\bower-blender\studies\inhabited-room\assets")
OUT = TOP / "collage" / "out" / "cine"
GROWTH = OUT / "growth"
LOCK = TOP / ".heavy.lock"
ARGS = dict(a.split("=", 1) for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) if "=" in a)


# --- the lock ---------------------------------------------------------------------------------------------------------

def take_lock():
    if os.environ.get("CINE_LOCK_HELD"):  # run_chunks.sh holds it for this run, checked memory, and releases it after
        return
    t0, last = time.time(), -1e9
    limit = float(ARGS.get("lock_wait", 3600))
    while LOCK.exists():
        if time.time() - last > 60:
            print(f"waiting for the heavy lock ({LOCK.read_text(errors='ignore').strip()}), {time.time() - t0:.0f} s so far", flush=True)
            last = time.time()
        if time.time() - t0 > limit:
            print(f"CINE GAVE UP waiting for the heavy lock after {limit:.0f} s", flush=True)
            sys.exit(3)
        time.sleep(3)
    LOCK.write_text(f"cine (scene.py pid {os.getpid()})", encoding="utf-8")
    HELD.append(True)
    atexit.register(drop_lock)


HELD = []


def drop_lock():
    """Only a lock this process wrote (its pid in it) is removed."""
    if not HELD:
        return
    try:
        if LOCK.exists() and f"pid {os.getpid()}" in LOCK.read_text(errors="ignore"):
            LOCK.unlink()
    except OSError:
        pass


# --- the hollow study, called in place ---------------------------------------------------------------------------------

def load_hollow():
    if str(HOLLOW) not in sys.path:
        sys.path.insert(0, str(HOLLOW))
    spec = importlib.util.spec_from_file_location("hollow_cine", HOLLOW / "hollow.py")
    H = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(H)
    H.DESIGN = SNAP / "design.json"
    H.ASSETS = ASSETS
    H.MODELS = ASSETS / "polyhaven" / "models"
    H.TEXTURES = ASSETS / "polyhaven" / "textures"
    H.ROCKETBOX = ASSETS / "rocketbox"
    H.F.ASSETS = ASSETS / "polyhaven"
    H.F.SKY = ASSETS / "polyhaven" / "hdris" / "meadow_2_2k.hdr"
    H.F.GRAVEL = ASSETS / "polyhaven" / "textures" / "gravel_ground_01"
    return H


def build_land(H, people=False):
    t0 = time.time()
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    site = H.land.Site(H.land.load_design(H.DESIGN))
    planting = H.garden.plan(site)
    root = H.collection("HOL_hollow")
    cols = {k: H.collection(f"HOL_{k}", root) for k in ("land", "water", "seep", "deck", "planting", "people")}
    H.gravel_image(site)
    m = H.materials()
    H.terrain(site, cols["land"], m["ground"])
    if site.boundary is not None:
        H.pocket_edge(site, cols["land"])
    H.waters(site, cols["water"], m)
    rng = np.random.default_rng(7)
    keep = H.Keep()
    H.seep(site, cols["seep"], m, keep)
    H.lip_stone(site, cols["seep"], keep)
    H.made_things(site, cols["deck"], m)
    H.stepping_stones(site, cols["seep"], keep)
    H.stones_and_wood(site, cols["seep"], m, keep, rng)
    H.seep_water(site, cols["seep"], m)
    H.moss(site, cols["seep"], m, keep, rng)
    H.standins(site, planting, cols["planting"], m, keep, rng)
    H.specimens(site, planting, cols["planting"], rng)
    if people:
        H.people.ROCKETBOX = H.ROCKETBOX if hasattr(H, "people") else None
        H.people(site, cols["people"])
    for o in bpy.data.objects:  # the plan-only lines and the section cut
        if o.get("hollow_kind") in ("plan_line", "section_cut") or o.name.startswith("HOL_plan_line"):
            o.hide_render = True
    print(f"CINE land built in {time.time() - t0:.1f} s", flush=True)
    return site, planting, m


# --- the Bower and its plants ------------------------------------------------------------------------------------------

def import_glb(path, colname):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    new = [o for o in bpy.data.objects if o not in before]
    col = bpy.data.collections.new(colname)
    bpy.context.scene.collection.children.link(col)
    for o in new:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
    return new, col


def tilt_matrix():
    """The rotation and lift that put meadow-v2's sloping feet (foot_z_m, a 1-in-25 fall) level at z 0."""
    d = json.loads((SNAP / "design.json").read_text(encoding="utf-8"))
    piers = [p for r in d["rooms"] for p in r["piers"]] if "rooms" in d else []
    if not piers:
        def walk(o):
            if isinstance(o, dict):
                if "piers" in o and isinstance(o["piers"], list):
                    yield from o["piers"]
                for v in o.values():
                    yield from walk(v)
            elif isinstance(o, list):
                for v in o:
                    yield from walk(v)
        piers = list(walk(d))
    P = np.array([[p["position_m"][0], p["position_m"][1], p.get("foot_z_m", 0.0)] for p in piers])
    A = np.c_[P[:, 0], P[:, 1], np.ones(len(P))]
    a, b, z0 = np.linalg.lstsq(A, P[:, 2], rcond=None)[0]
    n = Vector((-a, -b, 1.0)).normalized()
    R = n.rotation_difference(Vector((0, 0, 1))).to_matrix().to_4x4()
    centre = Vector((0, 0, z0))
    M = Matrix.Translation((0, 0, 0)) @ R @ Matrix.Translation(-centre)
    resid = P[:, 2] - (A @ np.array([a, b, z0]))
    print(f"CINE tilt: plane z = {a:.4f} x + {b:.4f} y + {z0:.3f}, {math.degrees(math.acos(n.z)):.2f} deg; residuals {np.round(resid, 3).tolist()}")
    return M


def centreline_data():
    d = json.loads((SNAP / "centrelines.json").read_text(encoding="utf-8"))
    pts, axes, along, mem, tang = [], [], [], [], []
    for k, m in enumerate(d["members"]):
        p = np.array(eval(m["points_m"]) if isinstance(m["points_m"], str) else m["points_m"], float)
        ax = np.array(eval(m["depth_axes"]) if isinstance(m["depth_axes"], str) else m["depth_axes"], float)
        seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
        s = np.r_[0, np.cumsum(seg)]
        t = np.gradient(p, axis=0)
        t /= np.maximum(np.linalg.norm(t, axis=1)[:, None], 1e-9)
        pts.append(p), axes.append(ax), along.append(s), mem.append(np.full(len(p), k)), tang.append(t)
    return np.vstack(pts), np.vstack(axes), np.concatenate(along), np.concatenate(mem), np.vstack(tang)


def glulam_attributes(objs):
    """Per vertex: 'lam' (metres across the depth, from the centreline), 'along' (metres along the member), 'mrand'
    (one random value per member); per face: 'endg' (1 where the face looks along the member: a cut end)."""
    P, AX, S, MEM, T = centreline_data()
    tree = kdtree.KDTree(len(P))
    for i, p in enumerate(P):
        tree.insert(p, i)
    tree.balance()
    rng = np.random.default_rng(3)
    mr = rng.random(int(MEM.max()) + 1)
    nv = 0
    for o in objs:
        if o.type != "MESH":
            continue
        me = o.data
        n = len(me.vertices)
        co = np.empty(n * 3)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3) @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation)
        idx = np.fromiter((tree.find(v)[1] for v in co), int, n)
        off = co - P[idx]
        lam = np.einsum("ij,ij->i", off, AX[idx])
        alo = S[idx] + np.einsum("ij,ij->i", off, T[idx])
        for name, vals in (("lam", lam), ("along", alo), ("mrand", mr[MEM[idx]])):
            at = me.attributes.get(name) or me.attributes.new(name, "FLOAT", "POINT")
            at.data.foreach_set("value", vals.astype(np.float32))
        # cut ends: faces whose normal runs along the member
        nf = len(me.polygons)
        fn = np.empty(nf * 3)
        me.polygons.foreach_get("normal", fn)
        fc = np.empty(nf * 3)
        me.polygons.foreach_get("center", fc)
        fc = fc.reshape(-1, 3) @ np.array(o.matrix_world.to_3x3()).T + np.array(o.matrix_world.translation)
        fi = np.fromiter((tree.find(v)[1] for v in fc), int, nf)
        endg = (np.abs(np.einsum("ij,ij->i", fn.reshape(-1, 3), T[fi])) > 0.85).astype(np.float32)
        at = me.attributes.get("endg") or me.attributes.new("endg", "FLOAT", "FACE")
        at.data.foreach_set("value", endg)
        nv += n
    print(f"CINE glulam attributes on {len(objs)} objects, {nv} vertices")


# --- materials ---------------------------------------------------------------------------------------------------------

def _nodes(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    return nt.nodes, nt.links


def _attr(nodes, name, kind="GEOMETRY"):
    a = nodes.new("ShaderNodeAttribute")
    a.attribute_name = name
    a.attribute_type = kind
    return a


def _math(nodes, links, op, a, b=None, clamp=False):
    m = nodes.new("ShaderNodeMath")
    m.operation = op
    m.use_clamp = clamp
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            m.inputs[i].default_value = x
        else:
            links.new(x, m.inputs[i])
    return m.outputs[0]


def _mix(nodes, links, fac, a, b, blend="MIX"):
    m = nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = blend
    for sock, x in ((m.inputs[0], fac), (m.inputs[6], a), (m.inputs[7], b)):
        if isinstance(x, (int, float)):
            sock.default_value = x
        elif isinstance(x, tuple):
            sock.default_value = (*x, 1.0) if len(x) == 3 else x
        else:
            links.new(x, sock)
    return m.outputs[2]


def wet_inputs(mat, bsdf=None, strength=1.0):
    """Darken and gloss a material when the view layer's cine_wet is 1 (overcast after rain); idempotent."""
    if mat is None or not mat.use_nodes or mat.get("cine_wet"):
        return
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = bsdf or next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    wet = _attr(nodes, "cine_wet", "VIEW_LAYER").outputs["Fac"]
    k = _math(nodes, links, "MULTIPLY", wet, strength)
    bc = bsdf.inputs["Base Color"]
    src = bc.links[0].from_socket if bc.is_linked else tuple(bc.default_value)[:3]
    dark = _mix(nodes, links, k, src, (0.5, 0.5, 0.5), "MULTIPLY")
    links.new(dark, bc)
    rg = bsdf.inputs["Roughness"]
    rsrc = rg.links[0].from_socket if rg.is_linked else rg.default_value
    damp = _math(nodes, links, "SUBTRACT", 1.0, _math(nodes, links, "MULTIPLY", k, 0.7))
    links.new(_math(nodes, links, "MULTIPLY", rsrc, damp), rg)
    mat["cine_wet"] = 1


def glulam_material():
    """Spruce glulam: lamellae ~40 mm across the depth, each its own tone; grain figure along; end grain; pale honey."""
    mat = bpy.data.materials.get("CINE_glulam") or bpy.data.materials.new("CINE_glulam")
    nodes, links = _nodes(mat)
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf.outputs[0], out.inputs[0])
    lam = _attr(nodes, "lam").outputs["Fac"]
    alo = _attr(nodes, "along").outputs["Fac"]
    mr = _attr(nodes, "mrand").outputs["Fac"]
    endg = _attr(nodes, "endg").outputs["Fac"]
    q = _math(nodes, links, "DIVIDE", lam, 0.040)  # lamella index, continuous
    fl = _math(nodes, links, "FLOOR", q)
    fr = _math(nodes, links, "SUBTRACT", q, fl)
    edge = _math(nodes, links, "MINIMUM", fr, _math(nodes, links, "SUBTRACT", 1.0, fr))
    glue = _math(nodes, links, "SUBTRACT", 1.0, _math(nodes, links, "DIVIDE", edge, 0.03, clamp=True))  # thin glue line
    glue = _math(nodes, links, "POWER", glue, 3.0)
    # one tone per lamella and per member: white noise on (lamella index, member random)
    comb = nodes.new("ShaderNodeCombineXYZ")
    links.new(fl, comb.inputs[0])
    links.new(_math(nodes, links, "MULTIPLY", mr, 97.0), comb.inputs[1])
    wn = nodes.new("ShaderNodeTexWhiteNoise")
    wn.noise_dimensions = "3D"
    links.new(comb.outputs[0], wn.inputs["Vector"])
    tone = wn.outputs["Value"]
    # grain figure: flat-sawn cathedral and straight lines, along each lamella
    gv = nodes.new("ShaderNodeCombineXYZ")
    links.new(_math(nodes, links, "MULTIPLY", alo, 1.0), gv.inputs[0])
    links.new(_math(nodes, links, "MULTIPLY", fr, 1.0), gv.inputs[1])
    links.new(_math(nodes, links, "MULTIPLY", fl, 3.1), gv.inputs[2])
    wave = nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Y"
    wave.inputs["Scale"].default_value = 3.0
    wave.inputs["Distortion"].default_value = 6.0
    wave.inputs["Detail"].default_value = 3.0
    wave.inputs["Detail Scale"].default_value = 0.6
    sv = nodes.new("ShaderNodeVectorMath")
    sv.operation = "MULTIPLY"
    sv.inputs[1].default_value = (0.6, 9.0, 1.0)
    links.new(gv.outputs[0], sv.inputs[0])
    links.new(sv.outputs[0], wave.inputs["Vector"])
    grain = _math(nodes, links, "POWER", wave.outputs["Fac"], 4.0)
    # colours (linear): pale spruce, a warmer lamella, latewood lines, glue line
    base = _mix(nodes, links, _math(nodes, links, "MULTIPLY", tone, 0.9), (0.53, 0.36, 0.19), (0.66, 0.47, 0.27))
    base = _mix(nodes, links, _math(nodes, links, "MULTIPLY", mr, 0.5), base, (0.58, 0.37, 0.18))
    base = _mix(nodes, links, _math(nodes, links, "MULTIPLY", grain, 0.35), base, (0.36, 0.21, 0.09))
    base = _mix(nodes, links, _math(nodes, links, "MULTIPLY", glue, 0.6), base, (0.25, 0.15, 0.07))
    # end grain: darker, rings about the member's centre
    ring = nodes.new("ShaderNodeTexWave")
    ring.wave_type = "RINGS"
    ring.inputs["Scale"].default_value = 60.0
    ring.inputs["Distortion"].default_value = 4.0
    tc = nodes.new("ShaderNodeTexCoord")
    links.new(tc.outputs["Object"], ring.inputs["Vector"])
    ebase = _mix(nodes, links, _math(nodes, links, "MULTIPLY", ring.outputs["Fac"], 0.4), (0.34, 0.21, 0.10), (0.22, 0.13, 0.06))
    base = _mix(nodes, links, endg, base, ebase)
    links.new(base, bsdf.inputs["Base Color"])
    # roughness: not uniform; a little weathering noise
    nz = nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.6
    nz.inputs["Detail"].default_value = 6.0
    links.new(tc.outputs["Object"], nz.inputs["Vector"])
    rough = _math(nodes, links, "ADD", 0.5, _math(nodes, links, "MULTIPLY", nz.outputs["Fac"], 0.3))
    rough = _math(nodes, links, "ADD", rough, _math(nodes, links, "MULTIPLY", endg, 0.15))
    links.new(rough, bsdf.inputs["Roughness"])
    bsdf.inputs["Specular IOR Level"].default_value = 0.4
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.002
    links.new(_math(nodes, links, "ADD", grain, _math(nodes, links, "MULTIPLY", glue, -0.5)), bump.inputs["Height"])
    links.new(bump.outputs[0], bsdf.inputs["Normal"])
    wet_inputs(mat, bsdf, 0.6)
    return mat


def strake_material():
    """The hollow's strakes, posts and seats: the same spruce, sawn and weathered a little greyer (procedural grain)."""
    mat = bpy.data.materials.get("CINE_strake") or bpy.data.materials.new("CINE_strake")
    nodes, links = _nodes(mat)
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf.outputs[0], out.inputs[0])
    tc = nodes.new("ShaderNodeTexCoord")
    wave = nodes.new("ShaderNodeTexWave")
    wave.inputs["Scale"].default_value = 18.0
    wave.inputs["Distortion"].default_value = 8.0
    wave.inputs["Detail"].default_value = 4.0
    links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nz = nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    links.new(tc.outputs["Object"], nz.inputs["Vector"])
    base = _mix(nodes, links, _math(nodes, links, "MULTIPLY", wave.outputs["Fac"], 0.3), (0.42, 0.31, 0.19), (0.27, 0.19, 0.11))
    base = _mix(nodes, links, _math(nodes, links, "MULTIPLY", nz.outputs["Fac"], 0.5), base, (0.36, 0.33, 0.29))
    links.new(base, bsdf.inputs["Base Color"])
    links.new(_math(nodes, links, "ADD", 0.62, _math(nodes, links, "MULTIPLY", nz.outputs["Fac"], 0.25)), bsdf.inputs["Roughness"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.15
    links.new(wave.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs[0], bsdf.inputs["Normal"])
    wet_inputs(mat, bsdf, 0.8)
    return mat


def basswood_material():
    """The architect's model: pale basswood strip, very fine grain, matt."""
    mat = bpy.data.materials.get("CINE_basswood") or bpy.data.materials.new("CINE_basswood")
    nodes, links = _nodes(mat)
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf.outputs[0], out.inputs[0])
    mr = _attr(nodes, "mrand").outputs["Fac"]
    alo = _attr(nodes, "along").outputs["Fac"]
    lam = _attr(nodes, "lam").outputs["Fac"]
    cv = nodes.new("ShaderNodeCombineXYZ")
    links.new(_math(nodes, links, "MULTIPLY", alo, 2.0), cv.inputs[0])
    links.new(_math(nodes, links, "MULTIPLY", lam, 120.0), cv.inputs[1])
    links.new(_math(nodes, links, "MULTIPLY", mr, 50.0), cv.inputs[2])
    nz = nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 4.0
    links.new(cv.outputs[0], nz.inputs["Vector"])
    base = _mix(nodes, links, _math(nodes, links, "MULTIPLY", nz.outputs["Fac"], 0.5), (0.80, 0.68, 0.50), (0.70, 0.56, 0.38))
    base = _mix(nodes, links, _math(nodes, links, "MULTIPLY", mr, 0.35), base, (0.86, 0.75, 0.58))
    links.new(base, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.78
    bsdf.inputs["Subsurface Weight"].default_value = 0.08
    bsdf.inputs["Subsurface Radius"].default_value = (0.004, 0.002, 0.001)
    return mat


def leaf_image(shape):
    """The silhouette as a packed image. Its colour space is set before the pixels: setting it after regenerates a
    generated image (black, opaque), which had made every leaf card a solid quad."""
    name = f"CINE_leaf_{shape}"
    img = bpy.data.images.get(name)
    if img is None:
        img = bpy.data.images.new(name, LEAF.N, LEAF.N, alpha=True, float_buffer=False)
    img.colorspace_settings.name = "Non-Color"
    img.alpha_mode = "STRAIGHT"
    img.pixels.foreach_set(LEAF.rgba(shape).ravel())
    img.update()
    img.pack()
    return img


def refresh_leaf_images():
    for shape in LEAF.SHAPES:
        leaf_image(shape)
    a = np.array(bpy.data.images["CINE_leaf_ovate"].pixels[:]).reshape(LEAF.N, LEAF.N, 4)[..., 3].mean()
    print(f"CINE leaf silhouettes: ovate covers {a:.2f} of its card")


def leaf_material(name, taxon, tint):
    """A leaf card: colour from the exporter's vertex colour, the silhouette and veins from leaves.py, light through it."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nodes, links = _nodes(mat)
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = leaf_image(LEAF.shape_for(taxon))
    tex.interpolation = "Linear"
    uv = nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    links.new(uv.outputs[0], tex.inputs["Vector"])
    vc = nodes.new("ShaderNodeVertexColor")
    col = vc.outputs["Color"]
    # a little more than one green: shift by the per-leaf random in UVMap.001 if present
    shade = _mix(nodes, links, 1.0, col, tex.outputs["Color"], "MULTIPLY")
    links.new(shade, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.42
    bsdf.inputs["Specular IOR Level"].default_value = 0.45
    trans = nodes.new("ShaderNodeBsdfTranslucent")
    links.new(_mix(nodes, links, 1.0, shade, (1.25, 1.35, 0.55), "MULTIPLY"), trans.inputs["Color"])
    mix = nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = 0.32
    links.new(bsdf.outputs[0], mix.inputs[1])
    links.new(trans.outputs[0], mix.inputs[2])
    transp = nodes.new("ShaderNodeBsdfTransparent")
    amix = nodes.new("ShaderNodeMixShader")
    links.new(tex.outputs["Alpha"], amix.inputs[0])
    links.new(transp.outputs[0], amix.inputs[1])
    links.new(mix.outputs[0], amix.inputs[2])
    links.new(amix.outputs[0], out.inputs[0])
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "DITHERED"
    if hasattr(mat, "use_backface_culling"):
        mat.use_backface_culling = False
    return mat


def bark_material(name, taxon):
    """Stems: young green-brown, older grey-brown, by the wood's age in UVMap.001 (x = years, y = radius cm)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nodes, links = _nodes(mat)
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf.outputs[0], out.inputs[0])
    uv = nodes.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap.001"
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(uv.outputs[0], sep.inputs[0])
    age = _math(nodes, links, "DIVIDE", sep.outputs[0], 2.5, clamp=True)
    old = (0.16, 0.13, 0.10) if not taxon.startswith("wisteria") else (0.22, 0.20, 0.17)
    base = _mix(nodes, links, age, (0.20, 0.22, 0.07), old)
    tc = nodes.new("ShaderNodeTexCoord")
    nz = nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 90.0
    nz.inputs["Detail"].default_value = 6.0
    links.new(tc.outputs["Object"], nz.inputs["Vector"])
    base = _mix(nodes, links, _math(nodes, links, "MULTIPLY", nz.outputs["Fac"], 0.5), base, (0.09, 0.075, 0.06))
    links.new(base, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.8
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.4
    links.new(nz.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs[0], bsdf.inputs["Normal"])
    wet_inputs(mat, bsdf, 0.7)
    return mat


def flower_material(name):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nodes, links = _nodes(mat)
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    vc = nodes.new("ShaderNodeVertexColor")
    links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.5
    bsdf.inputs["Subsurface Weight"].default_value = 0.3
    bsdf.inputs["Subsurface Radius"].default_value = (0.003, 0.002, 0.001)
    links.new(bsdf.outputs[0], out.inputs[0])
    return mat


def dress_plants(objs):
    for o in objs:
        if o.type != "MESH":
            continue
        kind, _, taxon = o.name.partition(".")
        taxon = taxon.split(".")[0]
        if kind == "stems":
            m = bark_material(f"CINE_bark_{taxon}", taxon)
        elif kind == "leaves":
            m = leaf_material(f"CINE_leaf_{taxon}", taxon, None)
        elif kind == "flowers":
            m = flower_material(f"CINE_flower_{taxon}")
        else:
            continue
        o.data.materials.clear()
        o.data.materials.append(m)
        if kind == "leaves" and hasattr(o, "visible_shadow"):
            pass


def dress_hollow_materials():
    """The hollow's timber in sawn spruce; every other hollow material can go wet."""
    st = strake_material()
    for o in bpy.data.objects:
        if o.type != "MESH" or not o.name.startswith("HOL_"):
            continue
        for slot in o.material_slots:
            if slot.material and slot.material.name.startswith("HOL_timber"):
                slot.material = st
    for mat in list(bpy.data.materials):
        if mat.name.startswith(("HOL_", "BOWER_")) and "timber" not in mat.name and "water" not in mat.name:
            try:
                wet_inputs(mat, strength=1.0 if mat.name in ("HOL_ground", "HOL_setts", "HOL_edge_stone", "HOL_paving") else 0.6)
            except Exception as e:  # a material whose node tree is not a plain principled one
                print(f"CINE wet skipped {mat.name}: {e}")


# --- grass and street trees --------------------------------------------------------------------------------------------

def grass_points(site, eyes, rng):
    """Clump positions off the gravel, the water and the timber: 1.2 per m2 over the garden, 12 per m2 within 7 m of an eye,
    4 per m2 within 18 m."""
    pts = []
    R = 26.0
    n = int(math.pi * R * R * 14.0)
    a = rng.random(n) * 2 * math.pi
    r = R * np.sqrt(rng.random(n))
    pts.append(np.c_[site.c[0] + r * np.cos(a), site.c[1] + r * np.sin(a)])
    for e in eyes:
        for rad, dens in ((6.0, 70.0), (16.0, 20.0)):
            n = int(math.pi * rad * rad * dens)
            a = rng.random(n) * 2 * math.pi
            r = rad * np.sqrt(rng.random(n))
            pts.append(np.c_[e[0] + r * np.cos(a), e[1] + r * np.sin(a)])
    p = np.vstack(pts)
    sdf = site.gravel_sdf(p[:, 0], p[:, 1])
    h = site.heights(p[:, 0], p[:, 1])
    ok = (sdf > 0.12) & (h > -0.30)
    if site.boundary is not None:
        from land import inside_polygon
        ok &= inside_polygon(p[:, 0], p[:, 1], site.boundary)
    p, h = p[ok], h[ok]
    # off the timber, stones and pier feet: a ray down that meets anything but the terrain is a miss
    dg = bpy.context.evaluated_depsgraph_get()
    keep = []
    for (x, y), z in zip(p, h):
        hit, loc, nor, idx, obj, _ = bpy.context.scene.ray_cast(dg, Vector((x, y, z + 3.0)), Vector((0, 0, -1)), distance=3.3)
        if hit and obj is not None and obj.name.startswith("HOL_terrain") or not hit:
            keep.append((x, y, (loc.z if hit else z)))
    print(f"CINE grass clumps: {len(keep)} of {len(p)}")
    return np.array(keep)


def scatter(name, points, sources, col, scale=(0.8, 1.4), seed=1, align_ground=True):
    """One object: a point cloud instanced with the sources through geometry nodes, random turn and size."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in points], [], [])
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    src_col = bpy.data.collections.new(name + "_src")
    for s in sources:
        src_col.objects.link(s)
    ng = bpy.data.node_groups.new(name + "_gn", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes
    L = ng.links
    gin, gout = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    ci = N.new("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = src_col
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True
    iop = N.new("GeometryNodeInstanceOnPoints")
    iop.inputs["Pick Instance"].default_value = True
    def rv(kind, lo, hi, sd):
        n = N.new("FunctionNodeRandomValue")
        n.data_type = kind
        ins = [x for x in n.inputs if x.enabled]
        ins[0].default_value, ins[1].default_value = lo, hi
        ins[-1].default_value = sd
        return next(x for x in n.outputs if x.enabled)
    L.new(gin.outputs[0], iop.inputs["Points"])
    L.new(ci.outputs[0], iop.inputs["Instance"])
    L.new(rv("INT", 0, max(len(sources) - 1, 0), seed), iop.inputs["Instance Index"])
    L.new(rv("FLOAT_VECTOR", (-0.08, -0.08, 0.0), (0.08, 0.08, 6.283), seed + 1), iop.inputs["Rotation"])
    L.new(rv("FLOAT", scale[0], scale[1], seed + 2), iop.inputs["Scale"])
    L.new(iop.outputs[0], gout.inputs[0])
    mod = obj.modifiers.new("scatter", "NODES")
    mod.node_group = ng
    return obj


GROUPS = {  # the planting's forms, drawn with borrowed Poly Haven plants in place of the hollow's stand-in tufts
    "grass": ("grass_medium_02", "grass_medium_01"), "marginal": ("grass_medium_02",), "groundcover": ("periwinkle_plant", "celandine_01"),
    "forb": ("nettle_plant",), "low_forb": ("dandelion_01", "periwinkle_plant"),
}
FORM_GROUP = {"grass": "grass", "marginal": "marginal", "groundcover": "groundcover", "spire": "forb", "button": "forb", "umbel": "forb",
              "daisy": "forb", "plume": "forb", "screen": "forb", "bold_leaf": "forb"}


def library(asset):
    """The mesh objects of a Poly Haven plant, appended once (no LODs past 0, no geometry-node helpers)."""
    key = f"CINE_lib_{asset}"
    if key in bpy.data.collections:
        return list(bpy.data.collections[key].objects)
    path = ASSETS / "polyhaven" / "models" / asset / f"{asset}_1k.blend"
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        dst.objects = [n for n in src.objects if not any(w in n for w in ("geonodes", "geometry_nodes", "_geo", "tiny"))
                       and ("LOD0" in n or "_LOD" not in n)]
    col = bpy.data.collections.new(key)
    out = []
    for o in dst.objects:
        if o is not None and o.type == "MESH":
            o.location = (0, 0, 0)
            o.rotation_euler = (0, 0, 0)
            o.parent = None
            col.objects.link(o)
            out.append(o)
    print(f"CINE library {asset}: " + ", ".join(f"{o.name} {o.dimensions.z:.2f}" for o in out))
    return out


def replace_standins(H, site, planting, col, rng):
    """Every plant of planting.json at its place, as a borrowed plant of its form, sized to its species' height; the
    hollow's tufts with drawn heads hidden. Ferns and lily pads stay as the hollow draws them."""
    P = planting["plants"]
    names = P["species_order"]
    xs, ys = np.array(P["x_m"]), np.array(P["y_m"])
    sp_i, size = np.array(P["species"]), np.array(P["size"])
    n = 0
    for j, sid in enumerate(names):
        spec = H.garden.SPECIES.get(sid, {})
        group = FORM_GROUP.get(spec.get("form"))
        if group is None:
            continue
        lo_h, hi_h = spec.get("height_m", [0.4, 0.6])
        if group == "forb" and hi_h < 0.6:
            group = "low_forb"
        sel = sp_i == j
        if not sel.any():
            continue
        srcs = [o for a in GROUPS[group] for o in library(a)]
        mh = float(np.median([o.dimensions.z for o in srcs])) or 0.3
        # big grasses as several clumps about the plant's place, so no one borrowed clump is blown up past twice
        per = 1 if group != "grass" else int(np.clip(round(hi_h / 0.45), 1, 5))
        pts = []
        for x, y, sz in zip(xs[sel], ys[sel], size[sel]):
            for _ in range(per):
                q = np.array([x, y]) + (rng.normal(0, 0.12 * (per ** 0.5), 2) if per > 1 else 0)
                pts.append((q[0], q[1]))
        pts = np.array(pts)
        z = site.heights(pts[:, 0], pts[:, 1])
        k = min(hi_h / mh, 2.4 if group in ("grass", "marginal") else 3.5)
        scatter(f"CINE_plants_{sid}", np.c_[pts, z - 0.02], srcs, col, scale=(k * lo_h / hi_h, k), seed=17 + j)
        n += len(pts)
    for o in bpy.data.objects:
        if o.name.startswith("HOL_plants_"):
            o.hide_render = True
            o.hide_viewport = True
    print(f"CINE garden plants drawn with borrowed models: {n}")
    return n


def grass_sources():
    out = []
    for asset in ("grass_medium_01", "grass_medium_02"):
        path = ASSETS / "polyhaven" / "models" / asset / f"{asset}_1k.blend"
        with bpy.data.libraries.load(str(path), link=False) as (src, dst):
            dst.objects = [n for n in src.objects if not any(w in n for w in ("geonodes", "geometry_nodes", "_geo", "tiny"))
                           and ("LOD0" in n or "_LOD" not in n)]
        for o in dst.objects:
            if o is not None and o.type == "MESH":
                o.location = (0, 0, 0)
                o.rotation_euler = (0, 0, 0)
                out.append(o)
    print("CINE grass sources: " + ", ".join(f"{o.name} {tuple(round(d, 2) for d in o.dimensions)}" for o in out))
    return out


def street_trees(H, site, rng, col):
    """Trees outside the pocket and along its edge, so the horizon is not bare: the hollow's own borrowed tree model."""
    trees = H.variants("tree_small_02")
    shrubs = H.variants("shrub_02") + H.variants("shrub_01")[:3]
    if site.boundary is None or not trees:
        return 0
    ring, _ = H.land.resample(np.vstack([site.boundary, site.boundary[:1]]), 6.0)
    dg = bpy.context.evaluated_depsgraph_get()
    n = 0
    for p in ring[:-1]:
        d = (p - site.c) / np.linalg.norm(p - site.c)
        for out_m in (rng.uniform(2.5, 5.0), rng.uniform(9.0, 16.0), rng.uniform(22.0, 40.0)):
            q = p + d * out_m + rng.normal(0, 1.5, 2)
            hit, loc, *_rest = bpy.context.scene.ray_cast(dg, Vector((q[0], q[1], 60.0)), Vector((0, 0, -1)), distance=80)
            obj = _rest[2] if len(_rest) > 2 else None
            if hit and obj is not None and "building" in obj.name:
                continue
            z = loc.z if hit else 0.0
            var = trees[rng.integers(len(trees))]
            s = rng.uniform(9.0, 14.0) / max(var["dims"][2], 0.1)
            H.place("street_tree", var, col, (q[0], q[1], z - 0.05), rng.uniform(0, 6.28), s)
            n += 1
            if rng.random() < 0.5:
                sv = shrubs[rng.integers(len(shrubs))]
                H.place("street_shrub", sv, col, (q[0] + rng.normal(0, 2), q[1] + rng.normal(0, 2), z - 0.05), rng.uniform(0, 6.28),
                        rng.uniform(1.5, 2.6) / max(sv["dims"][2], 0.1))
    print(f"CINE street trees: {n}")
    return n


# --- light and looks ---------------------------------------------------------------------------------------------------

LOOKS = {
    # sun elevation and bearing (degrees; bearing is where the sun is, anticlockwise from east), haze density (1/m),
    # exposure, sun lamp strength and colour, sky strength
    "golden": dict(elev=8.0, bearing=215.0, haze=0.002, exposure=1.0, sun=8.5, sun_rgb=(1.0, 0.64, 0.36), sky=0.25, wet=0.0, look="AgX - Medium High Contrast"),
    "overcast": dict(elev=35.0, bearing=200.0, haze=0.006, exposure=0.6, sun=0.0, sun_rgb=(1, 1, 1), sky=0.0, wet=1.0, look="AgX - Base Contrast", grey_sky=(0.80, 0.82, 0.84), grey_strength=1.4),
    "mist": dict(elev=2.5, bearing=120.0, haze=0.05, mist_h=4.0, exposure=0.4, sun=2.2, sun_rgb=(1.0, 0.72, 0.55), sky=0.10, wet=0.5, look="AgX - Base Contrast"),
    "blue": dict(elev=-4.0, bearing=290.0, haze=0.004, exposure=2.4, sun=0.0, sun_rgb=(1, 1, 1), sky=0.6, wet=0.2, look="AgX - Medium High Contrast", lamps=True),
    "model": dict(elev=40.0, bearing=200.0, haze=0.0, exposure=0.0, sun=0.0, sun_rgb=(1, 1, 1), sky=0.0, wet=0.0, look="AgX - Base Contrast"),
}


def world_for(look):
    sc = bpy.context.scene
    w = bpy.data.worlds.get("CINE_world") or bpy.data.worlds.new("CINE_world")
    sc.world = w
    w.use_nodes = True
    nodes, links = w.node_tree.nodes, w.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputWorld")
    bg = nodes.new("ShaderNodeBackground")
    L = LOOKS[look]
    if "grey_sky" in L:  # an overcast dome: brighter overhead, a soft horizon
        tc = nodes.new("ShaderNodeTexCoord")
        sep = nodes.new("ShaderNodeSeparateXYZ")
        links.new(tc.outputs["Generated"], sep.inputs[0])
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.48
        ramp.color_ramp.elements[0].color = (0.45, 0.46, 0.46, 1)
        ramp.color_ramp.elements[1].position = 1.0
        ramp.color_ramp.elements[1].color = (*L["grey_sky"], 1)
        links.new(sep.outputs["Z"], ramp.inputs[0])
        links.new(ramp.outputs[0], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = L["grey_strength"]
    elif look == "model":  # a studio: a soft grey room
        bg.inputs["Color"].default_value = (0.55, 0.55, 0.54, 1)
        bg.inputs["Strength"].default_value = 0.35
    else:
        sky = nodes.new("ShaderNodeTexSky")
        sky.sky_type = "MULTIPLE_SCATTERING"
        sky.sun_disc = False
        sky.sun_elevation = math.radians(L["elev"])
        sky.sun_rotation = math.radians(90.0 - L["bearing"])  # Blender: rotation about Z from +Y? set so the glow sits with the sun
        sky.air_density = 1.0
        sky.aerosol_density = {"mist": 2.0, "field": 2.0, "golden": 1.2}.get(look, 0.6)
        links.new(sky.outputs[0], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = L["sky"]
        if L.get("dusk"):  # warm at the horizon to deep blue overhead, added to the physical sky's glow round the sun
            tc = nodes.new("ShaderNodeTexCoord")
            sep = nodes.new("ShaderNodeSeparateXYZ")
            links.new(tc.outputs["Generated"], sep.inputs[0])
            ramp = nodes.new("ShaderNodeValToRGB")
            cr = ramp.color_ramp
            cr.interpolation = "B_SPLINE"
            stops = [(0.0, (1.00, 0.46, 0.20)), (0.035, (0.95, 0.52, 0.36)), (0.12, (0.55, 0.45, 0.55)),
                     (0.32, (0.20, 0.27, 0.52)), (0.75, (0.035, 0.075, 0.24))]
            while len(cr.elements) < len(stops):
                cr.elements.new(0.5)
            for el, (pos, c) in zip(cr.elements, stops):
                el.position, el.color = pos, (*c, 1)
            links.new(sep.outputs["Z"], ramp.inputs[0])
            bg2 = nodes.new("ShaderNodeBackground")
            links.new(ramp.outputs[0], bg2.inputs["Color"])
            bg2.inputs["Strength"].default_value = L["dusk"]
            add = nodes.new("ShaderNodeAddShader")
            links.new(bg.outputs[0], add.inputs[0])
            links.new(bg2.outputs[0], add.inputs[1])
            bg = add
    if ARGS.get("sky"):  # a sky picture dropped in later (an equirectangular HDRI), turned by sky_turn degrees
        nodes.remove(bg) if bg.bl_idname != "ShaderNodeAddShader" else None
        env = nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(str(ARGS["sky"]), check_existing=True)
        mp = nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (0, 0, math.radians(float(ARGS.get("sky_turn", 0))))
        tc2 = nodes.new("ShaderNodeTexCoord")
        links.new(tc2.outputs["Generated"], mp.inputs[0])
        links.new(mp.outputs[0], env.inputs[0])
        bg = nodes.new("ShaderNodeBackground")
        links.new(env.outputs[0], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = float(ARGS.get("sky_strength", 1.0))
    links.new(bg.outputs[0], out.inputs["Surface"])
    haze_box(look)
    return w


def haze_box(look):
    """Aerial haze and mist in a box round the site (a world volume would swallow the sky and the sun): 360 x 360 m,
    62 m high. Mist thickens toward the ground."""
    L = LOOKS[look]
    o = bpy.data.objects.get("CINE_haze")
    if o is None:
        me = bpy.data.meshes.new("CINE_haze")
        x, y, z0, z1 = 180.0, 180.0, -3.0, 60.0
        v = [(-x, -y, z0), (x, -y, z0), (x, y, z0), (-x, y, z0), (-x, -y, z1), (x, -y, z1), (x, y, z1), (-x, y, z1)]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        me.from_pydata(v, [], f)
        o = bpy.data.objects.new("CINE_haze", me)
        bpy.context.scene.collection.objects.link(o)
        o.data.materials.append(bpy.data.materials.new("CINE_haze"))
        o.visible_shadow = True
    mat = o.data.materials[0]
    nodes, links = _nodes(mat)
    out = nodes.new("ShaderNodeOutputMaterial")
    vs = nodes.new("ShaderNodeVolumeScatter")
    vs.inputs["Anisotropy"].default_value = 0.6 if look != "mist" else 0.4
    vs.inputs["Color"].default_value = (1.0, 0.96, 0.9, 1) if look == "golden" else (0.92, 0.95, 1.0, 1)
    if L.get("mist_h"):  # density falls with height: d * (0.25 + 0.75 exp(-z / h))
        tc = nodes.new("ShaderNodeTexCoord")
        sep = nodes.new("ShaderNodeSeparateXYZ")
        links.new(tc.outputs["Object"], sep.inputs[0])
        e = _math(nodes, links, "EXPONENT", _math(nodes, links, "DIVIDE", sep.outputs["Z"], -L["mist_h"]))
        d = _math(nodes, links, "MULTIPLY", _math(nodes, links, "ADD", 0.25, _math(nodes, links, "MULTIPLY", e, 0.75)), L["haze"])
        links.new(d, vs.inputs["Density"])
    else:
        vs.inputs["Density"].default_value = L["haze"]
    links.new(vs.outputs[0], out.inputs["Volume"])
    o.hide_render = L["haze"] <= 0


def sun_for(look):
    sc = bpy.context.scene
    L = LOOKS[look]
    sun = bpy.data.objects.get("CINE_sun")
    if sun is None:
        sun = bpy.data.objects.new("CINE_sun", bpy.data.lights.new("CINE_sun", "SUN"))
        sc.collection.objects.link(sun)
    sun.data.energy = L["sun"]
    sun.data.color = L["sun_rgb"]
    sun.data.angle = math.radians(0.6)
    sun.hide_render = L["sun"] <= 0
    el, br = math.radians(L["elev"]), math.radians(L["bearing"])
    to_sun = Vector((math.cos(el) * math.cos(br), math.cos(el) * math.sin(br), math.sin(el)))
    sun.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler()
    for f in ("FTN_sun",):
        o = bpy.data.objects.get(f)
        if o:
            o.hide_render = True


def lamps(on, site):
    """Blue hour: warm lamps low under the Bower (one at each pier, aimed up into the lattice) and the city's lamp heads."""
    col = bpy.data.collections.get("CINE_lamps")
    if col is None:
        col = bpy.data.collections.new("CINE_lamps")
        bpy.context.scene.collection.children.link(col)
        for pid, p in site.piers.items():
            d = (np.asarray(p) - site.c)
            d /= np.linalg.norm(d)
            q = np.asarray(p) - d * 1.6
            lt = bpy.data.lights.new(f"CINE_up_{pid}", "SPOT")
            lt.energy = 180.0
            lt.color = (1.0, 0.62, 0.32)
            lt.spot_size = math.radians(80)
            lt.spot_blend = 0.8
            lt.shadow_soft_size = 0.08
            o = bpy.data.objects.new(f"CINE_up_{pid}", lt)
            o.location = (q[0], q[1], 0.15)
            o.rotation_euler = (Vector((-d[0] * 0.6, -d[1] * 0.6, 1.0))).to_track_quat("-Z", "Y").to_euler()
            col.objects.link(o)
        for o in [o for o in bpy.data.objects if o.name.startswith("HOL_lamp_head_")]:
            lt = bpy.data.lights.new(o.name + "_light", "POINT")
            lt.energy = 120.0
            lt.color = (1.0, 0.7, 0.42)
            lt.shadow_soft_size = 0.15
            lo = bpy.data.objects.new(o.name + "_light", lt)
            lo.location = o.matrix_world.translation - Vector((0, 0, 0.2))
            col.objects.link(lo)
        # a lantern glow on the deck: two small warm points near the bench
        bpy.context.view_layer.update()
    col.hide_render = not on


def colour_management(look):
    sc = bpy.context.scene
    vs = sc.view_settings
    try:
        vs.view_transform = "AgX"
    except TypeError:
        vs.view_transform = "Filmic"
    for name in (LOOKS[look]["look"], "AgX - Base Contrast", "None"):
        try:
            vs.look = name
            break
        except TypeError:
            continue
    vs.exposure = LOOKS[look]["exposure"]
    vs.gamma = 1.0


def apply_look(look, site):
    if not apply_look.__dict__.get("leaves"):
        refresh_leaf_images()
        apply_look.leaves = True
    world_for(look)
    sun_for(look)
    lamps(bool(LOOKS[look].get("lamps")), site)
    colour_management(look)
    bpy.context.view_layer["cine_wet"] = float(LOOKS[look]["wet"])
    model = look == "model"
    for c in bpy.data.collections:
        if c.name.startswith("HOL_") or c.name in ("CINE_plants", "CINE_grass", "CINE_trees", "CINE_people", "CINE_garden"):
            c.hide_render = model
    if bpy.data.objects.get("CINE_haze") and model:
        bpy.data.objects["CINE_haze"].hide_render = True
    for c in ("CINE_table",):
        if bpy.data.collections.get(c):
            bpy.data.collections[c].hide_render = not model
    rig = bpy.data.objects.get("CINE_rig")
    if rig:
        rig.scale = (MODEL_SCALE,) * 3 if model else (1, 1, 1)
        rig.location = MODEL_AT if model else (0, 0, 0)
    for nm, fn in (("CINE_glulam", glulam_material), ("CINE_basswood", basswood_material), ("CINE_strake", strake_material)):
        if bpy.data.materials.get(nm) is None:
            fn()
        bpy.data.materials[nm].use_fake_user = True
    for o in bpy.data.collections["CINE_bower"].objects if bpy.data.collections.get("CINE_bower") else []:
        if o.type == "MESH":
            o.data.materials.clear()
            o.data.materials.append(bpy.data.materials["CINE_basswood"] if model else bpy.data.materials["CINE_glulam"])


PLANTING = []
MODEL_SCALE = 1 / 50.0
MODEL_AT = (0.0, 0.0, 0.0)


def model_table():
    """For the model look: a 600 x 600 mm base board (white card on 12 mm ply), on a pale oiled table, a big window."""
    col = bpy.data.collections.get("CINE_table")
    if col:
        return col
    col = bpy.data.collections.new("CINE_table")
    bpy.context.scene.collection.children.link(col)
    s = MODEL_SCALE

    def slab(name, w, d, z0, z1, mat):
        me = bpy.data.meshes.new(name)
        x, y = w / 2, d / 2
        v = [(-x, -y, z0), (x, -y, z0), (x, y, z0), (-x, y, z0), (-x, -y, z1), (x, -y, z1), (x, y, z1), (-x, y, z1)]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        me.from_pydata(v, [], f)
        o = bpy.data.objects.new(name, me)
        o.data.materials.append(mat)
        col.objects.link(o)
        return o

    card = bpy.data.materials.new("CINE_card")
    n, l = _nodes(card)
    o_ = n.new("ShaderNodeOutputMaterial")
    b = n.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (0.78, 0.77, 0.73, 1)
    b.inputs["Roughness"].default_value = 0.9
    l.new(b.outputs[0], o_.inputs[0])
    ply = bpy.data.materials.new("CINE_ply")
    n, l = _nodes(ply)
    o_ = n.new("ShaderNodeOutputMaterial")
    b = n.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (0.55, 0.42, 0.28, 1)
    b.inputs["Roughness"].default_value = 0.7
    l.new(b.outputs[0], o_.inputs[0])
    table = bpy.data.materials.new("CINE_tabletop")
    n, l = _nodes(table)
    o_ = n.new("ShaderNodeOutputMaterial")
    b = n.new("ShaderNodeBsdfPrincipled")
    tc = n.new("ShaderNodeTexCoord")
    wv = n.new("ShaderNodeTexWave")
    wv.inputs["Scale"].default_value = 4.0
    wv.inputs["Distortion"].default_value = 10.0
    wv.inputs["Detail"].default_value = 4.0
    sv = n.new("ShaderNodeMapping")
    sv.inputs["Scale"].default_value = (1.0, 12.0, 1.0)
    l.new(tc.outputs["Object"], sv.inputs[0])
    l.new(sv.outputs[0], wv.inputs[0])
    mx = n.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.inputs[6].default_value = (0.42, 0.30, 0.19, 1)
    mx.inputs[7].default_value = (0.30, 0.20, 0.12, 1)
    l.new(wv.outputs["Fac"], mx.inputs[0])
    l.new(mx.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.45
    l.new(b.outputs[0], o_.inputs[0])
    slab("CINE_table_top", 2.4, 1.4, -0.04, 0.0, table).location = (0, 0.25, -0.012)
    slab("CINE_board_ply", 0.6, 0.6, -0.012, 0.0, ply)
    slab("CINE_board_card", 0.598, 0.598, 0.0, 0.0015, card)
    # the room: a window light to the south-west, a fill bounce
    win = bpy.data.lights.new("CINE_window", "AREA")
    win.shape = "RECTANGLE"
    win.size, win.size_y = 1.6, 1.2
    win.energy = 260.0
    win.color = (1.0, 0.96, 0.9)
    wo = bpy.data.objects.new("CINE_window", win)
    wo.location = (-1.4, -1.0, 0.9)
    wo.rotation_euler = (Vector((0, 0, 0.03)) - wo.location).to_track_quat("-Z", "Y").to_euler()
    col.objects.link(wo)
    return col


# --- cameras -----------------------------------------------------------------------------------------------------------

def detail_target(plants):
    """Where a climber wraps a member: the thickest stem's vertex between 1.8 and 2.6 m up nearest to a centreline."""
    P, AX, S, MEM, T = centreline_data()
    tree = kdtree.KDTree(len(P))
    for i, p in enumerate(P):
        tree.insert(p, i)
    tree.balance()
    best = None
    for o in plants:
        if o.type != "MESH" or not o.name.startswith("stems."):
            continue
        uv = o.data.uv_layers.get("UVMap.001")
        if uv is None:
            continue
        n = len(o.data.loops)
        rad = np.empty(n * 2)
        uv.data.foreach_get("uv", rad)
        rad = rad.reshape(-1, 2)[:, 1]
        vi = np.empty(n, int)
        o.data.loops.foreach_get("vertex_index", vi)
        co = np.empty(len(o.data.vertices) * 3)
        o.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        sel = np.where((rad > 0.6) & (co[vi, 2] > 1.8) & (co[vi, 2] < 2.8))[0][::40]
        for li in sel:
            v = co[vi[li]]
            p, i, d = tree.find(v)
            score = d - rad[li] * 0.01
            if best is None or score < best[0]:
                best = (score, Vector(v), i, o.name)
    if best is None:
        return Vector((3.6, -4.6, 2.2)), Vector((1, -1, 0)).normalized()
    v = best[1]
    out = Vector((v.x, v.y, 0)).normalized()
    print(f"CINE detail target {tuple(round(c, 2) for c in v)} on {best[3]}, {best[0]:.3f} m from member {best[2]}")
    return v, out


def camera_preset(name, site, extra=None):
    """eye, target, lens (mm, 36 mm on the long side), f-stop, focus distance (None: the target)."""
    c = Vector((float(site.c[0]), float(site.c[1]), 0.0))
    if name == "three_quarter":
        return dict(eye=c + Vector((15.0, -25.0, 9.0)), at=c + Vector((0.0, 0.0, 2.4)), lens=50, fstop=5.6)
    if name == "low_grass":
        return dict(eye=c + Vector((4.6, -14.6, 0.32)), at=c + Vector((0.0, -1.0, 2.9)), lens=35, fstop=2.0)
    if name == "foot_along":
        return dict(eye=c + Vector((4.1, -7.3, 1.62)), at=c + Vector((-1.6, -4.2, 3.6)), lens=24, fstop=4.0)
    if name == "inside_up":
        return dict(eye=c + Vector((0.6, -1.2, 1.55)), at=c + Vector((0.1, 0.6, 9.0)), lens=16, fstop=8.0, up=Vector((0, 1, 0)))
    if name == "top_down":
        return dict(eye=c + Vector((0.0, -0.6, 36.0)), at=c + Vector((0.0, -0.6, 0.0)), lens=35, fstop=11.0, up=Vector((0, 1, 0)))
    if name == "detail":
        v, out = extra
        eye = v + out * 1.25 + Vector((0, 0, 0.25)) + out.cross(Vector((0, 0, 1))) * 0.35
        return dict(eye=eye, at=v, lens=85, fstop=2.8)
    if name == "model":
        s = MODEL_SCALE
        return dict(eye=Vector((0.34, -0.42, 0.10)), at=Vector((0.0, 0.0, 0.045)), lens=70, fstop=2.8)
    raise KeyError(name)


def set_camera(spec):
    sc = bpy.context.scene
    cam = bpy.data.objects.get("CINE_cam")
    if cam is None:
        cam = bpy.data.objects.new("CINE_cam", bpy.data.cameras.new("CINE_cam"))
        sc.collection.objects.link(cam)
    cd = cam.data
    cd.lens = spec["lens"]
    cd.sensor_fit = "AUTO"
    cd.sensor_width = 36.0
    cd.clip_start = 0.01 if spec.get("small") else 0.05
    cd.clip_end = 2000
    eye, at = Vector(spec["eye"]), Vector(spec["at"])
    cam.location = eye
    up = spec.get("up")
    d = at - eye
    q = d.to_track_quat("-Z", "Y")
    if up is not None and abs(d.normalized().z) > 0.95:  # looking straight up or down: keep the frame's top toward `up`
        z = -d.normalized()
        x = up.cross(z).normalized()
        y = z.cross(x)
        q = Matrix((x, y, z)).transposed().to_quaternion()
    cam.rotation_euler = q.to_euler()
    cd.dof.use_dof = True
    cd.dof.focus_distance = spec.get("focus") or d.length
    cd.dof.aperture_fstop = spec["fstop"]
    cd.dof.aperture_blades = 7
    cd.dof.aperture_ratio = 1.0
    sc.camera = cam
    clear_view(eye, at)
    return cam


def clear_view(eye, at):
    """Hide the street trees that would stand in the camera's way (within 4 m of the line of sight, or 6 m of the eye)."""
    objs = list(bpy.data.collections["CINE_trees"].objects) if bpy.data.collections.get("CINE_trees") else []
    objs += [o for o in bpy.data.objects if o.name.startswith("HOL_tree")]
    seg = at - eye
    L2 = max(seg.length_squared, 1e-6)
    for o in objs:
        p = o.matrix_world.translation
        flat = Vector((p.x, p.y, min(max(p.z + 4.0, min(eye.z, at.z)), max(eye.z, at.z))))
        t = max(0.0, min(1.0, (flat - eye).dot(seg) / L2))
        d = (eye + seg * t - flat).length
        o.hide_render = d < 6.0 or (p - eye).xy.length < 12.0


# --- render settings ---------------------------------------------------------------------------------------------------

def render_settings(engine, samples, pct=100, motion=False):
    sc = bpy.context.scene
    r = sc.render
    rx, ry = (int(v) for v in ARGS.get("res", "1080x1920").split("x"))
    r.resolution_x, r.resolution_y, r.resolution_percentage = rx, ry, pct
    r.image_settings.file_format = "PNG"
    r.image_settings.color_depth = "8"
    r.image_settings.color_mode = "RGB"
    r.use_motion_blur = motion
    r.motion_blur_shutter = 0.5
    r.film_transparent = False
    if engine == "eevee":
        r.engine = "BLENDER_EEVEE"
        e = sc.eevee
        e.taa_render_samples = samples
        for attr, v in (("use_raytracing", True), ("use_shadows", True), ("use_volumetric_shadows", True),
                        ("volumetric_tile_size", "4"), ("volumetric_samples", 96), ("volumetric_end", 220.0),
                        ("shadow_ray_count", 2), ("shadow_step_count", 8), ("use_fast_gi", False)):
            if hasattr(e, attr):
                try:
                    setattr(e, attr, v)
                except (TypeError, AttributeError):
                    pass
        if hasattr(e, "ray_tracing_options"):
            e.ray_tracing_options.resolution_scale = "1"
            try:
                e.ray_tracing_method = "SCREEN"
            except Exception:
                pass
        if hasattr(e, "fast_gi_method"):
            try:
                e.fast_gi_method = "GLOBAL_ILLUMINATION"
            except Exception:
                pass
    else:
        r.engine = "CYCLES"
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type == "CUDA"
        cy = sc.cycles
        cy.device = "GPU"
        cy.samples = samples
        cy.use_adaptive_sampling = True
        cy.adaptive_threshold = 0.02
        cy.use_denoising = True
        try:
            cy.denoiser = "OPENIMAGEDENOISE"
            cy.denoising_use_gpu = True
            cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"
            cy.denoising_prefilter = "ACCURATE"
        except (TypeError, AttributeError):
            pass
        cy.max_bounces = 8
        cy.diffuse_bounces = 3
        cy.glossy_bounces = 3
        cy.transmission_bounces = 6
        cy.transparent_max_bounces = 24
        cy.volume_bounces = 1
        cy.caustics_reflective = cy.caustics_refractive = False
        cy.blur_glossy = 1.0
        cy.sample_clamp_indirect = 6.0
        cy.volume_step_rate = 4.0
        if hasattr(cy, "use_light_tree"):
            cy.use_light_tree = True
        r.use_persistent_data = True
        cy.seed = 0
        cy.use_animated_seed = False


def render_to(path):
    sc = bpy.context.scene
    sc.render.filepath = str(path)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    return time.time() - t0



# --- surreal settings: the Bower alone in a clean landscape -------------------------------------------------------------

SETTING_LOOKS = {
    # a salt flat after rain at dusk: a few centimetres of still water to the horizon
    "salt": dict(elev=0.35, bearing=165.0, haze=0.0006, exposure=0.9, sun=3.5, sun_rgb=(1.0, 0.48, 0.24), sky=0.35, dusk=1.1, wet=0.0, look="AgX - Medium High Contrast"),
    # a rounded grass hilltop above a sea of cloud, early sun
    "hill": dict(elev=6.0, bearing=200.0, haze=0.0015, exposure=1.0, sun=6.0, sun_rgb=(1.0, 0.75, 0.52), sky=0.4, wet=0.0, look="AgX - Medium High Contrast"),
    # pale dunes, a low hard sun and one long shadow
    "dunes": dict(elev=6.0, bearing=158.0, haze=0.0012, exposure=-0.3, sun=7.0, sun_rgb=(1.0, 0.74, 0.52), sky=0.2, wet=0.0, look="AgX - Medium High Contrast"),
    # a wide field of tall grass in dawn mist
    "field": dict(elev=3.0, bearing=150.0, haze=0.03, mist_h=3.0, exposure=1.0, sun=3.0, sun_rgb=(1.0, 0.72, 0.52), sky=0.25, wet=0.3, look="AgX - Base Contrast"),
}
LOOKS.update(SETTING_LOOKS)


def grid_mesh(name, half, n, height, col, mat):
    xs = np.linspace(-half, half, n)
    X, Y = np.meshgrid(xs, xs)
    Z = height(X, Y)
    verts = np.c_[X.ravel(), Y.ravel(), Z.ravel()]
    idx = np.arange(n * n).reshape(n, n)
    faces = np.c_[idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts.tolist(), [], faces.tolist())
    me.shade_smooth() if hasattr(me, "shade_smooth") else None
    o = bpy.data.objects.new(name, me)
    o.data.materials.append(mat)
    col.objects.link(o)
    return o


def _noise2(X, Y, scale, seed, octaves=4):
    """Smooth value noise in numpy (bilinear lattice, summed octaves)."""
    rng = np.random.default_rng(seed)
    out = np.zeros_like(X)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        f = (2 ** o) / scale
        G = rng.random((258, 258))
        u, v = (X * f) % 256, (Y * f) % 256
        i, j = u.astype(int), v.astype(int)
        fu, fv = u - i, v - j
        fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
        a = G[i, j] * (1 - fu) + G[i + 1, j] * fu
        b = G[i, j + 1] * (1 - fu) + G[i + 1, j + 1] * fu
        out += amp * (a * (1 - fv) + b * fv)
        tot += amp
        amp *= 0.5
    return out / tot - 0.5


def salt_material():
    """Still water a few centimetres deep over a salt crust: a mirror, broken near the camera by the crust's polygon
    ridges standing just proud. The reflection is a little less than the thing itself, as shallow water gives it: about
    12% of the surface is a dark, cool diffuse (the water's own tint over the crust), which darkens and cools the mirror,
    and a hair of roughness blurs it more the further the reflected point is from the feet."""
    mat = bpy.data.materials.new("CINE_salt")
    nodes, links = _nodes(mat)
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    tint = nodes.new("ShaderNodeBsdfDiffuse")
    tint.inputs["Color"].default_value = (0.035, 0.05, 0.075, 1)
    mix = nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.12
    links.new(bsdf.outputs[0], mix.inputs[1])
    links.new(tint.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], out.inputs[0])
    tc = nodes.new("ShaderNodeTexCoord")
    vor = nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 0.42
    vor.inputs["Randomness"].default_value = 1.0
    warp = nodes.new("ShaderNodeTexNoise")
    warp.inputs["Scale"].default_value = 0.8
    warp.inputs["Detail"].default_value = 4.0
    links.new(tc.outputs["Object"], warp.inputs["Vector"])
    wv = nodes.new("ShaderNodeVectorMath")
    wv.operation = "MULTIPLY_ADD"
    wv.inputs[1].default_value = (0.35, 0.35, 0.0)
    links.new(warp.outputs["Color"], wv.inputs[0])
    links.new(tc.outputs["Object"], wv.inputs[2])
    links.new(wv.outputs[0], vor.inputs["Vector"])
    grit = nodes.new("ShaderNodeTexNoise")
    grit.inputs["Scale"].default_value = 9.0
    links.new(tc.outputs["Object"], grit.inputs["Vector"])
    width = _math(nodes, links, "MULTIPLY", grit.outputs["Fac"], 0.03)
    ridge = _math(nodes, links, "SUBTRACT", 1.0, _math(nodes, links, "DIVIDE", vor.outputs["Distance"], width, clamp=True))
    brk = nodes.new("ShaderNodeTexNoise")
    brk.inputs["Scale"].default_value = 0.35
    brk.inputs["Detail"].default_value = 3.0
    links.new(tc.outputs["Object"], brk.inputs["Vector"])
    show = _math(nodes, links, "MULTIPLY", _math(nodes, links, "SUBTRACT", brk.outputs["Fac"], 0.58), 6.0, clamp=True)
    # no crust within 14 m of the Bower, fading in by 24 m: a ridge there reads as a smear across its reflection
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["Object"], sep.inputs[0])
    rad = _math(nodes, links, "SQRT", _math(nodes, links, "ADD", _math(nodes, links, "MULTIPLY", sep.outputs["X"], sep.outputs["X"]),
                                             _math(nodes, links, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"])))
    away = _math(nodes, links, "MULTIPLY", _math(nodes, links, "SUBTRACT", rad, 14.0), 0.1, clamp=True)
    show = _math(nodes, links, "MULTIPLY", show, away)
    ridge = _math(nodes, links, "MULTIPLY", _math(nodes, links, "MULTIPLY", ridge, show), 0.3)
    nz = nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.05
    nz.inputs["Detail"].default_value = 3.0
    links.new(tc.outputs["Object"], nz.inputs["Vector"])
    rough_mask = _math(nodes, links, "MULTIPLY", ridge, 0.8)
    links.new(_math(nodes, links, "ADD", 0.02, _math(nodes, links, "MULTIPLY", rough_mask, 0.6)), bsdf.inputs["Roughness"])
    base = _mix(nodes, links, rough_mask, (0.16, 0.16, 0.155), (0.42, 0.41, 0.39))
    links.new(base, bsdf.inputs["Base Color"])
    bsdf.inputs["IOR"].default_value = 1.33
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.01
    rip = nodes.new("ShaderNodeTexNoise")
    rip.inputs["Scale"].default_value = 3.0
    links.new(tc.outputs["Object"], rip.inputs["Vector"])
    links.new(_math(nodes, links, "ADD", _math(nodes, links, "MULTIPLY", ridge, 1.0), _math(nodes, links, "MULTIPLY", rip.outputs["Fac"], 0.02)), bump.inputs["Height"])
    links.new(bump.outputs[0], bsdf.inputs["Normal"])
    return mat


def sand_material():
    mat = bpy.data.materials.new("CINE_sand")
    nodes, links = _nodes(mat)
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf.outputs[0], out.inputs[0])
    tc = nodes.new("ShaderNodeTexCoord")
    wave = nodes.new("ShaderNodeTexWave")
    wave.inputs["Scale"].default_value = 3.5
    wave.inputs["Distortion"].default_value = 9.0
    wave.inputs["Detail"].default_value = 2.0
    links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nz = nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.4
    links.new(tc.outputs["Object"], nz.inputs["Vector"])
    base = _mix(nodes, links, _math(nodes, links, "MULTIPLY", nz.outputs["Fac"], 0.6), (0.55, 0.41, 0.27), (0.66, 0.52, 0.36))
    links.new(base, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.92
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.02
    links.new(wave.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs[0], bsdf.inputs["Normal"])
    return mat


def turf_material():
    """The hilltop's ground under the grass clumps: the hollow's own Poly Haven leafy_grass texture."""
    mat = bpy.data.materials.new("CINE_turf")
    nodes, links = _nodes(mat)
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(bsdf.outputs[0], out.inputs[0])
    folder = ASSETS / "polyhaven" / "textures" / "leafy_grass"
    tc = nodes.new("ShaderNodeTexCoord")
    mp = nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.7, 0.7, 0.7)
    links.new(tc.outputs["Object"], mp.inputs[0])
    for kind, sock in (("diff", "Base Color"), ("rough", "Roughness")):
        t = nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(folder / f"leafy_grass_{kind}_1k.jpg"), check_existing=True)
        if kind != "diff":
            t.image.colorspace_settings.name = "Non-Color"
        links.new(mp.outputs[0], t.inputs[0])
        if kind == "diff":
            links.new(_mix(nodes, links, 1.0, t.outputs[0], (0.55, 0.7, 0.4), "MULTIPLY"), bsdf.inputs[sock])
        else:
            links.new(t.outputs[0], bsdf.inputs[sock])
    return mat


def cloud_sea(col, z0=-62.0, z1=-30.0):
    """A sea of cloud below the hilltop: a slab of scattering volume with a noisy, billowing top."""
    me = bpy.data.meshes.new("CINE_clouds")
    x = 900.0
    v = [(-x, -x, z0), (x, -x, z0), (x, x, z0), (-x, x, z0), (-x, -x, z1), (x, -x, z1), (x, x, z1), (-x, x, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(v, [], f)
    o = bpy.data.objects.new("CINE_clouds", me)
    col.objects.link(o)
    mat = bpy.data.materials.new("CINE_clouds")
    nodes, links = _nodes(mat)
    out = nodes.new("ShaderNodeOutputMaterial")
    vol = nodes.new("ShaderNodeVolumePrincipled")
    tc = nodes.new("ShaderNodeTexCoord")
    sep = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tc.outputs["Object"], sep.inputs[0])
    nz = nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.018
    nz.inputs["Detail"].default_value = 6.0
    nz.inputs["Roughness"].default_value = 0.55
    links.new(tc.outputs["Object"], nz.inputs["Vector"])
    # height above the slab's floor, 0..1; the top of the cloud wanders with the noise
    hgt = _math(nodes, links, "DIVIDE", _math(nodes, links, "SUBTRACT", sep.outputs["Z"], z0), z1 - z0)
    top = _math(nodes, links, "ADD", 0.35, _math(nodes, links, "MULTIPLY", nz.outputs["Fac"], 0.9))
    dens = _math(nodes, links, "MULTIPLY", _math(nodes, links, "SUBTRACT", top, hgt), 6.0, clamp=True)
    links.new(_math(nodes, links, "MULTIPLY", dens, 0.06), vol.inputs["Density"])
    vol.inputs["Anisotropy"].default_value = 0.5
    vol.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1)
    links.new(vol.outputs[0], out.inputs["Volume"])
    o.data.materials.append(mat)
    return o


def build_setting(name, day):
    """The Bower and its planting alone in one of the surreal settings; nothing of the hollow."""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    rng = np.random.default_rng(5)
    col = bpy.data.collections.new("CINE_setting")
    bpy.context.scene.collection.children.link(col)
    bower, _ = import_glb(SNAP / "bower.glb", "CINE_bower")
    bower = [o for o in bower if o.type == "MESH"]
    glulam_attributes(bower)
    glulam_material()
    basswood_material()
    plants = []
    gp = GROWTH / f"day-{int(day):04d}.glb"
    if day and gp.exists():
        plants, _ = import_glb(gp, "CINE_plants")
        plants = [o for o in plants if o.type == "MESH"]
        dress_plants(plants)
    rig = bpy.data.objects.new("CINE_rig", None)
    bpy.context.scene.collection.objects.link(rig)
    T = tilt_matrix()
    for o in bower + plants:
        o.parent = rig
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = T @ o.matrix_basis
    if name == "salt":
        grid_mesh("CINE_ground", 3000.0, 3, lambda X, Y: X * 0.0 + 0.06, col, salt_material())
    elif name == "hill":
        def hill(X, Y):
            r = np.hypot(X, Y)
            return -34.0 * (1 - np.exp(-(r / 80.0) ** 4)) + 0.25 * _noise2(X, Y, 9.0, 3) * np.clip(r / 12.0, 0, 1)
        grid_mesh("CINE_ground", 260.0, 420, hill, col, turf_material())
        cloud_sea(col)
        pts = []
        for rad, dens in ((12.0, 45.0), (40.0, 22.0), (75.0, 6.0)):
            n = int(math.pi * rad * rad * dens)
            a, r = rng.random(n) * 6.283, rad * np.sqrt(rng.random(n))
            pts.append(np.c_[r * np.cos(a), r * np.sin(a)])
        p = np.vstack(pts)
        p = p[np.hypot(p[:, 0], p[:, 1]) > 0.4]
        z = hill(p[:, 0], p[:, 1]) - 0.02
        scatter("CINE_grass", np.c_[p, z], grass_sources(), col, scale=(0.9, 1.8), seed=9)
    elif name == "dunes":
        def dunes(X, Y):
            r = np.hypot(X, Y)
            d = 15.0 * _noise2(X * 0.8, Y * 1.6, 70.0, 11, 3) + 2.0 * np.sin(X * 0.05 + 1.5 * _noise2(X, Y, 40.0, 2))
            return d * np.clip((r - 14.0) / 30.0, 0, 1) ** 2 + 0.15 * _noise2(X, Y, 6.0, 4, 2)
        grid_mesh("CINE_ground", 700.0, 500, dunes, col, sand_material())
    elif name == "field":
        grid_mesh("CINE_ground", 1500.0, 300, lambda X, Y: 0.6 * _noise2(X, Y, 120.0, 8, 3) * np.clip(np.hypot(X, Y) / 30.0, 0, 1), col, turf_material())
        pts = []
        for rad, dens in ((12.0, 60.0), (40.0, 22.0), (90.0, 6.0)):
            n = int(math.pi * rad * rad * dens)
            a, r = rng.random(n) * 6.283, rad * np.sqrt(rng.random(n))
            pts.append(np.c_[r * np.cos(a), r * np.sin(a)])
        p = np.vstack(pts)
        p = p[np.hypot(p[:, 0], p[:, 1]) > 0.6]
        srcs = [o for o in library("grass_medium_02")]
        scatter("CINE_grass", np.c_[p, np.zeros(len(p)) - 0.02], srcs, col, scale=(2.0, 3.2), seed=12)
        print(f"CINE field grass points: {len(p)}")
    bpy.context.view_layer.update()
    print(f"CINE setting {name}: {len(bower)} members, {len(plants)} plant meshes")
    return SimpleNamespace(c=np.zeros(2), piers={}), plants


SETTING_CAMS = {
    "salt": dict(eye=Vector((9.0, -30.0, 1.05)), at=Vector((0.0, 0.0, 2.0)), lens=40, fstop=8.0),
    "hill": dict(eye=Vector((8.0, -23.0, 1.45)), at=Vector((0.0, 0.0, 2.2)), lens=35, fstop=5.6),
    "dunes": dict(eye=Vector((-14.0, -30.0, 2.2)), at=Vector((0.0, 0.0, 2.8)), lens=40, fstop=8.0),
    "field": dict(eye=Vector((6.0, -22.0, 1.25)), at=Vector((0.0, 0.0, 3.0)), lens=35, fstop=2.8, focus=21.0),
}


# --- the Bower coming together ------------------------------------------------------------------------------------------

def assembly_order():
    d = json.loads((TOP / "drawings-in-code" / "scenes" / "six-bay-meadow-v2" / "assembly.json").read_text(encoding="utf-8"))
    return d["members"]


def member_objects():
    col = bpy.data.collections.get("CINE_bower")
    return {o.name[3:] if o.name.startswith("TM_") else o.name: o for o in (col.objects if col else [])}


def assembly_state(k, arriving=0.0):
    """Members 0..k-1 of the building order in place, member k (if arriving > 0) on its way in from its 'from'
    offset (0 = at the start of its approach, 1 = settled), the rest absent. k = None: everything."""
    order = assembly_order()
    objs = member_objects()
    T = tilt_matrix_cached()
    missing = [m["id"] for m in order if m["id"] not in objs]
    if missing:
        print(f"CINE assembly: {len(missing)} members not found as objects, e.g. {missing[:3]}")
    for i, m in enumerate(order):
        o = objs.get(m["id"])
        if o is None:
            continue
        if k is None or i < k:
            o.hide_render = False
            o.matrix_basis = T
        elif i == k and arriving > 0:
            u = arriving
            e = 1 - (1 - u) ** 3  # comes in fast, settles
            off = Vector(m.get("from", (0, 0, 1.5))) * (1 - e)
            o.hide_render = False
            o.matrix_basis = T @ Matrix.Translation(off)
        else:
            o.hide_render = True


_T = []


def tilt_matrix_cached():
    if not _T:
        _T.append(tilt_matrix())
    return _T[0]


def show_plants(on):
    c = bpy.data.collections.get("CINE_plants")
    if c:
        c.hide_render = not on


# --- build -------------------------------------------------------------------------------------------------------------

def build(day, eyes_for, people=False):
    H = load_hollow()
    site, planting, m = build_land(H, people=people)
    PLANTING[:] = [planting]
    rng = np.random.default_rng(11)
    # the Bower
    bower, bcol = import_glb(SNAP / "bower.glb", "CINE_bower")
    bower = [o for o in bower if o.type == "MESH"]
    glulam_attributes(bower)
    glulam_material()
    basswood_material()
    # the plants
    pcol = None
    plants = []
    gp = GROWTH / f"day-{int(day):04d}.glb"
    if gp.exists():
        plants, pcol = import_glb(gp, "CINE_plants")
        plants = [o for o in plants if o.type == "MESH"]
        dress_plants(plants)
    else:
        print(f"CINE no growth file {gp}: the Bower is bare")
    rig = bpy.data.objects.new("CINE_rig", None)
    bpy.context.scene.collection.objects.link(rig)
    T = tilt_matrix()
    for o in bower + plants:
        o.parent = rig
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = T @ o.matrix_basis
    bpy.context.view_layer.update()
    dress_hollow_materials()
    # surroundings
    tcol = bpy.data.collections.new("CINE_trees")
    bpy.context.scene.collection.children.link(tcol)
    street_trees(H, site, rng, tcol)
    # grass
    gcol = bpy.data.collections.new("CINE_grass")
    bpy.context.scene.collection.children.link(gcol)
    src = grass_sources()
    hidden = bpy.data.collections.new("CINE_sources")
    bpy.context.scene.collection.children.link(hidden)
    hidden.hide_render = True
    hidden.hide_viewport = True
    detail = detail_target(plants) if plants else (Vector((3.6, -4.6, 2.2)), Vector((1, -1, 0)).normalized())
    if detail is not None and plants:
        detail = ((T @ detail[0].to_4d()).to_3d(), detail[1])
    eyes = [camera_preset(n, site, detail)["eye"] for n in eyes_for if n not in ("model",)]
    pts = grass_points(site, [(e.x, e.y) for e in eyes if e.z < 5], rng)
    if len(pts) and src:
        g = scatter("CINE_grass", pts, src, gcol, scale=(0.55, 1.15), seed=4)
        for s in src:
            if s.name in bpy.context.scene.collection.objects:
                bpy.context.scene.collection.objects.unlink(s)
    gpl = bpy.data.collections.new("CINE_garden")
    bpy.context.scene.collection.children.link(gpl)
    replace_standins(H, site, PLANTING[0], gpl, rng)
    model_table()
    bpy.context.view_layer.update()
    return site, detail


def tag_for(look, cam, engine, samples):
    return f"{look}-{cam}-{engine}{samples}"


def main():
    t_start = time.time()
    shots = [s.split(":") for s in ARGS.get("shots", "golden:three_quarter").split(",") if s]
    move = ARGS.get("move")
    engine = ARGS.get("engine", "cycles")
    samples = int(ARGS.get("samples", 64 if engine == "cycles" else 64))
    pct = int(ARGS.get("pct", 100))
    day = int(ARGS.get("day", 3415))
    folder = OUT / ARGS.get("folder", "stills")
    folder.mkdir(parents=True, exist_ok=True)
    cams = sorted({sh[1] for sh in shots if sh[1] not in SETTING_CAMS} | ({move.split(":")[1]} if move else set()))
    take_lock()
    setting = ARGS.get("setting")
    if setting:
        site, _pl = build_setting(setting, day)
        detail = (Vector((3.6, -4.6, 2.2)), Vector((1, -1, 0)))
    elif ARGS.get("blend"):
        bpy.ops.wm.open_mainfile(filepath=str(ARGS["blend"]))
        H = load_hollow()
        site = H.land.Site(H.land.load_design(H.DESIGN))
        sc = bpy.context.scene
        detail = (Vector(sc["cine_detail_at"]), Vector(sc["cine_detail_out"]))
    else:
        site, detail = build(day, cams, people=ARGS.get("people") == "1")
        bpy.context.scene["cine_detail_at"] = list(detail[0])
        bpy.context.scene["cine_detail_out"] = list(detail[1])
    print(f"CINE scene ready in {time.time() - t_start:.1f} s", flush=True)
    if ARGS.get("save") == "1":
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT / f"scene-day{day:04d}.blend"), compress=True)
    timings = []
    for shot in shots:
        look, cam, extra = shot[0], shot[1], (shot[2] if len(shot) > 2 else "")
        if len(shot) > 3 and shot[3]:
            samples = int(shot[3])
        if len(shot) > 4 and shot[4]:
            ARGS["res"] = shot[4]
        apply_look(look, site)
        spec = SETTING_CAMS[cam] if cam in SETTING_CAMS else camera_preset("model" if look == "model" else cam, site, detail)
        set_camera(spec)
        if extra.startswith("asm"):  # asm<k>[@<arriving 0..1>]: the building part-way, bare
            k, _, u = extra[3:].partition("@")
            assembly_state(int(k) if k != "all" else None, float(u or 0))
            show_plants(False)
        elif extra == "bare":
            assembly_state(None)
            show_plants(False)
        else:
            assembly_state(None)
            show_plants(True)
        render_settings(engine, samples, pct)
        path = folder / f"{tag_for(look, cam, engine, samples)}{('-' + extra.replace('@', 'at')) if extra else ''}-{ARGS.get('res', '1080x1920')}{ARGS.get('tag', '')}.png"
        secs = render_to(path)
        timings.append({"look": look, "cam": cam, "extra": extra, "res": ARGS.get("res", "1080x1920"), "engine": engine, "samples": samples, "pct": pct, "seconds": round(secs, 1), "file": str(path)})
        print(f"CINE RENDERED {path.name} in {secs:.1f} s", flush=True)
    if move:
        _, cam, look, nframes, degrees = move.split(":")
        nframes, degrees = int(nframes), float(degrees)
        apply_look(look, site)
        spec = camera_preset(cam, site, detail)
        c = Vector((float(site.c[0]), float(site.c[1]), 0.0))
        mfolder = OUT / "moves" / f"{cam}-{look}-{engine}{samples}"
        mfolder.mkdir(parents=True, exist_ok=True)
        render_settings(engine, samples, pct, motion=True)
        sc = bpy.context.scene
        sc.frame_start, sc.frame_end = 1, nframes
        sc.render.fps = 30
        camobj = set_camera(spec)
        for f in range(0, nframes + 2):  # keyed every frame, eased, so motion blur sees the true path
            u = f / max(nframes - 1, 1)
            ease = u * u * (3 - 2 * u)
            a = math.radians(degrees) * (ease - 0.5)
            R = Matrix.Rotation(a, 4, "Z")
            s2 = dict(spec)
            s2["eye"] = c + (R @ (Vector(spec["eye"]) - c).to_4d()).to_3d()
            s2["at"] = c + (R @ (Vector(spec["at"]) - c).to_4d()).to_3d()
            set_camera(s2)
            camobj.keyframe_insert("location", frame=f + 1)
            camobj.keyframe_insert("rotation_euler", frame=f + 1)
        sc.render.filepath = str(mfolder / "f")
        t0 = time.time()
        bpy.ops.render.render(animation=True)
        secs = time.time() - t0
        timings.append({"move": move, "engine": engine, "samples": samples, "pct": pct, "frames": nframes, "seconds": round(secs, 1),
                        "per_frame": round(secs / nframes, 1), "folder": str(mfolder)})
        print(f"CINE MOVE {nframes} frames in {secs:.1f} s", flush=True)
    log = OUT / "timings.jsonl"
    with log.open("a", encoding="utf-8") as fh:
        for t in timings:
            t["build_s"] = round(t_start and (time.time() - t_start), 1)
            fh.write(json.dumps(t) + "\n")
    print("CINE DONE " + json.dumps(timings))


if __name__ == "__main__":
    try:
        main()
    finally:
        drop_lock()
