"""the-build: the grown Bower on the salt flat, cut to bare water, the 111 members arriving on the beats, the climbers
growing back to day 3415, and a last frame that leads into the first.

    blender --background --factory-startup --python collage/cine/film.py -- [frames=a-b] [samples=16] [res=720x1280]
        [plan=1]      write arrivals.json and the plan only, render nothing
        [still=f]     render one frame to stills/ for a look (no lock juggling beyond the one run)

Resume-safe: frames that exist are skipped. One Blender run renders the frames asked for (a chunk); the heavy lock is
taken for the run and released at its end (film_chunks.sh runs the chunks). Frames go to collage/out/cine/the-build/frames/
as JPEG (quality 92). The first run saves the built scene (the-build.blend) so later chunks only load it.

Timing (30 fps, 580 frames): the song's beats from collage/beats/aruarian-dance-nujabes.json, 32 beats starting at
beat 96 (counted from 1, so index 95), each beat position rounded to a frame. Frame 1 is beat 1.
  beats 1-4    the finished Bower, day 3415, the camera drifting
  beat 5       hard cut to the empty flat; half a beat of water and sky
  beats 5-20   the members arrive in assembly.json's order, on subdivisions of the beat, the rhythm tightening
  beat 20      the crown, alone, then a beat of stillness
  beats 21-31  the climbers grow, summers only, quick at first and settling (the reveal glb: one mesh, a day threshold)
  beat 32      holds; frame 580 leads into frame 1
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

ARGS = S.ARGS
FPS = 30
NFR = 580
OUTF = S.OUT / "the-build"
FRAMES = OUTF / "frames"
BLEND = OUTF / "the-build.blend"
LAST_DAY = 3415
APPROACH = 7  # frames a member takes from the start of its approach to settling
BEATS_JSON = S.TOP / "collage" / "beats" / "aruarian-dance-nujabes.json"
FIRST_BEAT = 96  # counted from 1


# --- the beat grid --------------------------------------------------------------------------------------------------

def beat_times():
    d = json.loads(BEATS_JSON.read_text(encoding="utf-8"))
    d = next(iter(d.values())) if "beats" not in d else d
    t = np.array(d["beats"], float)
    return t[FIRST_BEAT - 1:FIRST_BEAT - 1 + 33]


BT = None


def frame_of(b):
    """Beat position b (1 = the first beat, 5.5 = half way through beat 5) -> frame number (frame 1 = beat 1)."""
    global BT
    if BT is None:
        BT = beat_times()
    i = int(math.floor(b)) - 1
    i = min(max(i, 0), len(BT) - 2)
    t = BT[i] + (b - 1 - i) * (BT[i + 1] - BT[i])
    return int(round((t - BT[0]) * FPS)) + 1


# --- the arrivals ---------------------------------------------------------------------------------------------------

def slots(start, stop, step):
    out, b = [], start
    while b <= stop + 1e-9:
        out.append(round(b, 4))
        b += step
    return out


def schedule():
    """[(member dict, landing beat position)] in assembly.json's order, every landing on a subdivision of the beat."""
    order = S.assembly_order()
    fam = [m["family"] for m in order]
    arches = [m for m in order if m["family"] == "arch"]
    hoops = [m for m in order if m["family"] == "hoop"]
    rings = [m for m in order if m["family"] == "ring"]
    crown = [m for m in order if m["family"] == "crown"]
    rest = [m for m in order if m["family"] not in ("arch", "hoop", "ring", "crown")]
    assert fam[:12] == ["arch"] * 12 and fam[-1] == "crown", "assembly order is not arches first and crown last"
    plan = []
    plan += list(zip(arches, slots(5.5, 11.0, 0.5)))                 # pairs per beat, on the half-beat and the beat
    plan += list(zip(hoops, slots(11.25, 14.0, 0.25)))               # quarter-beats
    plan += list(zip(rings, [14.5, 15.5]))                            # single, room to breathe
    # the fast run: quarter-beats with two members each, then eighth-beats with more, landing together
    q = slots(16.0, 17.5, 0.25)
    e = slots(17.625, 19.75, 0.125)
    nq = 2 * len(q)
    groups = [rest[i:i + 2] for i in range(0, min(nq, len(rest)), 2)]
    tail = rest[nq:]
    groups += [list(g) for g in np.array_split(np.array(tail, dtype=object), len(e))] if tail else []
    for g, b in zip(groups, q + e):
        plan += [(m, b) for m in g]
    plan += [(crown[0], 20.0)]
    assert len(plan) == len(order) == len({m["id"] for m, _ in plan}), "every member once"
    return plan


