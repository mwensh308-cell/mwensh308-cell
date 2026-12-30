"""Small Blender 5.2 helpers: numpy meshes, keyframes, camera."""
import bpy, numpy as np, math
from mathutils import Matrix
from bpy_extras.anim_utils import action_ensure_channelbag_for_slot

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); return bpy.context.scene
def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if not c: c = bpy.data.collections.new(name); (parent or bpy.context.scene.collection).children.link(c)
    return c
def mesh(name, V, F, mats=(), col=None, smooth=False, uv=None, mat_idx=None, attrs=None, link=True, uv2=None):
    """V (n,3); F (m,k) array or list of polygons. uv: per-vertex (n,2) or per-loop. attrs: {name: per-vertex float or rgb}"""
    me = bpy.data.meshes.new(name); V = np.asarray(V, np.float32); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel())
    if isinstance(F, np.ndarray):
        k = F.shape[1]; li = F.astype(np.int32).ravel(); st = np.arange(0, len(li), k, dtype=np.int32)
    else:
        li = np.concatenate([np.asarray(f, np.int32) for f in F]) if len(F) else np.zeros(0, np.int32)
        ln = np.array([len(f) for f in F], np.int32); st = np.r_[0, np.cumsum(ln)[:-1]].astype(np.int32) if len(F) else ln
    me.loops.add(len(li)); me.loops.foreach_set('vertex_index', li); me.polygons.add(len(st)); me.polygons.foreach_set('loop_start', st)
    for nm, U in (('UVMap', uv), ('UV2', uv2)):
        if U is not None:
            U = np.asarray(U, np.float32); U = U[li] if len(U) == len(V) else U
            me.uv_layers.new(name=nm).data.foreach_set('uv', U.ravel())
    for nm, A in (attrs or {}).items():
        A = np.asarray(A, np.float32)
        if A.ndim == 1: me.attributes.new(nm, 'FLOAT', 'POINT').data.foreach_set('value', A)
        else:
            a4 = np.ones((len(V), 4), np.float32); a4[:, :A.shape[1]] = A; me.attributes.new(nm, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', a4.ravel())
    for m in mats: me.materials.append(m)
    if mat_idx is not None: me.polygons.foreach_set('material_index', np.asarray(mat_idx, np.int32))
    me.update(calc_edges=True); me.validate()
    me.polygons.foreach_set('use_smooth', np.full(len(me.polygons), bool(smooth)))
    ob = bpy.data.objects.new(name, me)
    if link: (col or bpy.context.scene.collection).objects.link(ob)
    return ob
def grid_faces(nu, nv, closed_v=False, flip=False):
    i = np.arange(nu - 1)[:, None]; j = np.arange(nv if closed_v else nv - 1)[None]; j2 = (j + 1) % nv
    F = np.stack([i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j2, i * nv + j2], -1).reshape(-1, 4); return F[:, ::-1] if flip else F
def box(c, s):
    c, s = np.asarray(c, float), np.asarray(s, float) / 2
    V = c + s * np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)])
    return V, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]
def join(parts):
    """[(V, F)] -> V, F"""
    VV, FF, n = [], [], 0
    for V, F in parts: VV.append(np.asarray(V, float)); FF += [np.asarray(f) + n for f in F]; n += len(V)
    return np.vstack(VV), FF
def keys(ob, path, frames, vals, interp='LINEAR'):
    """vals (n,) or (n,k)"""
    ad = ob.animation_data or ob.animation_data_create()
    if not ad.action:
        ad.action = bpy.data.actions.new(ob.name + '_act'); ad.action_slot = ad.action.slots.new(id_type=ob.id_type, name=ob.name)
    fc = action_ensure_channelbag_for_slot(ad.action, ad.action_slot).fcurves
    vals = np.asarray(vals, float); one = vals.ndim == 1; vals = vals[:, None] if one else vals
    for i in range(vals.shape[1]):
        f = fc.find(path, index=0 if one else i) or fc.new(path, index=0 if one else i)
        f.keyframe_points.clear(); f.keyframe_points.add(len(frames)); f.keyframe_points.foreach_set('co', np.c_[frames, vals[:, i]].ravel())
        it = {'CONSTANT': 0, 'LINEAR': 1, 'BEZIER': 2}[interp]; f.keyframe_points.foreach_set('interpolation', np.full(len(frames), it)); f.update()
def quat_keys(ob, frames, Rs, Ps):
    Q = []
    for R in Rs:
        q = Matrix(R.tolist()).to_quaternion()
        if Q and q.dot(Q[-1]) < 0: q.negate()
        Q.append(q)
    ob.rotation_mode = 'QUATERNION'; keys(ob, 'rotation_quaternion', frames, [list(q) for q in Q]); keys(ob, 'location', frames, Ps)
def flat(name, rgb, rough=.8, emit=0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    if emit: b.inputs['Emission Color'].default_value = (*rgb, 1); b.inputs['Emission Strength'].default_value = emit
    return m
def hexlin(h):
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]); return tuple(np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4))
