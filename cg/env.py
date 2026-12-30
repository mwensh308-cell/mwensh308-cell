"""The circuit: 2 km from before the line to the exit of Turn 3, plus everything the cameras see beyond it. usage: env.py -> assets/env/env.blend"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bl import *; from track import *; import geo; from mats import G; import mats as MT
TX = 'assets/env/tex/'; from PIL import Image; Image.MAX_IMAGE_PIXELS = None
SR = np.array([.60, .45, .30])                                           # shirt colours etc. come from rng below

# ================================================================= materials
def m_asphalt(name, k=None, light=1., verge=False):
    g = G(name); P = g.n('NewGeometry').outputs[0]; uv = g.uv(); mp = lambda s, r=0., o=(0, 0, 0): g.n('Mapping', {'Vector': P, 'Scale': (1 / s, 1 / s, 0), 'Rotation': (0, 0, r), 'Location': o}).outputs[0]
    A = g.n('SeparateColor', {0: g.img(TX + 'asphalt.png', mp(1.6), True, 'Cubic').outputs[0]}); B = g.n('SeparateColor', {0: g.img(TX + 'asphalt.png', mp(4.7, .7, (.3, .1, 0)), True).outputs[0]}); N = g.n('SeparateColor', {0: g.img(TX + 'noise.png', mp(23, .3), True).outputs[0]})
    a = g.math('ADD', g.math('MULTIPLY', A.outputs[0], .70), g.math('MULTIPLY', B.outputs[0], .30)); a = g.math('MULTIPLY', a, g.ramp(N.outputs[0], .2, .8, .86, 1.12))
    if k is not None:
        R = g.n('SeparateColor', {0: g.img(TX + f'road{k}.png', uv, True, ext='EXTEND').outputs[0]}); Q = g.n('SeparateColor', {0: g.img(TX + f'roadb{k}.png', uv, True, ext='EXTEND').outputs[0]}); rub, tone, wht, jn, dust = R.outputs[0], R.outputs[1], R.outputs[2], Q.outputs[0], Q.outputs[1]
    else: rub, tone, wht, jn, dust = 0., .55, 0., 0., g.ramp(N.outputs[1], .35, .8, .1, .7)
    base = g.math('MULTIPLY', g.math('MULTIPLY', a, g.math('MULTIPLY_ADD', tone, 1.0, .50)), .215 * light); rb = g.math('MULTIPLY', rub, 1.35, clamp=True)
    c = g.n('CombineColor', {0: base, 1: g.math('MULTIPLY', base, .985), 2: g.math('MULTIPLY', base, .955)}).outputs[0]; dk = g.math('MULTIPLY_ADD', a, .040, .010); c = g.mix(g.math('MULTIPLY', rb, .86), c, g.n('CombineColor', {0: dk, 1: dk, 2: g.math('MULTIPLY', dk, .93)}).outputs[0])
    c = g.mix(g.math('MULTIPLY', jn, .80), c, (.016, .016, .017)); c = g.mix(g.math('MULTIPLY', dust, .42), c, (.215, .185, .145)); pw = g.math('MULTIPLY', wht, g.ramp(A.outputs[1], .22, .46)); c = g.mix(g.math('MULTIPLY', pw, .92), c, (.62, .61, .57))
    r = g.math('ADD', A.outputs[2], -.02); r = g.lerp(rb, r, g.math('MULTIPLY_ADD', A.outputs[2], .42, .22)); r = g.lerp(jn, r, .38); r = g.lerp(pw, r, .55)
    h = g.math('MULTIPLY', A.outputs[1], g.lerp(rb, 1., .5)); b = g.bump(h, .0042, .85); b = g.bump(g.math('ADD', g.math('MULTIPLY', jn, -.5), g.math('MULTIPLY', N.outputs[2], .5)), .010, .5, b)
    g.bsdf(Base_Color=c, Roughness=r, Normal=b, Specular_IOR_Level=g.lerp(rb, .42, .20)); return g.m
def grass_col(g, P):
    mp = lambda s, r=0.: g.n('Mapping', {'Vector': P, 'Scale': (1 / s, 1 / s, 0), 'Rotation': (0, 0, r)}).outputs[0]; N = g.n('SeparateColor', {0: g.img(TX + 'noise.png', mp(31, .4), True).outputs[0]}); N2 = g.n('SeparateColor', {0: g.img(TX + 'noise.png', mp(7.3, 1.1), True).outputs[0]})
    c = g.mix(.35, g.img(TX + 'grass.png', mp(2.5)).outputs[0], g.img(TX + 'grass.png', mp(6.1, .9)).outputs[0]); f = g.math('ADD', g.math('MULTIPLY', N.outputs[0], .65), g.math('MULTIPLY', N2.outputs[1], .35)); t = g.mix(g.ramp(f, .30, .70), (.74, .86, .50), (1.28, 1.08, .74)); return g.mix(1., c, t, 'MULTIPLY'), mp, N
def m_verge(name, masked=True):
    g = G(name); P = g.n('NewGeometry').outputs[0]; c, mp, N = grass_col(g, P); h = g.img(TX + 'grass_h.png', mp(2.5), True).outputs[0]; b = g.bump(h, .035, .8); r = .88
    if masked:
        K = g.n('SeparateColor', {0: g.img(TX + 'verge.png', g.uv(), True, ext='EXTEND').outputs[0]}); n = g.math('MULTIPLY_ADD', g.img(TX + 'grass_h.png', mp(1.3), True).outputs[0], .5, -.25)
        gv = g.mix(.3, g.img(TX + 'gravel.png', mp(1.2)).outputs[0], g.img(TX + 'gravel.png', mp(3.1, .5)).outputs[0]); gv = g.mix(1., gv, g.mix(N.outputs[1], (.92, .86, .76), (1.30, 1.20, 1.04)), 'MULTIPLY'); gh = g.img(TX + 'gravel_h.png', mp(1.2), True).outputs[0]; gb = g.bump(gh, .022, .9)
        a = g.img(TX + 'asphalt.png', mp(1.6), True); av = g.n('SeparateColor', {0: a.outputs[0]}).outputs[0]; ac = g.mix(1., g.n('CombineColor', {0: av, 1: av, 2: av}).outputs[0], g.mix(N.outputs[0], (.22, .215, .205), (.33, .32, .295)), 'MULTIPLY')
        soil = g.mix(N.outputs[2], (.20, .155, .105), (.36, .29, .205)); c = g.mix(g.ramp(g.math('ADD', K.outputs[2], n), .25, .85, 0, .85), c, soil); mg, ma = g.ramp(g.math('ADD', K.outputs[0], n), .35, .65), g.ramp(g.math('ADD', K.outputs[1], g.math('MULTIPLY', n, .6)), .42, .58)
        c = g.mix(mg, c, gv); c = g.mix(ma, c, ac); V = lambda f, x, y: (lambda k: (g.set(k.inputs[0], f), g.set(k.inputs[4], x), g.set(k.inputs[5], y), k.outputs[1])[-1])(g.n('Mix', data_type='VECTOR')); b = V(ma, V(mg, b, gb), g.bump(g.n('SeparateColor', {0: a.outputs[0]}).outputs[1], .004, .8)); r = g.lerp(ma, .9, .8)
    g.bsdf(Base_Color=c, Roughness=r, Normal=b, Specular_IOR_Level=.25); return g.m
def m_attr(name, rough=.7, spec=.4, inst=False, trans=0., noise=.0, scale=8., coat=0.):
    """vertex colour material, optional per-instance tint and grime"""
    g = G(name); c = g.n('Attribute', attribute_name='col').outputs[0]
    if inst: c = g.mix(1., c, g.n('Attribute', attribute_name='tint', attribute_type='INSTANCER').outputs[0], 'MULTIPLY')
    if noise: f = g.noise(g.n('NewGeometry').outputs[0], scale, 4, .65); c = g.mix(1., c, g.mix(g.ramp(f, .3, .7), (1 - noise,) * 3, (1 + noise * .4,) * 3), 'MULTIPLY')
    k = g.bsdf(Base_Color=c, Roughness=rough, Specular_IOR_Level=spec, Coat_Weight=coat)
    if trans:
        t = g.n('BsdfTranslucent', {0: g.mix(1., c, (1.25, 1.2, .7), 'MULTIPLY')}); mx = g.n('MixShader', {0: trans, 1: k.outputs[0], 2: t.outputs[0]}); g.t.links.new(mx.outputs[0], g.out.inputs[0])
    return g.m
def m_kerb():
    g = G('kerb'); P = g.n('NewGeometry').outputs[0]; v = g.n('SeparateXYZ', {0: g.uv()}); s, x = v.outputs[0], v.outputs[1]; mp = lambda q: g.n('Mapping', {'Vector': P, 'Scale': (1 / q, 1 / q, 0)}).outputs[0]
    n = g.noise(P, 6, 5, .65); A = g.n('SeparateColor', {0: g.img(TX + 'asphalt.png', mp(1.1), True).outputs[0]}); st = g.math('GREATER_THAN', g.math('FRACT', g.math('MULTIPLY_ADD', n, .012, g.math('MULTIPLY', s, 1 / 3.))), .5)
    c = g.mix(st, (.60, .585, .545), (.40, .040, .030)); wear = g.ramp(g.math('ADD', n, g.math('MULTIPLY', A.outputs[1], .30)), .64, .86); c = g.mix(g.math('MULTIPLY', wear, .75), c, (.27, .255, .23)); rs = g.noise(g.n('CombineXYZ', {0: g.math('MULTIPLY', s, .10), 1: g.math('MULTIPLY', x, 9.)}).outputs[0], 1., 4, .7); rub = g.math('MULTIPLY', g.ramp(rs, .42, .66), g.ramp(x, 1.05, .10)); c = g.mix(g.math('MULTIPLY', rub, .82), c, (.028, .028, .029))
    c = g.mix(g.ramp(x, 1.0, 1.4, 0, .5), c, (.30, .25, .18)); g.bsdf(Base_Color=c, Roughness=g.lerp(rub, .58, .42), Normal=g.bump(g.math('ADD', A.outputs[1], g.math('MULTIPLY', n, 2)), .004, .7), Specular_IOR_Level=.45); return g.m
def m_fence():
    g = G('fence'); a = g.img(TX + 'fence.png', g.uv(scale=(2.5, 2.5, 1)), True).outputs[0]; k = g.bsdf(Base_Color=(.30, .31, .31), Metallic=.6, Roughness=.45); t = g.n('BsdfTransparent'); mx = g.n('MixShader', {0: g.math('MULTIPLY', a, .95), 1: t.outputs[0], 2: k.outputs[0]}); g.t.links.new(mx.outputs[0], g.out.inputs[0]); return g.m
def m_hill():
    g = G('hill'); P = g.n('NewGeometry').outputs[0]; n = g.noise(P, .012, 8, .62); c = g.mix(g.ramp(n, .40, .62), (.050, .068, .030), (.17, .15, .085)); g.bsdf(Base_Color=c, Roughness=1., Specular_IOR_Level=0.); return g.m
def m_conc(name, rgb, scale=1.2):
    g = G(name); P = g.n('NewGeometry').outputs[0]; n = g.noise(P, scale, 6, .65); st = g.noise(g.n('Mapping', {'Vector': P, 'Scale': (3, 3, .25)}).outputs[0], 1.5, 4, .6); c = g.mix(1., rgb, g.mix(g.ramp(g.math('ADD', g.math('MULTIPLY', n, .5), g.math('MULTIPLY', st, .5)), .35, .65), (.62, .60, .56), (1.08, 1.06, 1.02)), 'MULTIPLY'); g.bsdf(Base_Color=c, Roughness=.8, Normal=g.bump(n, .01, .3)); return g.m
def m_glass():
    g = G('bglass'); g.bsdf(Base_Color=(.03, .045, .055), Roughness=.06, Metallic=.0, Specular_IOR_Level=1., Coat_Weight=1., Coat_Roughness=.02); return g.m

# ================================================================= scatter through geometry nodes
def scatter(name, P, rot, scale, idx, source, col, tint=None):
    P = np.asarray(P, np.float32); n = len(P); me = bpy.data.meshes.new(name); me.vertices.add(n); me.vertices.foreach_set('co', P.ravel())
    for a, t, v in (('rot', 'FLOAT_VECTOR', np.asarray(rot, np.float32)), ('scl', 'FLOAT_VECTOR', np.asarray(scale, np.float32))): me.attributes.new(a, t, 'POINT').data.foreach_set('vector', v.ravel())
    me.attributes.new('idx', 'INT', 'POINT').data.foreach_set('value', np.asarray(idx, np.int32))
    if tint is not None: me.attributes.new('tint', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[np.asarray(tint, np.float32), np.ones(n, np.float32)].astype(np.float32).ravel())
    ob = bpy.data.objects.new(name, me); col.objects.link(ob); t = bpy.data.node_groups.new(name, 'GeometryNodeTree'); t.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); t.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = lambda k: t.nodes.new(k); i, o, m2p, iop, ci = N('NodeGroupInput'), N('NodeGroupOutput'), N('GeometryNodeMeshToPoints'), N('GeometryNodeInstanceOnPoints'), N('GeometryNodeCollectionInfo'); ci.inputs[0].default_value = source; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True; iop.inputs['Pick Instance'].default_value = True
    def at(nm, ty): a = N('GeometryNodeInputNamedAttribute'); a.data_type = ty; a.inputs[0].default_value = nm; return a.outputs[0]
    L = t.links.new; L(i.outputs[0], m2p.inputs[0]); L(m2p.outputs[0], iop.inputs[0]); L(ci.outputs[0], iop.inputs['Instance']); L(at('idx', 'INT'), iop.inputs['Instance Index']); e = N('FunctionNodeEulerToRotation'); L(at('rot', 'FLOAT_VECTOR'), e.inputs[0]); L(e.outputs[0], iop.inputs['Rotation']); L(at('scl', 'FLOAT_VECTOR'), iop.inputs['Scale']); L(iop.outputs[0], o.inputs[0])
    md = ob.modifiers.new('gn', 'NODES'); md.node_group = t; return ob
def source(name): c = bpy.data.collections.get(name) or bpy.data.collections.new(name); return c

# ================================================================= small geometry library
def tube(P, r, n=6): return geo.sweep(P, r, r, n=n, seg=max(2, len(P)))[:2]
def cyl(p, q, r, n=8): return geo.sweep([np.asarray(p, float), np.asarray(q, float)], r, r, up=(1, 0, 0) if abs(q[2] - p[2]) > .6 * np.linalg.norm(np.subtract(q, p)) else (0, 0, 1), n=n, seg=2)[:2]
class Bag:
    """accumulates coloured parts into one mesh"""
    def __init__(s): s.V, s.F, s.C, s.n = [], [], [], 0
    def add(s, part, rgb): V, F = part[0], part[1]; V = np.asarray(V, float); s.V.append(V); s.F += [np.asarray(f) + s.n for f in F]; s.C.append(np.broadcast_to(np.asarray(rgb, float), (len(V), 3))); s.n += len(V)
    def box(s, c, sz, rgb, yaw=0.): V, F = box((0, 0, 0), sz); a = np.array([[np.cos(yaw), -np.sin(yaw), 0], [np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]]); s.add((V @ a.T + np.asarray(c, float), F), rgb)
    def out(s, name, mat, col, smooth=False): return mesh(name, np.vstack(s.V), s.F, [mat], col, smooth, attrs=dict(col=np.vstack(s.C))) if s.n else None
def strip(s, l0, l1, n, mat, name, col, dz=0., uvf=None, kerbs=False, uv2=False):
    x = np.linspace(0, 1, n); L = np.broadcast_to(l0, s.shape)[:, None] * (1 - x) + np.broadcast_to(l1, s.shape)[:, None] * x; V = world(s[:, None], L, dz, kerbs); S = np.broadcast_to(s[:, None], L.shape); U = uvf(S, L) if uvf else np.stack([S, L], -1)
    return mesh(name, V.reshape(-1, 3), grid_faces(len(s), n), [mat], col, True, U.reshape(-1, 2))
def wallpts(s, lat, dz=0.): return world(s, lat, dz, False)
def extrude(P, prof, nrm):
    """profile (offset along nrm, z) swept along ground points P"""
    V = P[:, None] + nrm[:, None] * prof[None, :, :1] + np.array([0, 0, 1.]) * prof[None, :, 1:]; return V.reshape(-1, 3), [list(f) for f in grid_faces(len(P), len(prof))]

def build():
    E = coll('ENV'); T_ = {k: coll('ENV_' + k, E) for k in ('ground', 'barriers', 'stands', 'build', 'trees', 'grass', 'people', 'far', 'signs')}; r = np.random.default_rng(3); M = {}
    # ---- road in four texture tiles, kerbs, verges, terrain
    for k in range(4):
        a = -300 + 500 * k; s = np.arange(a, a + 500.1, 1.); s[-1] = min(s[-1], 1699.9); strip(s, eR(s) - .5, eL(s) + .5, 15, m_asphalt(f'road{k}', k), f'road{k}', T_['ground'], uvf=lambda S, L, a=a: np.stack([(S - a) / 500, L / 22 + .5], -1))
    s = np.arange(-415, -299, 2.); strip(s, eR(s), eL(s), 6, m_asphalt('roadx'), 'roadx', T_['ground'])
    mk = m_kerb()
    for i, (sd, a, b, w) in enumerate(KERBS):
        s = np.arange(a, b + .05, .25); e = eL(s) if sd == 'L' else eR(s); g = 1 if sd == 'L' else -1; x = np.r_[-.015, 0, .03, .06, .12, np.linspace(.2, w - .1, 9), w - .04, w, w + .05, w + .14]; V = world(s[:, None], e[:, None] + g * x[None], np.where((x > w + .1), -.05, .0025)[None], True); F = grid_faces(len(s), len(x), flip=sd == 'R'); mesh(f'kerb{i}', V.reshape(-1, 3), F, [mk], T_['ground'], True, np.stack(np.broadcast_arrays(s[:, None], x[None]), -1).reshape(-1, 2))
    mv = m_verge('verge'); s = np.arange(-400, 1799, 1.); uvf = lambda S, L: np.stack([(S + 400) / 2200, L / 160 + .5], -1); q = np.linspace(0, 1, 30) ** 1.5
    for sd, e, b in (('L', eL(s), bL(s)), ('R', eR(s), bR(s))):
        g = 1 if sd == 'L' else -1; o = np.abs(b - e) + 3.; L = e[:, None] + g * o[:, None] * q[None] - g * .02; V = world(s[:, None], L, -.012, False); und = .05 * noise2(V[..., :2], 9., 3) + .02 * noise2(V[..., :2], 2.2, 4); V[..., 2] += und * np.clip((np.abs(L - e[:, None]) - 1.5) / 3, 0, 1) * (~((s[:, None] < 600) & (sd == 'R')))
        S = np.broadcast_to(s[:, None], L.shape); mesh('verge' + sd, V.reshape(-1, 3), grid_faces(len(s), len(q), flip=sd == 'R'), [mv], T_['ground'], True, uvf(S, L).reshape(-1, 2))
    gx = np.arange(-1000, 1200, 8.); X, Y = np.meshgrid(gx, gx, indexing='ij'); XY = np.c_[X.ravel(), Y.ravel()]; st, lt = to_track(XY); ins = (lt < bL(st) + 1) & (lt > bR(st) - 1) & (st > -400); Z = terrain_z(XY); out = np.maximum(lt - bL(st), bR(st) - lt)
    berm = 5.0 * np.clip((out - 6) / 26, 0, 1) * ((st > 560) & (st < 1500)) * (lt > 0) ; Z = Z + berm + .5 * noise2(XY, 60, 9) * np.clip(out / 40, 0, 1) - 1.6 * ins; mesh('terrain', np.c_[XY, Z], grid_faces(len(gx), len(gx)), [m_verge('meadow', False)], T_['ground'], True); hz = lambda p: np.array(bpy_height(gx, Z.reshape(len(gx), -1), p))
    # ---- barriers
    steel, conc = m_attr('steel', .42, .5, noise=.35, scale=3.), m_conc('concrete', (.46, .45, .43)); mf = m_fence(); W = np.array([(0, .0), (.045, .02), (.05, .06), (.012, .11), (.012, .15), (.05, .20), (.045, .24), (0, .26)]); W[:, 0] = -W[:, 0]
    def guard(a, b, side, n=3, dz=.12, off=0.):
        s = np.arange(a, b, 2.); lat = (bL(s) if side > 0 else bR(s)) + side * off; P = wallpts(s, lat); _, t, nn = frame(s); nn = np.c_[nn * side, 0 * s]; B = Bag()
        for k in range(n): B.add(extrude(P + [0, 0, dz + .30 * k], np.c_[W[:, 0], W[:, 1]], nn), (.47, .48, .485))
        for p, q_ in zip(P, nn): B.add(box(p + q_ * .09 + [0, 0, .45], (.10, .10, 1.2)), (.36, .37, .37))
        B.out(f'guard{a}{side}', steel, T_['barriers'], False)
    def fence(a, b, side, off=.45, z0=.9, h=3.0, lean=.35):
        s = np.arange(a, b + .1, 4.); lat = (bL(s) if side > 0 else bR(s)) + side * off; P = wallpts(s, lat); _, t, nn = frame(s); nn = np.c_[nn * side, 0 * s]; B = Bag()
        for p, q_ in zip(P, nn): B.add(cyl(p, p + [0, 0, z0 + h - .5], .045), (.40, .41, .41)); B.add(cyl(p + [0, 0, z0 + h - .5], p + [0, 0, z0 + h] - q_ * lean, .04), (.40, .41, .41))
        for z in np.linspace(z0, z0 + h - .5, 7): B.add(tube(P + [0, 0, z], .008, 5), (.33, .34, .34))
        B.out(f'fposts{a}{side}', steel, T_['barriers']); V = np.stack([P + [0, 0, z0 - .2], P + [0, 0, z0 + h - .5], P + [0, 0, z0 + h] - nn * lean], 1); mesh(f'mesh{a}{side}', V.reshape(-1, 3), grid_faces(len(P), 3), [mf], T_['barriers'], uv=np.stack(np.broadcast_arrays(s[:, None], np.array([0, h - .3, h + .3])[None]), -1).reshape(-1, 2))
    guard(-400, 640, 1); fence(-400, 640, 1); guard(640, 1780, 1); fence(680, 1500, 1, .6); guard(560, 1780, -1); fence(800, 1240, -1, .6)
    s = np.arange(-400, 541, 3.); P = wallpts(s, bR(s)); _, _, nn = frame(s); nn = np.c_[-nn, 0 * s]; V, F = extrude(P, np.array([(-.02, -.3), (0, .15), (.10, .35), (.12, 1.12), (.42, 1.12), (.45, -.3)]), nn); mesh('pitwall', V, F, [conc], T_['barriers']); B = Bag()
    for z in (1.12, 1.55, 1.95): B.add(tube(P + nn * .27 + [0, 0, z], .022, 6), (.60, .60, .58))
    for p, q_ in zip(P[::1], nn): B.add(cyl(p + q_ * .27 + [0, 0, 1.1], p + q_ * .27 + [0, 0, 1.97], .022, 6), (.6, .6, .58))
    B.out('pitrail', steel, T_['barriers'])
    # tyre stacks where cars would arrive head on
    B = Bag(); q2 = geo.lathe([(.18, -.09), (.30, -.11), (.33, -.06), (.33, .06), (.30, .11), (.18, .09)], 14); tv = q2[0][:, [0, 2, 1]]; T1 = Bag()
    for z in range(5): T1.add((tv + [0, 0, .11 + .22 * z], q2[1]), (.030, .030, .031))
    tsrc = source('src_tyre'); o = T1.out('tyrestack', m_attr('rubberstack', .75, .3), tsrc, True); s = np.arange(655, 905, .68); n_ = len(s); P = np.vstack([wallpts(s, bL(s) - .55 - .66 * k) for k in range(2)]); scatter('tyres', P, np.c_[np.zeros((2 * n_, 2)), r.uniform(0, 6, 2 * n_)], np.ones((2 * n_, 3)) * r.uniform(.97, 1.03, (2 * n_, 1)), np.zeros(2 * n_), tsrc, T_['barriers'])
    V = np.stack([wallpts(s, bL(s) - 1.62, z) for z in (.05, 1.08)], 1); sg_ = np.arange(n_) // 6; cc = np.array([(.50, .49, .46), (.030, .038, .095), (.46, .45, .42), (.52, .51, .48), (.030, .038, .095), (.20, .24, .26), (.48, .47, .44)])[sg_ % 7] * np.random.default_rng(5).uniform(.72, 1.05, 80)[sg_][:, None]; mesh('belt', V.reshape(-1, 3), grid_faces(n_, 2), [m_attr('belt', .5, .5, noise=.35, scale=2.)], T_['barriers'], attrs=dict(col=np.repeat(cc, 2, 0)))
    # hoardings: plain original colour panels, no brands
    B = Bag(); pal = [(.030, .022, .085), (.24, .62, .36), (.10, .42, .62), (.68, .67, .63), (.62, .30, .03), (.30, .10, .30)]
    for a, b, sd, off, z0, h in ((-240, 636, 1, .28, .98, .85), (1030, 1300, 1, .3, .95, .8), (690, 880, 1, .35, 1.12, .9)):
        s = np.arange(a, b, 6.); 
        for i, s0 in enumerate(s):
            ss_ = np.linspace(s0, s0 + 5.9, 4); P = wallpts(ss_, (bL(ss_) if sd > 0 else bR(ss_)) + sd * off - sd * .12); c = np.array(pal[(i // 5) % 6 if i % 5 else 3]); V = np.vstack([P + [0, 0, z0], P + [0, 0, z0 + h]]); B.add((V, [[k, k + 1, k + 5, k + 4] for k in range(3)]), c)
            if i % 5 == 2: w = V.copy(); w[:4, 2] += h * .32; w[4:, 2] -= h * .32; _, _, nn = frame(ss_); w[:, :2] -= sd * .012 * np.vstack([nn, nn]); B.add((w, [[k, k + 1, k + 5, k + 4] for k in range(3)]), (.75, .74, .70))
    B.out('hoard', m_attr('hoard', .45, .5, noise=.18, scale=1.5), T_['signs'])
    # ---- people library
    psrc = source('src_people'); mp_ = m_attr('person', .82, .25, True)
    def ico(c, rad, sc=(1, 1, 1)):
        a, b = np.linspace(0, np.pi, 6), np.linspace(0, 2 * np.pi, 9)[:-1]; V = np.array([[np.sin(i) * np.cos(j), np.sin(i) * np.sin(j), np.cos(i)] for i in a for j in b]) * rad * np.array(sc) + np.asarray(c); return V, [list(f) for f in grid_faces(6, 8, True, True)]
    def person(k):
        q = np.random.default_rng(100 + k); B = Bag(); sit = k % 4 != 0; skin = np.array([(.55, .33, .22), (.42, .24, .15), (.62, .40, .29), (.25, .14, .09)])[q.integers(4)]; W_ = (1., 1., 1.); tr = np.array([(.05, .06, .10), (.32, .28, .20), (.10, .11, .13), (.03, .03, .035), (.42, .40, .36)])[q.integers(5)]; hp = .44 if sit else .90; ln = q.normal(0, .05)
        tor = [(0, .0, hp), (.01 + ln, 0, hp + .28), (.0 + ln * 2, 0, hp + .50)]; B.add(geo.sweep(tor, [.17, .19, .13], [.11, .12, .08], up=(1, 0, 0), n=10, seg=6)[:2], W_); hd = np.array([.03 + ln * 2.5, q.normal(0, .02), hp + .68]); B.add(ico(hd, .105, (.95, .82, 1.15)), skin); B.add(cyl(hd - [.01, 0, .17], hd - [0, 0, .06], .05, 6), skin)
        if q.random() < .55: cap = np.array([(.75, .74, .7), (.04, .05, .10), (.30, .62, .40), (.12, .45, .62), (.5, .05, .04)])[q.integers(5)]; B.add(ico(hd + [0, 0, .035], .112, (.98, .88, .95)), cap); B.add(box(hd + [.12, 0, .045], (.11, .15, .015)), cap)
        else: B.add(ico(hd + [-.02, 0, .03], .110, (.95, .90, 1.08)), np.array([(.05, .03, .02), (.16, .09, .04), (.30, .20, .09), (.25, .25, .25)])[q.integers(4)])
        up_ = q.random() < (.22 if sit else .4)
        for sd in (1, -1):
            sh = np.array([ln * 2, sd * .20, hp + .47]); el, ha = (sh + [.10, sd * .10, .20], sh + [.12, sd * .04, .48]) if (up_ and (sd > 0 or q.random() < .5)) else (sh + [.05, sd * .05, -.26], sh + [.27, -sd * .06, -.28 + .1 * q.random()]); B.add(cyl(sh, el, .048, 6), W_); B.add(cyl(el, ha, .036, 6), skin)
            if sit: kn = np.array([.43, sd * .12, hp + .04]); B.add(cyl([.02, sd * .10, hp + .04], kn, .075, 6), tr); B.add(cyl(kn, kn + [.02, 0, -.44], .052, 6), tr if q.random() < .5 else skin)
            else: B.add(cyl([.0, sd * .10, hp + .02], [.02, sd * .11, .45], .078, 6), tr); B.add(cyl([.02, sd * .11, .47], [0, sd * .12, .03], .055, 6), tr)
        return B.out(f'p{k:02d}', mp_, psrc, True)
    for k in range(28): person(k)
    TINT = (lambda a: a.mean(1, keepdims=True) + .74 * (a - a.mean(1, keepdims=True)))(np.array([(.72, .71, .68), (.72, .71, .68), (.60, .58, .55), (.045, .05, .07), (.04, .04, .045), (.52, .06, .05), (.07, .13, .38), (.30, .62, .42), (.14, .50, .68), (.72, .42, .06), (.66, .58, .18), (.32, .33, .35), (.45, .20, .30), (.66, .64, .60), (.12, .12, .14), (.50, .49, .47)]))
    def crowd(name, P, yaw, standing=None, groups=8):
        P = np.asarray(P); n = len(P); gid = r.integers(0, groups, n); idx = r.integers(0, 28, n)
        if standing is not None: idx = np.where(standing, (idx // 4) * 4, np.where(idx % 4 == 0, idx + 1, idx))
        for g in range(groups):
            m = gid == g; ob = scatter(f'crowd_{name}{g}', P[m], np.c_[np.zeros((m.sum(), 2)), np.broadcast_to(yaw, n)[m] + r.normal(0, .22, m.sum())], np.ones((m.sum(), 3)) * r.uniform(.92, 1.08, (m.sum(), 1)), idx[m], psrc, T_['people'], TINT[r.integers(0, len(TINT), m.sum())] * r.uniform(.7, 1.1, (m.sum(), 1))); ob['crowd'] = g
    # ---- grandstands
    seatm, wht = m_attr('seat', .5, .4, noise=.25, scale=1.), m_attr('paintmetal', .4, .5, noise=.22, scale=.8)
    def stand(nm, a, b, l0, rows, side=1, rise=.42, dep=.80, z0=1.6, roof=True, fill=.86, seatc=((.10, .16, .40), (.62, .62, .60))):
        s = np.arange(a, b, .0 + 6.); C_, St = Bag(), Bag(); prof = [(0, -2.), (0, z0)]; 
        for k in range(rows): prof += [(k * dep, z0 + k * rise), ((k + 1) * dep, z0 + k * rise)]
        prof += [(rows * dep, z0 + rows * rise + 1.), (rows * dep + .3, z0 + rows * rise + 1.), (rows * dep + .3, -3)]; prof = np.array(prof); P = wallpts(s, l0 * side + 0 * s); P[:, 2] = gaussian_filter1d(P[:, 2], 10); _, t, nn = frame(s); nn3 = np.c_[nn * side, 0 * s]; V, F = extrude(P, prof, nn3); mesh(nm + '_steps', V, F, [conc], T_['stands'])
        ps, yw, stn = [], [], []; sx = np.arange(a + .6, b - .6, .52); ais = (np.abs(((sx - a) % 14.) - 7.) > .75); sx = sx[ais]; Q = np.stack([np.interp(sx, s, P[:, i]) for i in range(3)], 1); _, tt, n2 = frame(sx); hd = np.arctan2(-n2[:, 1] * side, -n2[:, 0] * side)
        SV, SF = join([box((.10, 0, .40), (.40, .44, .05)), box((-.10, 0, .62), (.05, .44, .42))]); SV = np.asarray(SV)
        ssrc = source('src_seat'); 
        if not ssrc.objects: b_ = Bag(); b_.add((SV, SF), (1, 1, 1)); b_.out('seat', m_attr('seati', .45, .45, True), ssrc)
        SP, SY, SC = [], [], []
        for k in range(rows):
            p = Q + np.c_[n2 * side * (k * dep + .42), np.full(len(sx), z0 + k * rise)]; SP.append(p); SY.append(hd); blk = ((sx - a) // 14).astype(int); SC.append(np.array(seatc)[((blk + (k // 7)) % 2)]); u = r.random(len(sx)) < fill * np.clip(1.1 - .3 * (k / rows) + .15 * np.sin(sx / 11 + k / 4), 0, 1); up = r.random(len(sx)) < .30; ps.append(p[u] + np.c_[n2[u] * side * .02 - n2[u] * side * .30 * up[u][:, None], 0 * p[u][:, 2]]); yw.append(hd[u]); stn.append(up[u])
        SP, SY, SC = np.vstack(SP), np.hstack(SY), np.vstack(SC); scatter(nm + '_seats', SP, np.c_[np.zeros((len(SP), 2)), SY], np.ones((len(SP), 3)), np.zeros(len(SP)), ssrc, T_['stands'], SC); crowd(nm, np.vstack(ps), np.hstack(yw), np.hstack(stn))
        B = Bag(); fr = P + [0, 0, z0 + .0]; 
        for z in (.55, 1.05): B.add(tube(fr + [0, 0, z] - nn3 * .05, .025, 6), (.62, .62, .60))
        top = z0 + rows * rise; D_ = rows * dep
        if roof:
            for p, q_ in zip(P[::2], nn3[::2]):
                bk = p + q_ * (D_ + .8); B.add(cyl(bk - [0, 0, 3], bk + [0, 0, top + 6.2], .24, 10), (.70, .70, .68)); fr_ = p - q_ * 1.5 + [0, 0, top + 4.2]; tp = bk + [0, 0, top + 5.6]; B.add(cyl(tp, fr_, .13, 8), (.70, .70, .68)); lo = p + q_ * 3 + [0, 0, top + 3.7]; B.add(cyl(bk + [0, 0, top + 3.4], lo, .10, 8), (.70, .70, .68))
                for u in np.linspace(.08, .92, 7): x0, x1 = tp + (fr_ - tp) * u, bk + [0, 0, top + 3.4] + (lo - bk - [0, 0, top + 3.4]) * min(1, u + .07); B.add(cyl(x0, x1, .05, 6), (.70, .70, .68))
            r0, r1 = P - nn3 * 2.2 + [0, 0, top + 4.35], P + nn3 * (D_ + 1.6) + [0, 0, top + 5.95]; V = np.stack([r0, r1, r1 + [0, 0, .18], r0 + [0, 0, .30]], 1).reshape(-1, 3); B.add((V, [list(f) for f in grid_faces(len(P), 4, True)]), (.78, .78, .76))
        B.out(nm + '_steel', wht, T_['stands'])
    stand('main', -120, 262, 19.5, 30); stand('t1', 318, 610, 19.5, 20, roof=False, seatc=((.18, .45, .30), (.60, .60, .58)), fill=.8); stand('t3', 1035, 1275, 56, 20, z0=3.5, roof=False, fill=.82)
    # banks of standing spectators above Turns 1 and 2 on the outside
    s = r.uniform(700, 1040, 1500); l = bL(s) + 7 + 22 * r.random(1500) ** 1.3; P = wallpts(s, l); P[:, 2] = hz(P[:, :2]); _, _, nn = frame(s); keep = np.linalg.norm(P[:, :2] - camspot3(), axis=1) > 14; crowd('bank', P[keep], np.arctan2(-nn[:, 1], -nn[:, 0])[keep], np.ones(keep.sum(), bool), 5)
    # ---- pit building, garages, pit lane, tower, gantry, wall stands
    gl = m_glass(); B, Gm = Bag(), Bag(); s = np.arange(-120, 340, 7.6); w_, dk, gy = (.70, .70, .68), (.06, .065, .075), (.36, .37, .38)
    for i, s0 in enumerate(s):
        p, t, n = frame(s0); z = float(ip(ZR, s0)); y = np.arctan2(t[1], t[0]); at = lambda l, h: np.r_[p + n * l, z + h]
        B.box(at(-37, 2.1), (7.6, 18, 4.2), w_ if i % 2 else (.62, .62, .61), y); B.box(at(-27.96, 1.6), (5.9, .12, 3.2), dk, y); B.box(at(-37, 4.45), (7.6, 20.5, .5), (.74, .74, .72), y); Gm.box(at(-38.5, 6.4), (7.5, 15, 3.4), (1, 1, 1), y); B.box(at(-37.5, 8.35), (7.6, 21, .5), (.74, .74, .72), y); Gm.box(at(-40, 10.0), (7.5, 11, 2.8), (1, 1, 1), y); B.box(at(-39, 11.7), (7.6, 18, .45), (.74, .74, .72), y)
        for q_ in (-3.8,): B.box(at(-29.5, 6.4) + np.r_[t * q_, 0], (.16, .16, 3.4), gy, y); B.box(at(-31, 6.4) + np.r_[t * q_, 0], (.09, .5, 3.4), w_, y); B.box(at(-34.4, 10.) + np.r_[t * q_, 0], (.12, .5, 2.8), w_, y)
        B.box(at(-27.4, 5.2), (7.6, .06, 1.0), (.42, .43, .44) if i % 3 else (.030, .022, .085), y); B.box(at(-27.4, 5.75), (7.6, .08, .06), gy, y)
        if i % 2 == 0: B.box(at(-12.6, 1.35), (2.6, .9, 1.7), (.09, .09, .10), y); B.box(at(-12.7, 2.6), (3.4, 1.7, .08), pal[(i // 2) % 3], y)
    p, t, n = frame(s[-1] + 3.8); z = float(ip(ZR, s[-1])); y = np.arctan2(t[1], t[0]); at = lambda l, h, d=0.: np.r_[p + n * l + t * d, z + h]
    B.box(at(-37.4, 6.2, .10), (.12, 21.4, 12.6), (.30, .32, .34), y); B.box(at(-37.4, 12.1, .3), (.6, 22, .7), (.70, .70, .68), y)
    for q_ in np.arange(-47.6, -27, .9): B.box(at(q_, 6.2, .18), (.05, .07, 12.4), (.22, .235, .25), y)
    for h_ in (6.4, 10.0): Gm.box(at(-34.5, h_, .20), (.10, 9.6, 2.1), (1, 1, 1), y); B.box(at(-34.5, h_ - 1.15, .55), (.9, 10.4, .12), (.62, .62, .60), y); B.box(at(-34.5, h_ - .15, 1.0), (.05, 10.4, .05), (.62, .62, .62), y)
    B.box(at(-43.8, 1.7, .22), (.10, 4.4, 3.4), (.06, .065, .075), y); B.box(at(-31.5, 1.6, .22), (.10, 3.2, 3.2), (.20, .21, .22), y)
    B.out('pitbuilding', m_attr('panel', .55, .4, noise=.15, scale=.6), T_['build']); Gm.out('pitglass', gl, T_['build'])
    ps = r.uniform(-110, 330, 260); P = wallpts(ps, -29.2 + r.normal(0, .5, 260)); P[:, 2] = ip(ZR, ps) + 4.7; _, _, nn = frame(ps); crowd('terrace', P, np.arctan2(nn[:, 1], nn[:, 0]), np.ones(260, bool), 3); ps = np.r_[r.uniform(-110, 330, 46)]; P = wallpts(ps, -12.9 + r.normal(0, .25, 46)); crowd('wall', P, np.arctan2(frame(ps)[2][:, 1], frame(ps)[2][:, 0]), np.ones(46, bool), 2)
    B = Bag(); a, b = world(6., float(eL(6.)) + 2.4, 0), world(6., float(bR(6.)) - 1.2, 0); d = (b - a) / np.linalg.norm(b - a); f_ = np.r_[frame(6.)[1], 0]
    for e_ in (a, b):
        for k1 in (-.45, .45):
            for k2 in (-.45, .45): B.add(cyl(e_ + d * k1 + f_ * k2 - [0, 0, .3], e_ + d * k1 + f_ * k2 + [0, 0, 8.3], .055), (.45, .46, .47))
        for z in np.arange(.4, 8, .9): B.add(cyl(e_ + d * -.45 + f_ * .45 + [0, 0, z], e_ + d * .45 + f_ * .45 + [0, 0, z + .9], .03, 6), (.45, .46, .47)); B.add(cyl(e_ + d * -.45 - f_ * .45 + [0, 0, z], e_ + d * -.45 + f_ * .45 + [0, 0, z + .9], .03, 6), (.45, .46, .47))
    for k1 in (6.7, 7.9):
        for k2 in (-.45, .45): B.add(cyl(a + f_ * k2 + [0, 0, k1] - d * .4, b + f_ * k2 + [0, 0, k1] + d * .4, .055), (.45, .46, .47))
    L_ = np.linalg.norm(b - a); 
    for u in np.arange(0, L_, 1.2):
        for k2 in (-.45, .45): B.add(cyl(a + d * u + f_ * k2 + [0, 0, 6.7], a + d * min(L_, u + 1.2) + f_ * k2 + [0, 0, 7.9], .03, 6), (.45, .46, .47))
    y = np.arctan2(d[1], d[0]); mid = a + d * L_ * .36; B.box(mid + [0, 0, 7.3] - f_ * .55, (9.5, .10, 1.5), (.030, .022, .085), y); B.box(mid + [0, 0, 7.3] + f_ * .55, (9.5, .10, 1.5), (.030, .022, .085), y); B.box(mid + [0, 0, 6.95] - f_ * .62, (9.5, .05, .10), (.24, .62, .36), y)
    for u in range(5): B.box(mid + d * (u - 2) * .62 + [0, 0, 6.05] - f_ * .5, (.44, .26, 1.05), (.02, .02, .022), y)
    B.out('gantry', m_attr('gantry', .4, .5, noise=.15), T_['build'])
    # ---- signs, marshal posts, light panels, TV platform
    from paint import text_mask; B = Bag()
    for d_, s0 in ((200, 540), (150, 590), (100, 640), (50, 690)):
        im = Image.new('L', (256, 192), 226); t_ = Image.fromarray((text_mask(str(d_), 'SairaXC-700') * 255).astype(np.uint8)); h_ = 150; t_ = t_.resize((int(t_.width * h_ / t_.height), h_)); im.paste(18, ((256 - t_.width) // 2, 21), t_); im.save(TX + f'b{d_}.png'); p = world(s0, float(eL(s0)) + 4.2, 0, False); _, t, n = frame(s0); y = np.arctan2(n[1], n[0]); q_ = np.array([[-.75, 0, .5], [.75, 0, .5], [.75, 0, 1.62], [-.75, 0, 1.62]]); R_ = np.array([[n[0], -t[0], 0], [n[1], -t[1], 0], [0, 0, 1]]); g = G(f'board{d_}'); g.bsdf(Base_Color=g.img(TX + f'b{d_}.png', g.uv()).outputs[0], Roughness=.5); mesh(f'board{d_}', q_ @ R_.T + p, [[0, 1, 2, 3]], [g.m], T_['signs'], uv=np.array([[1, 0], [0, 0], [0, 1], [1, 1]]))
        for k in (-.6, .6): B.add(cyl(p + np.r_[n * k, -.2], p + np.r_[n * k, .55], .03, 6), (.4, .4, .4))
        B.box(p + np.r_[t * .03, 1.06], (1.52, .03, 1.14), (.085, .088, .092), y)
        for h_ in (.56, 1.06, 1.56): B.box(p + np.r_[t * .06, h_], (1.50, .035, .05), (.20, .20, .21), y)
    for s0, sd in ((60, 1), (420, 1), (700, -1), (770, -1), (905, -1), (1010, 1), (1150, -1), (1330, 1), (1480, -1)):
        l = (bL(s0) + 1.6) if sd > 0 else (bR(s0) - 1.6); p = world(s0, float(l), 0, False); _, t, n = frame(s0); y = np.arctan2(t[1], t[0]); B.box(p + [0, 0, 1.05], (2.4, 1.6, 2.1), (.66, .30, .03), y); B.box(p + [0, 0, 2.45], (2.9, 2.2, .10), (.72, .72, .70), y)
        for k in (-1.1, 1.1): B.add(cyl(p + np.r_[t * k, 2.0], p + np.r_[t * k, 2.45], .04, 6), (.5, .5, .5))
        e_ = p - np.r_[n * sd * 1.1, 0] + np.r_[t * 2.4, 0]; B.add(cyl(e_, e_ + [0, 0, 2.6], .06), (.4, .4, .4)); B.box(e_ + [0, 0, 2.9], (.12, 1.1, .8), (.015, .015, .016), y); mp2 = e_ + np.r_[t * np.array([1.2, 2.0])[:, None], np.zeros((1, 2)) if False else np.zeros((0, 2))] if False else None
        q_ = np.array([e_ + np.r_[t * k - n * sd * .0, 0] for k in (1.0, 1.9)]); scatter(f'marshal{s0}', q_, np.array([[0, 0, np.arctan2(-n[1] * sd, -n[0] * sd) + .5], [0, 0, np.arctan2(-n[1] * sd, -n[0] * sd) - .2]]), np.ones((2, 3)), [4, 12], psrc, T_['people'], np.array([(.78, .24, .02)] * 2))
    B.out('posts', m_attr('posts', .5, .4, noise=.2, scale=1.5), T_['signs'])
    # ---- grass blades near the cameras
    gsrc = source('src_grass'); mg = m_attr('blade', .7, .3, trans=.32); K = np.array([(.50, .42, .22), (.42, .36, .17), (.25, .27, .09), (.17, .22, .06), (.60, .53, .33)])
    for v in range(5):
        q = np.random.default_rng(300 + v); n = 1500; c = q.random((n, 2)) - .5; cl = q.random((26, 2)) - .5; j = q.integers(0, 26, n); near = q.random(n) < .55; c[near] = cl[j[near]] + q.normal(0, .045, (near.sum(), 2)); a = q.uniform(0, 2 * np.pi, n); h = q.gamma(6, .0085, n) * np.where(near, 1.25, .85); ben = q.uniform(.1, .9, n) * h; wd = q.uniform(.0022, .0040, n); dr = np.c_[np.cos(a), np.sin(a), 0 * a]; sd = np.c_[-np.sin(a), np.cos(a), 0 * a]; b0 = np.c_[c, np.full(n, -.01)]; m1 = b0 + dr * ben[:, None] * .3 + [0, 0, 1] * h[:, None] * .6; tp = b0 + dr * ben[:, None] + [0, 0, 1] * h[:, None]
        V = np.stack([b0 - sd * wd[:, None], b0 + sd * wd[:, None], m1 + sd * wd[:, None] * .8, m1 - sd * wd[:, None] * .8, tp], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 5; F = [list(f) for f in (i + [0, 1, 2, 3])] + [list(f) for f in (i + [3, 2, 4])]; cc = K[q.choice(5, n, p=[.32, .26, .18, .10, .14])] * q.uniform(.7, 1.15, (n, 1)); mesh(f'g{v}', V, F, [mg], gsrc, attrs=dict(col=np.repeat(cc, 5, 0) * np.tile([.55, .55, .9, .9, 1.15], n)[:, None]))
    vm = np.asarray(Image.open(TX + 'verge.png'), np.float32) / 255; look_ = lambda s, l: vm[np.clip(((80 - l) / 160 * vm.shape[0]).astype(int), 0, vm.shape[0] - 1), np.clip(((s + 400) / 2200 * vm.shape[1]).astype(int), 0, vm.shape[1] - 1)]
    GP, GS = [], []
    for a, b, sd, o0, o1, st in ((560, 935, -1, .3, 30, .80), (-250, 700, 1, 1.0, 13, 1.35), (855, 1010, 1, .3, 26, .95), (1040, 1300, -1, .3, 14, .95), (1000, 1300, 1, 1., 4, 1.0), (1290, 1600, 1, 1., 9, 1.35), (1300, 1600, -1, .5, 9, 1.35)):
        S, O_ = np.meshgrid(np.arange(a, b, st), np.arange(o0, o1, st), indexing='ij'); S, O_ = S.ravel() + r.uniform(-.3, .3, S.size) * st, O_.ravel() + r.uniform(-.3, .3, S.size) * st; l = np.where(sd > 0, eL(S) + O_, eR(S) - O_); ok = (l < bL(S) - .3) & (l > bR(S) + .3)
        for sd2, a2, b2, w2 in KERBS: x_ = (l - eL(S)) if sd2 == 'L' else (eR(S) - l); ok &= ~((S > a2 - .5) & (S < b2 + .5) & (x_ < w2 + .55) & (x_ > -1))
        k = look_(S, l); ok &= (k[:, 0] < .25) & (k[:, 1] < .25) & (r.random(len(S)) > .75 * k[:, 2]); GP.append(world(S[ok], l[ok], -.02, False)); GS.append(np.full(ok.sum(), st * 1.18))
    GP, GS = np.vstack(GP), np.hstack(GS); n = len(GP); GP[:, 2] += .05 * noise2(GP[:, :2], 9., 3) + .02 * noise2(GP[:, :2], 2.2, 4); scatter('grass', GP, np.c_[np.zeros((n, 2)), r.uniform(0, 6.28, n)], np.c_[GS, GS, r.uniform(.7, 1.25, n)], r.integers(0, 5, n), gsrc, T_['grass']); print('grass tiles', n)
    # rubber marbles and stones off line
    msrc = source('src_marb'); mm = m_attr('marble', .8, .3)
    for v in range(4):
        q = np.random.default_rng(400 + v); B = Bag(); 
        for k in range(46):
            p = q.normal(0, .30, 3); p[2] = .002; a = q.uniform(0, 6.28); L = q.gamma(2, .0032); V, F = box((0, 0, 0), (L + .003, .003 + .3 * L, .003)); c, s_ = np.cos(a), np.sin(a); B.add((V @ np.array([[c, s_, 0], [-s_, c, 0], [0, 0, 1]]) + p, F), (.075, .073, .070) if q.random() < .75 else (.30, .26, .20))
        B.out(f'm{v}', mm, msrc)
    S = r.uniform(690, 1420, 2300); side = np.where(((S > 720) & (S < 870)) | (S > 1050), 1, -1); l = np.where(side > 0, 2.4 + r.gamma(2, 1.1, len(S)), -2.4 - r.gamma(2, 1.1, len(S))); ok = (l < eL(S) + .3) & (l > eR(S) - .3); n = ok.sum(); scatter('marbles', world(S[ok], l[ok], .001, False), np.c_[np.zeros((n, 2)), r.uniform(0, 6, n)], np.ones((n, 3)) * r.uniform(.8, 1.7, (n, 1)) * [1.4, 1.4, .8], r.integers(0, 4, n), msrc, T_['ground'])
    # ---- trees
    tsrc2 = source('src_tree'); mt = m_attr('leaf', .55, .35, True, trans=.42)
    for v in range(7):
        q = np.random.default_rng(500 + v); pine = v < 4; H = q.uniform(8, 11) if pine else q.uniform(6, 9); B = Bag(); tr = np.array([(0, 0, -.5), (q.normal(0, .25), q.normal(0, .25), H * .4), (q.normal(0, .5), q.normal(0, .5), H * .85)]); B.add(geo.sweep(tr, [.22, .16, .06], [.22, .16, .06], up=(1, 0, 0), n=8, seg=8)[:2], (.12, .085, .06)); nb = 26 if pine else 20; cen = []
        for k in range(nb):
            u = q.random(); rad = (H * .30 if pine else H * .34) * np.sqrt(q.random()); th = q.uniform(0, 6.28); z = H * (.72 + .22 * q.random() - .10 * (rad / (H * .3)) ** 2) if pine else H * (.42 + .5 * q.random()); c = np.array([rad * np.cos(th), rad * np.sin(th), z]); cen.append((c, q.uniform(.12, .20) * H)); B.add(cyl(tr[1] + (tr[2] - tr[1]) * q.random(), c, .04, 5), (.12, .085, .06))
        nl = 8200; i = q.integers(0, nb, nl); d = q.normal(0, 1, (nl, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; rr = q.random(nl) ** .45; C0 = np.array([c for c, _ in cen])[i]; R0 = np.array([a for _, a in cen])[i]; pos = C0 + d * (R0 * rr)[:, None] * [1, 1, .55 if pine else .85]; nr = d + q.normal(0, .55, (nl, 3)); nr /= np.linalg.norm(nr, axis=1)[:, None]; t1 = np.cross(nr, q.normal(0, 1, (nl, 3))); t1 /= np.linalg.norm(t1, axis=1)[:, None]; t2 = np.cross(nr, t1); sz = q.uniform(.07, .17, nl)[:, None] * H / 8
        V = np.stack([pos - t1 * sz, pos - t2 * sz * .45, pos + t1 * sz, pos + t2 * sz * .45], 1).reshape(-1, 3); base = np.array((.105, .150, .052) if pine else (.135, .180, .060)); cc = base * (.55 + .6 * rr[:, None]) * q.uniform(.7, 1.3, (nl, 1)); B.V.append(V); B.F += [np.arange(4) + B.n + 4 * k for k in range(nl)]; B.C.append(np.repeat(cc, 4, 0)); B.n += 4 * nl; B.out(f't{v}', mt, tsrc2)
    XY = r.uniform(-900, 1100, (5200, 2)); st, lt = to_track(XY); out = np.maximum(lt - bL(st), bR(st) - lt); cl = noise2(XY, 70, 21); ok = (out > 24) & (cl > .15) & ~((st < 640) & (lt > 0) & (lt < 64)) & ~((st < 520) & (lt < 0) & (lt > -62)) & (np.linalg.norm(XY - camspot3(), axis=1) > 45) & ~((st > 1000) & (st < 1300) & (lt > 0) & (lt < 86)); XY = XY[ok]
    s = np.arange(-300, 640, 9.); X2 = wallpts(s + r.uniform(-4, 4, len(s)), 58 + r.uniform(0, 12, len(s)))[:, :2]; s2 = np.arange(-300, 700, 8.); X3 = wallpts(s2, -66 + r.uniform(-14, 0, len(s2)))[:, :2]; s3 = np.arange(640, 1080, 6.); X4 = wallpts(s3, bL(s3) + 38 + r.uniform(0, 16, len(s3)))[:, :2]; X4 = X4[np.linalg.norm(X4 - camspot3(), axis=1) > 30]; XY = np.vstack([XY, X2, X3, X4]); n = len(XY); print('trees', n); sc_ = r.uniform(.75, 1.35, n); scatter('trees', np.c_[XY, hz(XY) - .1], np.c_[np.zeros((n, 2)), r.uniform(0, 6.28, n)], np.c_[sc_, sc_, sc_ * r.uniform(.9, 1.1, n)], r.integers(0, 7, n), tsrc2, T_['trees'], r.uniform(.75, 1.2, (n, 1)) * np.array([1, 1, 1.]) * np.c_[r.uniform(.9, 1.15, n), np.ones(n), r.uniform(.8, 1.1, n)])
    # scrub on the spectator banks
    s = r.uniform(560, 1080, 900); l = bL(s) + 5 + 40 * r.random(900) ** .8; Xb = wallpts(s, l)[:, :2]; Xb = Xb[(noise2(Xb, 14, 44) > .1) & (np.linalg.norm(Xb - camspot3(), axis=1) > 26)]; s = r.uniform(300, 700, 420); Xc = wallpts(s, bR(s) - 4 - 34 * r.random(420))[:, :2]; Xc = Xc[(noise2(Xc, 11, 45) > .2)]; Xb = np.vstack([Xb, Xc]); n = len(Xb); sb = r.gamma(6, .022, n); scatter('scrub', np.c_[Xb, hz(Xb) - .62 * sb * 7.], np.c_[np.zeros((n, 2)), r.uniform(0, 6.28, n)], np.c_[sb * 1.5, sb * 1.5, sb], r.integers(4, 7, n), tsrc2, T_['trees'], np.c_[r.uniform(.9, 1.5, n), r.uniform(.8, 1.15, n), r.uniform(.6, 1., n)])
    # ---- industrial sheds and hills
    B = Bag(); 
    for k in range(60): a = r.uniform(0, 6.28); d = r.uniform(900, 1500); h = r.uniform(7, 13); B.box((d * np.cos(a), d * np.sin(a), h / 2 - 4), (r.uniform(30, 90), r.uniform(20, 50), h + 8), np.array([(.62, .61, .58), (.45, .42, .38), (.30, .33, .38), (.55, .36, .25)])[r.integers(4)] * r.uniform(.7, 1.1), r.uniform(0, 3))
    B.out('sheds', m_attr('shed', .7, .3, noise=.2, scale=.1), T_['far']); mh = m_hill()
    for k, (D0, D1, h0, sd) in enumerate(((1700, 2900, 70, 1), (3200, 5600, 230, 2), (7000, 11000, 620, 3))):
        th, w = np.linspace(0, 2 * np.pi, 481)[:-1], np.linspace(0, 1, 14); TH, W_ = np.meshgrid(th, w, indexing='ij'); D_ = D0 + (D1 - D0) * W_; XY = np.stack([D_ * np.cos(TH), D_ * np.sin(TH)], -1); f = .5 + .32 * noise2(XY.reshape(-1, 2), D0 * .42, 30 + sd) + .16 * noise2(XY.reshape(-1, 2), D0 * .14, 33 + sd) + .07 * noise2(XY.reshape(-1, 2), D0 * .05, 36 + sd); Zh = h0 * np.clip(f.reshape(TH.shape), .05, 1.6) * np.sin(np.pi * np.clip(W_ * .92 + .04, 0, 1)) ** .8 - 14; mesh(f'hill{k}', np.concatenate([XY, Zh[..., None]], -1).reshape(-1, 3), np.array(grid_faces(481 - 1, 14)), [mh], T_['far'], True)
    th = np.linspace(0, 2 * np.pi, 97)[:-1]; ring = lambda R, z: np.c_[R * np.cos(th), R * np.sin(th), np.full(96, z)]; mesh('plain', np.vstack([ring(700, -9), ring(12000, -14)]), grid_faces(2, 96, True), [mh], T_['far'])
def noise2(XY, scale, seed):
    """smooth unit noise on world xy"""
    from scipy.ndimage import map_coordinates; q = np.random.default_rng(seed).standard_normal((128, 128)); q = gaussian_filter1d(gaussian_filter1d(q, 1, 0, mode='wrap'), 1, 1, mode='wrap'); q /= q.std(); p = np.asarray(XY) / scale; return map_coordinates(q, [p[..., 0] * 1.5 + 500, p[..., 1] * 1.5 + 500], order=1, mode='grid-wrap')
def bpy_height(gx, Z, p):
    from scipy.interpolate import RegularGridInterpolator; return RegularGridInterpolator((gx, gx), Z, bounds_error=False, fill_value=0)(np.asarray(p))
def camspot3():
    b, t, n = frame(690.); return b + t * 184 + n * 6.5
if __name__ == '__main__':
    import time; t0 = time.time(); reset(); build(); 
    for c in bpy.data.collections:
        if c.name.startswith('src_'): c.use_fake_user = True
    os.makedirs('assets/env', exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('assets/env/env.blend'), relative_remap=True); print('env built %.0fs' % (time.time() - t0), len(bpy.data.objects), 'objects')