def write_arrivals(plan):
    OUTF.mkdir(parents=True, exist_ok=True)
    rows = []
    for m, b in plan:
        f = frame_of(b)
        rows.append({"id": m["id"], "kind": m["family"], "length_m": m["lengthM"], "beat": b, "landing_frame": f,
                     "time_s": round((f - 1) / FPS, 4), "approach_from_frame": f - APPROACH})
    doc = {"film": "the-build", "fps": FPS, "frames": NFR, "song": "Aruarian Dance - Nujabes",
           "song_beats_used": f"beats {FIRST_BEAT}..{FIRST_BEAT + 31} counted from 1 in {BEATS_JSON.name}; frame 1 = beat {FIRST_BEAT} at {beat_times()[0]:.4f} s into the song",
           "beat_frames": {str(k): frame_of(k) for k in range(1, 33)},
           "note": "landing_frame: the frame the member settles (its knock); it comes in along its approach offset (assembly.json 'from') over the 7 frames before.",
           "arrivals": rows}
    (OUTF / "arrivals.json").write_text(json.dumps(doc, indent=1), encoding="utf-8")
    return rows


# --- growth: which day each frame shows ------------------------------------------------------------------------------

def summers():
    """Day windows, one per year: planting (day 11) to the end of August in the first year; mid-May to the end of
    August after; the last ends at day 3415 (6 July 2036)."""
    import datetime as dt
    d0 = dt.date(2027, 3, 1)
    win = []
    for y in range(2027, 2037):
        a = 11 if y == 2027 else (dt.date(y, 5, 15) - d0).days
        b = min((dt.date(y, 8, 31) - d0).days, LAST_DAY)
        win.append((a, b))
    return win


def day_for(f):
    g0, g1 = frame_of(21), frame_of(31)
    if f < frame_of(5):
        return LAST_DAY
    if f < g0:
        return None  # no plants
    u = min(max((f - g0) / (g1 - g0), 0.0), 1.0)
    s = 1 - (1 - u) ** 2  # quick at first, settling
    win = summers()
    lens = np.array([b - a for a, b in win], float)
    pos = s * lens.sum()
    for (a, b), L in zip(win, lens):
        if pos <= L + 1e-9:
            return a + pos
        pos -= L
    return LAST_DAY


# --- the camera: one slow drift, the only cut at beat 5 --------------------------------------------------------------

def cam_at(f):
    """Frames from beat 5 to 580 travel A -> B; frames 1 .. beat 5 carry on from B at the same speed, so that 580 runs
    into 1 with no join. A slow arc of 9 degrees round the Bower, low, the reflection whole."""
    b5 = frame_of(5)
    span = (NFR - b5 + 1) + (b5 - 1)  # = NFR
    k = (f - b5) if f >= b5 else (NFR - b5 + 1) + (f - 1)
    u = k / span
    base = S.SETTING_CAMS["salt"]
    a = math.radians(-4.5 + 9.0 * u)
    R = Matrix.Rotation(a, 4, "Z")
    eye = (R @ Vector(base["eye"]).to_4d()).to_3d()
    at = (R @ Vector(base["at"]).to_4d()).to_3d()
    return dict(base, eye=eye, at=at)


