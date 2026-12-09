# Reads a reveal glb (export_growth.mjs --reveal) into Blender and says what each object carries.
#
#   blender --background --factory-startup --python collage/cine/check_reveal.py -- collage/out/cine/growth/reveal-3415.glb
#
# For every mesh: vertices, faces, and each attribute with its domain, type and range. Then, for one stem mesh, the
# position of its vertices worked out from the attributes for the reveal day itself, set against POSITION (they must
# agree), and how many of its vertices have appeared by a few days of the run.
import sys

import bpy
import numpy as np

path = sys.argv[sys.argv.index('--') + 1]
revealTo = float(sys.argv[sys.argv.index('--') + 2]) if len(sys.argv) > sys.argv.index('--') + 2 else 3415.0
TIP, EXP, LAST = 0.0025, 1.35, 3593.0

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)


def values(a):
    n = len(a.data)
    if a.data_type == 'FLOAT':
        v = np.empty(n, np.float32)
        a.data.foreach_get('value', v)
        return v
    if a.data_type == 'FLOAT_VECTOR':
        v = np.empty(n * 3, np.float32)
        a.data.foreach_get('vector', v)
        return v.reshape(n, 3)
    if a.data_type == 'FLOAT2':
        v = np.empty(n * 2, np.float32)
        a.data.foreach_get('vector', v)
        return v.reshape(n, 2)
    if a.data_type in ('FLOAT_COLOR', 'BYTE_COLOR'):
        v = np.empty(n * 4, np.float32)
        a.data.foreach_get('color', v)
        return v.reshape(n, 4)
    return None


def radius(born, fin, d):
    age = np.clip((d - born) / np.maximum(LAST - born, 1), 0, 1)
    return (TIP + np.maximum(fin - TIP, 0) * age ** EXP) * np.clip(d - born, 0, 1)


# the stems of a day file, to set the reveal file's stems worked out for that day against (extent per mesh, z up)
DAY = 1951.0
dayfile = {}
try:
    import json, struct
    with open(path.replace('reveal-3415', 'day-1951'), 'rb') as f:
        b = f.read()
    jl = struct.unpack_from('<I', b, 12)[0]
    j = json.loads(b[20:20 + jl])
    for m in j['meshes']:
        if m['name'].startswith('stems.'):
            a = j['accessors'][m['primitives'][0]['attributes']['POSITION']]
            lo, hi = a['min'], a['max']
            dayfile[m['name']] = (np.array([lo[0], -hi[2], lo[1]]), np.array([hi[0], -lo[2], hi[1]]))
except OSError:
    pass
for o in sorted(bpy.context.scene.objects, key=lambda o: o.name):
    if o.type != 'MESH':
        continue
    me = o.data
    print(f'OBJ {o.name}: {len(me.vertices)} vertices, {len(me.polygons)} faces')
    for a in me.attributes:
        if a.name.startswith('.') or a.name in ('sharp_face', 'material_index'):
            continue
        v = values(a)
        rng = '' if v is None else f'{v.min():.4g} .. {v.max():.4g}'
        print(f'   {a.name:10s} {a.domain:6s} {a.data_type:12s} {rng}')
    if o.name.startswith('stems.') and dayfile:
        A = {a.name: values(a) for a in me.attributes if a.name.startswith('_')}
        pos = values(me.attributes['position'])
        born, died, fin, scale, away, radial = A['_BORN'], A['_DIED'], A['_RFINAL'], A['_SCALE'], A['_AWAY'], A['_RADIAL']
        L, d = revealTo, DAY
        alive = lambda t: ((born <= t) & (t < died)).astype(np.float32)
        rL, rd = radius(born, fin, L), radius(born, fin, d)
        at = pos + away * (rd - rL)[:, None] + radial * (scale * (rd * alive(d) - rL * alive(L)))[:, None]
        there = (born <= d) & (died > d)
        if there.any():
            mine = (at[there].min(0), at[there].max(0))
            ref = dayfile.get(o.name)
            if ref:
                err = max(np.abs(mine[0] - ref[0]).max(), np.abs(mine[1] - ref[1]).max())
                print(f'   day {d:.0f} from the attributes: extent {np.round(mine[0], 3)} .. {np.round(mine[1], 3)}; the day file: {np.round(ref[0], 3)} .. {np.round(ref[1], 3)}; largest difference {err:.3f} m')