# --- the reveal planting ---------------------------------------------------------------------------------------------

def _gn_math(N, L, op, a, b=None, clamp=False):
    m = N.new("ShaderNodeMath")
    m.operation = op
    m.use_clamp = clamp
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            m.inputs[i].default_value = x
        else:
            L.new(x, m.inputs[i])
    return m.outputs[0]


def _named(N, name, kind="FLOAT"):
    n = N.new("GeometryNodeInputNamedAttribute")
    n.data_type = kind
    n.inputs["Name"].default_value = name
    return n.outputs["Attribute"]


def reveal_group(kind, swap):
    """Geometry nodes: keep what is out on 'Day'; stems at their girth on that day (the simulator's thickening rule,
    export_growth.mjs --reveal)."""
    name = f"CINE_reveal_{kind}"
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    sd = ng.interface.new_socket("Day", in_out="INPUT", socket_type="NodeSocketFloat")
    sd.default_value = float(LAST_DAY)
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N, L = ng.nodes, ng.links
    gin, gout = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
    dv = N.new("ShaderNodeValue")  # the day, set on the node (Blender 5 modifiers take no id-property writes)
    dv.name = "day"
    dv.outputs[0].default_value = float(LAST_DAY)
    day = dv.outputs[0]
    born = _named(N, "_BORN")
    died = _named(N, "_DIED")
    start = born if kind != "flowers" else _named(N, "_OPEN")
    out_ = _gn_math(N, L, "MULTIPLY", _gn_math(N, L, "LESS_THAN", day, start), 1.0)
    gone = _gn_math(N, L, "GREATER_THAN", day, _gn_math(N, L, "SUBTRACT", died, 0.0001))
    hide = _gn_math(N, L, "MAXIMUM", out_, gone)
    dele = N.new("GeometryNodeDeleteGeometry")
    dele.domain = "POINT"
    geo = gin.outputs["Geometry"]
    if kind == "stems":
        TIP, EXP, LAST = 0.0025, 1.35, 3593.0
        rf = _named(N, "_RFINAL")
        away = _named(N, "_AWAY", "FLOAT_VECTOR")
        radial = _named(N, "_RADIAL", "FLOAT_VECTOR")
        if swap:  # glTF axes (x, z up, -y north) to Blender's (x, y north, z up)
            def sw(v):
                sep = N.new("ShaderNodeSeparateXYZ")
                L.new(v, sep.inputs[0])
                com = N.new("ShaderNodeCombineXYZ")
                L.new(sep.outputs["X"], com.inputs["X"])
                L.new(_gn_math(N, L, "MULTIPLY", sep.outputs["Z"], -1.0), com.inputs["Y"])
                L.new(sep.outputs["Y"], com.inputs["Z"])
                return com.outputs[0]
            away, radial = sw(away), sw(radial)

        def radius(d):
            span = _gn_math(N, L, "MAXIMUM", _gn_math(N, L, "SUBTRACT", LAST, born), 1.0)
            age = _gn_math(N, L, "DIVIDE", _gn_math(N, L, "SUBTRACT", d, born), span, clamp=True)
            grow = _gn_math(N, L, "MULTIPLY", _gn_math(N, L, "MAXIMUM", _gn_math(N, L, "SUBTRACT", rf, TIP), 0.0), _gn_math(N, L, "POWER", age, EXP))
            on = _gn_math(N, L, "SUBTRACT", d, born, clamp=True)
            return _gn_math(N, L, "MULTIPLY", _gn_math(N, L, "ADD", grow, TIP), on)
        rd, rL = radius(day), radius(float(LAST_DAY))
        dr = _gn_math(N, L, "SUBTRACT", rd, rL)
        v1 = N.new("ShaderNodeVectorMath")
        v1.operation = "SCALE"
        L.new(away, v1.inputs[0])
        L.new(dr, v1.inputs["Scale"])
        v2 = N.new("ShaderNodeVectorMath")
        v2.operation = "SCALE"
        L.new(radial, v2.inputs[0])
        L.new(dr, v2.inputs["Scale"])
        va = N.new("ShaderNodeVectorMath")
        va.operation = "ADD"
        L.new(v1.outputs[0], va.inputs[0])
        L.new(v2.outputs[0], va.inputs[1])
        sp = N.new("GeometryNodeSetPosition")
        L.new(geo, sp.inputs["Geometry"])
        L.new(va.outputs[0], sp.inputs["Offset"])
        geo = sp.outputs["Geometry"]
    L.new(geo, dele.inputs["Geometry"])
    L.new(hide, dele.inputs["Selection"])
    L.new(dele.outputs[0], gout.inputs[0])
    return ng


def axis_swap_needed(o):
    """Are _AWAY/_RADIAL still in glTF axes? A ring's vertices share a centre: pos - RADIAL*r should agree between
    neighbouring vertices, far better in the right axes."""
    me = o.data
    n = len(me.vertices)
    if n < 100 or "_RADIAL" not in me.attributes or "_RFINAL" not in me.attributes:
        return None
    co = np.empty(n * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    R = np.empty(n * 3)
    me.attributes["_RADIAL"].data.foreach_get("vector", R)
    R = R.reshape(-1, 3)
    rf = np.empty(n)
    me.attributes["_RFINAL"].data.foreach_get("value", rf)
    Rs = np.c_[R[:, 0], -R[:, 2], R[:, 1]]
    def spread(V):
        c = co - V * rf[:, None]
        d = np.linalg.norm(np.diff(c, axis=0), axis=1)
        return float(np.median(d))
    a, b = spread(R), spread(Rs)
    print(f"CINE axis check on {o.name}: neighbour centre spread as written {a * 1000:.2f} mm, swapped {b * 1000:.2f} mm")
    return b < a


def build_reveal():
    rp = S.GROWTH / f"reveal-{LAST_DAY}.glb"
    if not rp.exists():
        raise SystemExit(f"CINE no reveal file {rp}: run node collage/cine/export_growth.mjs --reveal={LAST_DAY}")
    objs, col = S.import_glb(rp, "CINE_plants")
    objs = [o for o in objs if o.type == "MESH"]
    S.dress_plants(objs)
    swap = None
    for o in objs:
        if o.name.startswith("stems.") and swap is None:
            swap = axis_swap_needed(o)
    swap = bool(swap)
    for o in objs:
        kind = o.name.split(".")[0]
        mod = o.modifiers.new("reveal", "NODES")
        mod.node_group = reveal_group(kind, swap)
    print(f"CINE reveal planting: {len(objs)} meshes, vectors swapped {swap}")
    return objs


def set_day(objs, d):
    for o in objs:
        mod = o.modifiers.get("reveal")
        if mod is None:
            continue
        node = mod.node_group.nodes.get("day")
        if node is not None and d is not None and node.outputs[0].default_value != float(d):
            node.outputs[0].default_value = float(d)
        o.hide_render = d is None


# --- build, animate, render ------------------------------------------------------------------------------------------

def build():
    if BLEND.exists():
        bpy.ops.wm.open_mainfile(filepath=str(BLEND))
        plants = [o for o in bpy.data.objects if o.modifiers.get("reveal")]
        return plants
    site, _ = S.build_setting("salt", 0)  # no day file: the reveal planting instead
    plants = build_reveal()
    rig = bpy.data.objects["CINE_rig"]
    T = S.tilt_matrix_cached()
    for o in plants:
        o.parent = rig
        o.matrix_parent_inverse = Matrix.Identity(4)
        o.matrix_basis = T @ o.matrix_basis
    S.apply_look("salt", site)
    animate(schedule())
    OUTF.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), compress=True)
    return plants


def animate(plan):
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, NFR
    sc.render.fps = FPS
    objs = S.member_objects()
    b5 = frame_of(5)
    for m, b in plan:
        o = objs[m["id"]]
        land = frame_of(b)
        off = Vector(m.get("from", (0, 0, 1.5)))
        o.delta_location = (0, 0, 0)
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=1)
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=b5)
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=land - APPROACH)
        for k in range(APPROACH + 1):
            u = k / APPROACH
            e = 1 - (1 - u) ** 3
            o.delta_location = off * (1 - e)
            o.keyframe_insert("delta_location", frame=land - APPROACH + k)
        o.delta_location = (0, 0, 0)
        o.keyframe_insert("delta_location", frame=1)
        ad = o.animation_data.action
        for fc in getattr(ad, "fcurves", []):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT" if fc.data_path == "hide_render" else "LINEAR"
    cam = None
    for f in range(1, NFR + 1):
        cam = S.set_camera(cam_at(f))
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
    # no motion blur across the cut at beat 5: the camera's two keys either side are a jump
    for fc in getattr(cam.animation_data.action, "fcurves", []):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


def render_frames(frames, samples, res):
    plants = build()
    S.ARGS["res"] = res
    S.render_settings("cycles", samples, 100, motion=True)
    sc = bpy.context.scene
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 92
    sc.cycles.adaptive_threshold = 0.03
    FRAMES.mkdir(parents=True, exist_ok=True)
    b5 = frame_of(5)
    done = []
    def whole(p):  # a whole JPEG ends with the FF D9 marker; a write cut short by a full disk does not
        if not p.exists() or p.stat().st_size < 2000:
            return False
        with p.open("rb") as fh:
            fh.seek(-2, 2)
            return fh.read(2) == b"\xff\xd9"

    for f in frames:
        path = FRAMES / f"f{f:04d}.jpg"
        if whole(path):
            continue
        if path.exists():
            print(f"CINE frame {f} on disk is not a whole JPEG: rendering it again", flush=True)
            path.unlink()
        sc.frame_set(f)
        set_day(plants, day_for(f))
        sc.render.use_motion_blur = f not in (b5, b5 - 1)
        t0 = time.time()
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        if not whole(path):
            path.unlink(missing_ok=True)
            print(f"CINE Error: frame {f} was not written whole (disk full?): stopping the chunk", flush=True)
            raise SystemExit(4)
        done.append((f, round(time.time() - t0, 1)))
        print(f"CINE FRAME {f} day {day_for(f)} in {done[-1][1]} s", flush=True)
    return done


def main():
    plan = schedule()
    rows = write_arrivals(plan)
    print(f"CINE arrivals: {len(rows)}, first landing frame {rows[0]['landing_frame']}, crown {rows[-1]['landing_frame']}, beat 21 at frame {frame_of(21)}")
    if ARGS.get("plan") == "1":
        for f in (1, frame_of(5), frame_of(21), frame_of(26), frame_of(31), NFR):
            print(f"CINE frame {f}: day {day_for(f)}")
        return
    S.take_lock()
    a, b = (int(x) for x in ARGS.get("frames", f"1-{NFR}").split("-"))
    if ARGS.get("still"):
        a = b = int(ARGS["still"])
    frames = range(a, b + 1)
    if ARGS.get("list"):  # out of order, e.g. a preview of each section; later chunks skip these
        frames = [int(x) for x in ARGS["list"].split(",")]
        a, b = frames[0], frames[-1]
    t0 = time.time()
    done = render_frames(frames, int(ARGS.get("samples", 16)), ARGS.get("res", "720x1280"))
    with (S.OUT / "timings.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"film": "the-build", "frames": f"{a}-{b}", "rendered": len(done), "seconds": round(time.time() - t0, 1),
                             "per_frame": done, "samples": ARGS.get("samples", 16), "res": ARGS.get("res", "720x1280")}) + "\n")
    print(f"CINE CHUNK DONE {a}-{b}: {len(done)} frames in {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    try:
        main()
    finally:
        S.drop_lock()
