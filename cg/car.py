"""Original 2026-style open-wheel car. x forward, y left, z up, origin on the ground at mid wheelbase. usage: car.py -> assets/car/car.blend"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bl import *; from geo import *; import paint as PT, mats as MT
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets/car')
XF, XR, YF, YR, RW = 1.70, -1.70, .81, .7625, .355

# ---------------------------------------------------------------- body surfaces
def chassis_loft():
    st = {}
    for x, w, zb, zt in ((2.665, .050, .222, .262), (2.64, .082, .208, .280), (2.58, .102, .200, .302), (2.40, .122, .204, .362), (2.10, .148, .222, .455), (1.80, .178, .236, .532), (1.50, .215, .236, .592),
                         (1.20, .252, .220, .632), (.90, .290, .180, .655), (.60, .325, .140, .664), (.30, .350, .110, .668), (0., .362, .095, .676), (-.25, .355, .095, .700), (-.45, .33, .10, .70)):
        h = zt - zb; st[x] = [(0, zb), (.52 * w, zb + .01 * h), (.80 * w, zb + .10 * h), (.955 * w, zb + .33 * h), (1.0 * w, zb + .58 * h), (.95 * w, zb + .80 * h), (.72 * w, zb + .945 * h), (.36 * w, zb + .992 * h), (0, zt)]
    return Loft(st, 170, 40)
def rear_loft():
    S = {.33: [(0, .115), (.36, .115), (.45, .14), (.50, .25), (.62, .41), (.60, .535), (.47, .575), (.34, .58), (.2, .58), (0, .58)],
         .29: [(0, .10), (.39, .10), (.49, .135), (.55, .26), (.695, .41), (.68, .555), (.51, .600), (.35, .605), (.2, .605), (0, .605)],
         .20: [(0, .095), (.41, .095), (.51, .13), (.572, .26), (.732, .41), (.713, .565), (.53, .611), (.36, .615), (.2, .62), (0, .625)],
         .0: [(0, .09), (.42, .09), (.52, .13), (.578, .26), (.745, .41), (.725, .557), (.54, .606), (.36, .626), (.21, .655), (0, .668)],
         -.3: [(0, .09), (.42, .09), (.52, .13), (.575, .25), (.742, .395), (.722, .533), (.54, .585), (.34, .640), (.215, .735), (0, .80)],
         -.6: [(0, .09), (.41, .09), (.50, .125), (.55, .23), (.715, .355), (.695, .483), (.52, .540), (.305, .622), (.19, .765), (0, .888)],
         -.9: [(0, .09), (.385, .09), (.455, .12), (.50, .20), (.655, .30), (.635, .420), (.47, .485), (.27, .585), (.168, .725), (0, .848)],
         -1.2: [(0, .09), (.335, .09), (.39, .11), (.425, .17), (.55, .25), (.535, .350), (.40, .420), (.238, .525), (.147, .655), (0, .768)],
         -1.5: [(0, .095), (.265, .095), (.305, .115), (.325, .155), (.42, .215), (.41, .290), (.315, .358), (.203, .455), (.126, .570), (0, .670)],
         -1.8: [(0, .11), (.195, .11), (.23, .13), (.245, .16), (.305, .20), (.298, .255), (.235, .312), (.167, .395), (.107, .485), (0, .560)],
         -2.1: [(0, .16), (.13, .16), (.15, .175), (.163, .20), (.195, .23), (.19, .265), (.160, .312), (.128, .360), (.086, .415), (0, .465)],
         -2.36: [(0, .235), (.07, .235), (.082, .245), (.092, .262), (.108, .28), (.108, .302), (.100, .330), (.084, .358), (.058, .384), (0, .405)]}
    def d(G):                                                            # raked inlet: upper lip leads the lower
        x, y, z = G[..., 0], np.abs(G[..., 1]), G[..., 2]; f = np.clip((x + .25) / .58, 0, 1) ** 2 * np.clip((y - .30) / .15, 0, 1); G = G.copy(); G[..., 0] = x + f * (z - .41) * .62; return G
    return Loft(S, 220, 56, d)
def air_loft():
    st = {}
    for x, w, zb, zt in ((-.215, .092, .755, .955), (-.24, .104, .742, .972), (-.30, .113, .73, .985), (-.42, .122, .70, .990), (-.62, .124, .62, .972), (-.85, .112, .55, .915), (-1.1, .085, .50, .822), (-1.35, .05, .45, .70)):
        h = zt - zb; st[x] = [(0, zb), (.45 * w, zb + .01 * h), (.72 * w, zb + .13 * h), (.90 * w, zb + .38 * h), (1. * w, zb + .66 * h), (.90 * w, zb + .86 * h), (.52 * w, zb + .98 * h), (0, zt)]
    return Loft(st, 90, 30)

def build(drv):
    L = PT.LIV[drv]; TD = MT.TEX; C = coll('CAR_' + drv); P = {}
    root = bpy.data.objects.new(drv + '_root', None); C.objects.link(root)
    def add(nm, part, mat, smooth=True, parent=root, loc=None, bevel=0, mods=()):
        V, F, U = part; o = mesh(f'{drv}_{nm}', V, F, mat if isinstance(mat, list) else [mat], C, smooth, U); o.parent = parent
        if loc is not None: o.location = loc
        if smooth: 
            es = o.modifiers.new('es', 'EDGE_SPLIT'); es.split_angle = np.radians(38)
        P[nm] = o; return o
    M = {k: bpy.data.materials.get(k) for k in ('carbon', 'carbon_matte', 'tyre', 'disc', 'rim', 'nut', 'black', 'foam', 'suit', 'visor', 'mirror', 'led', 'metal', 'glove', 'screen')}
    if not M['carbon']:
        M.update(carbon=MT.carbon('carbon'), carbon_matte=MT.carbon('carbon_matte', .25, .42, None, .6), tyre=MT.tyre(), disc=MT.disc(), rim=MT.plain('rim', (.030, .031, .034), .34, .85, .4, .15), black=MT.plain('black', (.012, .012, .013), .55),
                 foam=MT.plain('foam', (.022, .022, .024), .85), suit=MT.plain('suit', (.035, .04, .06), .85), visor=MT.glass_dark(), mirror=MT.plain('mirror', (.8, .82, .85), .03, 1.), led=MT.plain('led', (.25, .008, .006), .25, 0, 1., .08, Emission_Color=(1, .03, .015), Emission_Strength=.6),
                 metal=MT.plain('metal', (.42, .41, .39), .30, 1.), glove=MT.plain('glove', (.05, .05, .055), .8), screen=MT.plain('screen', (.01, .01, .012), .15, 0, 1., .05, Emission_Color=(.1, .5, .35), Emission_Strength=.8))
    M['nut'] = MT.plain('nut_' + drv, hexlin(L['nut']), .3, .9, .5)
    acc = MT.worn('accent_' + drv, hexlin(L['main'])); dark = MT.worn('dark_' + drv, hexlin(L['dark']), None, .07); flap = MT.worn('flap_' + drv, hexlin(L['main']), (.60, hexlin(L['dark']), (.62, .63, .62)))
    PM = {}
    def painted(nm, loft, W, H):
        X, N = loft.texpos(W, H); PT.save(f'{drv}_{nm}', *PT.livery(drv, nm, X, N), TD); PM[nm] = MT.paint(f'paint_{drv}_{nm}', f'{drv}_{nm}'); return PM[nm]
    # -------- tub, engine cover, airbox, with real openings cut in
    ch, re, ai = chassis_loft(), rear_loft(), air_loft()
    o_ch = add('chassis', ch.mesh(), painted('chassis', ch, 6144, 2048)); o_re = add('rear', re.mesh(), painted('rear', re, 6144, 3072)); o_ai = add('air', ai.mesh(), painted('air', ai, 3072, 1536))
    def cutter(nm, V, F): o = mesh(nm, V, F, [M['black']], C); o.hide_render = True; return o
    th = np.linspace(0, 2 * np.pi, 72, endpoint=False); cx = .235 + np.sign(np.cos(th)) * np.abs(np.cos(th)) ** .75 * .395; cy = np.sign(np.sin(th)) * np.abs(np.sin(th)) ** .75 * (.232 - .055 * np.clip((cx - .2) / .43, 0, 1))
    lay = [(z, k) for z, k in ((.20, .94), (.45, .97), (.60, .985), (.66, 1.0), (.72, 1.05), (1.0, 1.05))]; V = np.vstack([np.c_[.235 + (cx - .235) * k, cy * k, np.full(72, z)] for z, k in lay])
    ck = cutter('cut_cockpit', V, [list(f) for f in grid_faces(len(lay), 72, True, True)] + [list(range(72))[::-1], list(range(72 * (len(lay) - 1), 72 * len(lay)))])
    def duct(nm, c, hw, hh, x0, x1, tilt=0., taper=.7, pw=.55):
        a = np.linspace(0, 2 * np.pi, 40, endpoint=False); yy, zz = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** pw * hw, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** pw * hh
        A, B = np.c_[np.full(40, x0) + zz * tilt, c[0] + yy, c[1] + zz], np.c_[np.full(40, x1), c[0] + yy * taper, c[1] + zz * taper]; return cutter(nm, np.vstack([A, B]), [[i, 40 + i, 40 + (i + 1) % 40, (i + 1) % 40] for i in range(40)] + [list(range(40)), list(range(40, 80))[::-1]])
    cL, cR, cA = duct('cut_l', (.530, .498), .158, .068, .62, -.35), duct('cut_r', (-.530, .498), .158, .068, .62, -.35), duct('cut_a', (0, .868), .074, .082, 0., -.62, 0, .8, .8)
    def cut(o, cs):
        for c in cs: b = o.modifiers.new('b', 'BOOLEAN'); b.object = c; b.operation = 'DIFFERENCE'; b.solver = 'EXACT'; b.material_mode = 'TRANSFER'; 
        o.modifiers.move(0, len(o.modifiers) - 1); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me
    cut(o_ch, [ck]); cut(o_re, [ck, cL, cR]); cut(o_ai, [cA])
    for c in (ck, cL, cR, cA): bpy.data.objects.remove(c)
    # inlet and cockpit rims
    rim = np.c_[.235 + (cx - .235) * 1.012, cy * 1.012, .664 + .062 * np.clip((-.02 - cx) / .15, 0, 1)]; add('cockpit_rim', sweep(np.vstack([rim, rim[:1]]), .010, .010, seg=90, n=8), M['black'])
    def panel(nm, parts, pl, W, H):
        V, F, U = merge(parts); ms = []
        for sd in 'LR':
            X, N = pl.texpos(W, H); N = N * (1 if sd == 'L' else -1); PT.save(f'{drv}_{nm}{sd}', *PT.livery(drv, nm, X, N), TD); ms.append(MT.paint(f'paint_{drv}_{nm}{sd}', f'{drv}_{nm}{sd}'))
        o = add(nm, (V, F, U), ms); o.data.polygons.foreach_set('material_index', [0 if q.normal[1] >= 0 else 1 for q in o.data.polygons]); return o
    # -------- shark fin
    fo = np.array([(-.80, .86), (-1.0, .845), (-1.6, .795), (-2.02, .765), (-2.10, .74), (-2.06, .50), (-2.0, .42), (-1.5, .55), (-1.1, .70)]); V, F, U = plate(curve(fo, 80, True), .007); 
    class Pl:                                                            # planar painter for flat panels
        def __init__(s, x0, x1, z0, z1, y=0): s.b = (x0, x1, z0, z1, y)
        def texpos(s, W, H):
            x0, x1, z0, z1, y = s.b; a, b = np.meshgrid(x0 + (x1 - x0) * (np.arange(W) + .5) / W, z0 + (z1 - z0) * (np.arange(H) + .5) / H); return np.stack([a, a * 0 + y, b], -1).astype(np.float32), np.stack([a * 0, a * 0 + 1, a * 0], -1).astype(np.float32)
        def uv(s, V): x0, x1, z0, z1, _ = s.b; return np.c_[(V[:, 0] - x0) / (x1 - x0), (V[:, 2] - z0) / (z1 - z0)]
    pl = Pl(-2.12, -.78, .40, .90); panel('fin', [(V, F, pl.uv(V))], pl, 2048, 768)
    # -------- halo with fairing
    hz = lambda y: .905 - .10 * (abs(y) / .31) ** 2.2
    ring = [(-.27, .305, .690), (-.19, .312, .772), (-.02, .308, .842), (.20, .283, .893), (.42, .215, .921), (.565, .110, .932), (.600, 0, .934)]; ring = ring + [(x, -y, z) for x, y, z in ring[-2::-1]]
    add('halo', merge([sweep(ring, .031, .0235, seg=110, n=22, power=2.5), sweep([(.60, 0, .930), (.665, 0, .865), (.735, 0, .765), (.80, 0, .645)], [.017, .012, .013, .022], [.040, .036, .042, .06], up=(1, 0, .6), seg=26, n=20)]), MT.carbon('halo_' + drv, .45, .40, (.017, .017, .018), .8))
    add('halo_trim', sweep([(p[0] + .004, p[1] * 1.004, p[2] + .0245) for p in ring[3:-3]], .009, .0022, seg=80, n=10), acc)
    # -------- driver
    PT.helmet_tex(drv, TD); PM['helmet'] = MT.paint('helmet_' + drv, 'helmet_' + drv, .035)
    na, ne = 97, 49; az, el = np.meshgrid(np.linspace(-np.pi, np.pi, na), np.linspace(-np.pi / 2, np.pi / 2, ne), indexing='ij')
    X = np.cos(el) * np.cos(az); Y = np.cos(el) * np.sin(az); Z = np.sin(el); chin = np.clip(-Z, 0, 1) * np.clip(X, 0, 1); HX = .137 * X * (1 + .10 * (X > 0) * X) + .035 * chin; HY = .122 * Y * (1 - .10 * np.clip(-Z, 0, 1)); HZ = .134 * np.sign(Z) * np.abs(Z) ** .96; HZ = np.where(HZ < -.105, -.105 + (HZ + .105) * .3, HZ)
    HP = np.stack([HX, HY, HZ], -1); hc = np.array([.055, 0, .800]); add('helmet', (HP.reshape(-1, 3) + hc, grid_faces(na, ne), np.stack([(az + np.pi) / 2 / np.pi, el / np.pi + .5], -1).reshape(-1, 2)), PM['helmet'])
    sel = (np.abs(az[:, 0]) < 1.42); vs = HP[sel][:, 21:36] * 1.022; e2 = np.linspace(-1, 1, vs.shape[0])[:, None]; vs = vs + np.stack([0 * vs[..., 0], 0 * vs[..., 0], .012 * e2 ** 2 * np.linspace(-1, .2, vs.shape[1])[None]], -1) * -1
    add('visor', (vs.reshape(-1, 3) + hc, grid_faces(*vs.shape[:2]), np.zeros((vs.shape[0] * vs.shape[1], 2))), M['visor'])
    add('hroof', merge([sweep([(.055 - .098, y, .800 + .100 - 1.2 * y * y) for y in (-.045, 0, .045)], .016, .004, seg=10, n=10)]), M['black'])                                  # rear helmet spoiler
    add('headrest', merge([sweep([(.36, .215, .668), (.18, .222, .700), (-.02, .212, .722), (-.12, .15, .738), (-.145, 0, .742), (-.12, -.15, .738), (-.02, -.212, .722), (.18, -.222, .700), (.36, -.215, .668)], .042, [.026, .034, .05, .055, .05, .034, .026], seg=70, n=16, power=3)]), M['foam'])
    add('torso', merge([sweep([(.02, -.235, .565), (.0, 0, .632), (.02, .235, .565)], .10, .085, seg=24, n=18), sweep([(.06, .19, .56), (.22, .20, .49), (.36, .10, .555)], .043, .043, seg=16, n=12), sweep([(.06, -.19, .56), (.22, -.20, .49), (.36, -.10, .555)], .043, .043, seg=16, n=12), sweep([(-.01, .055, .690), (.05, .07, .655), (.18, .06, .56)], .024, .003, seg=10), sweep([(-.01, -.055, .690), (.05, -.07, .655), (.18, -.06, .56)], .024, .003, seg=10)]), M['suit'])
    V, F, U = plate(curve([(-.135, 0), (-.13, .055), (-.05, .062), (.05, .062), (.13, .055), (.135, 0), (.11, -.055), (.03, -.05), (-.03, -.05), (-.11, -.055)], 60, True), .03, bev=.006); add('wheel_st', (np.c_[.43 + V[:, 1] - .25 * V[:, 2], V[:, 0], .575 + V[:, 2]], F, U), M['black'])
    V, F, U = plate([(-.045, -.02), (.045, -.02), (.045, .032), (-.045, .032)], .002); add('dash', (np.c_[.4125 + V[:, 1] - .25 * V[:, 2], V[:, 0], .575 + V[:, 2]], F, U), M['screen'])
    add('hands', merge([sweep([(.40, s * .128, .545), (.425, s * .130, .575), (.40, s * .122, .608)], .036, .028, seg=10, n=12) for s in (1, -1)]), M['glove'])
    # -------- floor, diffuser, boards
    fl = [(1.12, 0), (1.12, .26), (1.05, .42), (.90, .58), (.70, .69), (.45, .735), (0, .742), (-.6, .738), (-1.0, .705), (-1.22, .60), (-1.34, .515), (-1.6, .49), (-1.95, .475), (-1.98, .46), (-1.98, 0)]; fl = np.array(fl + [(x, -y) for x, y in fl[-2:0:-1]])
    V, F, U = plate(fl, .022, bev=.004); z = .066 + V[:, 1] + .030 * np.clip((V[:, 0] - .75) / .37, 0, 1) ** 2 + .012 * np.clip((np.abs(V[:, 2]) - .60) / .14, 0, 1) ** 2
    parts = [(np.c_[V[:, 0], V[:, 2], z], [f[::-1] for f in F], U)]
    nx, ny = 26, 17; xs, ys = np.linspace(-1.42, -2.28, nx), np.linspace(-.50, .50, ny); XX, YY = np.meshgrid(xs, ys, indexing='ij'); ZZ = .050 + .255 * ((-1.42 - XX) / .86) ** 1.45; parts.append((np.stack([XX, YY, ZZ], -1).reshape(-1, 3), grid_faces(nx, ny), np.stack([XX, YY], -1).reshape(-1, 2)))
    zt = lambda x: .050 + .255 * np.clip((-1.42 - x) / .86, 0, 1) ** 1.45
    for y in (-.5, .5, -.30, .30, -.13, .13):
        xs2 = np.linspace(-1.50, -2.28, 14); top = zt(xs2) + (.012 if abs(y) > .4 else 0); bot = np.maximum(.045, top - (.30 if abs(y) > .4 else .15)); o2 = np.r_[np.c_[xs2, top], np.c_[xs2, bot][::-1]]; V, F, U = plate(o2, .006, bev=.001); parts.append((V + [0, y, 0], F, U))
    for s in (1, -1):
        for y, x0 in ((.31, 1.10), (.42, 1.03), (.53, .93), (.63, .80)):
            xs2 = np.linspace(x0, x0 - .55, 12); w = np.linspace(0, 1, 12); o2 = np.r_[np.c_[xs2, .085 + .12 * np.sin(np.pi * np.clip(w * 1.15, 0, 1)) ** .7], np.c_[xs2, np.full(12, .045)][::-1]]; V, F, U = plate(o2, .006, bev=.001); parts.append((V * [1, 1, 1] + np.c_[0 * V[:, 0], s * (y + .10 * ((x0 - V[:, 0]) / .55) ** 1.6), 0 * V[:, 0]], F, U))
        parts.append(wing([(-.62, 0, .098, .055, 12), (0, .0, .092, .06, 10), (.55, 0, .094, .05, 8)], 20, n=10)); V, F, U = parts[-1]; parts[-1] = (np.c_[-.18 + V[:, 1], s * (.772 + V[:, 0] * -1 - .03), V[:, 2]], F if s > 0 else [f[::-1] for f in F], U)
    add('floor', merge(parts), M['carbon_matte'])
    b = []
    for s in (1, -1):                                                    # wheel-wake boards ahead of the sidepods
        for k, (z0, z1) in enumerate(((.105, .20), (.215, .30), (.315, .385))):
            xs2 = np.linspace(1.02 - .05 * k, .42, 14); o2 = np.r_[np.c_[xs2, z1 - .03 * np.linspace(0, 1, 14)[::-1] ** 2], np.c_[xs2, np.full(14, z0)][::-1]]; V, F, U = plate(o2, .006, bev=.001); b.append((V + np.c_[0 * V[:, 0], s * (.615 + .13 * ((1.02 - V[:, 0]) / .6) ** 1.3 + .05 * (V[:, 2] - .1)), 0 * V[:, 0]], F, U))
        b.append(sweep([(.80, s * .655, .08), (.80, s * .668, .37)], .016, .006, up=(0, 1, 0), seg=4, n=10)); b.append(sweep([(.52, s * .705, .08), (.52, s * .728, .37)], .016, .006, up=(0, 1, 0), seg=4, n=10))
        b.append(sweep([(.60, s * .32, .33), (.60, s * .50, .335), (.60, s * .70, .34)], .03, .006, seg=8, n=10))
    add('boards', merge(b), M['carbon'])
    # -------- front wing
    fw = [(0, 2.70, .128, .27, 4), (.22, 2.70, .124, .27, 4), (.5, 2.665, .102, .285, 6), (.75, 2.60, .092, .275, 7), (.905, 2.54, .096, .25, 7)]; full = lambda a: a + [(-r[0], *r[1:]) for r in a if r[0] > 0]
    add('fw_main', merge([wing(full(fw), 72), *[(lambda p: (p[0] + [0, y, 0], p[1], p[2]))(plate(curve([(2.60, .135), (2.62, .20), (2.60, .235), (2.52, .24), (2.44, .235), (2.47, .16), (2.50, .14)], 40, True), .012, bev=.004)) for y in (.062, -.062)]]), M['carbon'])
    f1 = [(.115, 2.465, .158, .165, 20), (.5, 2.412, .138, .185, 22), (.75, 2.352, .128, .18, 22), (.893, 2.312, .130, .165, 20)]; f2 = [(.115, 2.322, .222, .14, 36), (.5, 2.252, .214, .160, 39), (.75, 2.196, .203, .155, 39), (.893, 2.166, .194, .14, 35)]
    pv = np.array([2.36, 0, .145]); fl2 = [wing(f1, 34), wing(f2, 34)]; fl2 = fl2 + [mirror(p) for p in fl2]; sup = [sweep([(2.34, s * y, .150), (2.27, s * y, .195), (2.19, s * y, .235)], .004, .016, up=(0, 0, 1), seg=6, n=8) for s in (1, -1) for y in (.30, .62)]
    m1 = merge([(p[0] - pv, p[1], p[2]) for p in (fl2[0], fl2[2], *sup)]); m2 = merge([(p[0] - pv, p[1], p[2]) for p in (fl2[1], fl2[3])]); add('fw_flap1', m1, M['carbon'], loc=pv); add('fw_flap2', m2, flap, loc=pv)
    eo = curve([(2.60, .052), (2.605, .10), (2.52, .150), (2.36, .205), (2.18, .250), (2.04, .262), (2.0, .215), (2.02, .12), (2.05, .052), (2.3, .046)], 70, True); V, F, U = plate(eo, .010, bev=.003); pl = Pl(1.95, 2.66, .02, .34); eu = pl.uv(V); plf = pl
    tw = lambda V: .915 + .030 * ((2.6 - V[:, 0]) / .6) ** 2 * (1 - 1.2 * (V[:, 2] - .05))
    panel('fw_ep', [(np.c_[V[:, 0], V[:, 1] + tw(V), V[:, 2]], F, eu), (np.c_[V[:, 0], -V[:, 1] - tw(V), V[:, 2]], [f[::-1] for f in F], eu)], plf, 1024, 512)
    fp = curve([(2.56, .84), (2.50, .945), (2.2, .950), (2.05, .945), (2.03, .86), (2.3, .82)], 50, True); V, F, U = plate(fp, .008, bev=.002); add('fw_foot', merge([(np.c_[V[:, 0], s * V[:, 2], .050 + V[:, 1] + .02 * np.clip((2.3 - V[:, 0]) / .3, 0, 1) ** 2], F if s < 0 else [f[::-1] for f in F], U) for s in (1, -1)]), M['carbon'])
    # -------- rear wing
    pr = np.array([-2.33, 0, .845]); add('rw_main', merge([wing([(-.522, -2.085, .800, .262, 9), (0, -2.075, .782, .275, 8), (.522, -2.085, .800, .262, 9)], 40), *[(lambda p: (p[0] + [0, y, 0], p[1], p[2]))(plate(curve([(-2.15, .33), (-2.10, .52), (-2.08, .74), (-2.12, .84), (-2.22, .85), (-2.26, .815), (-2.18, .80), (-2.17, .72), (-2.20, .52), (-2.27, .34)], 60, True), .011, bev=.004)) for y in (.10, -.10)]]), M['carbon'])
    V, F, U = wing([(-.518, -2.335, .845, .155, 30), (0, -2.33, .832, .16, 29), (.518, -2.335, .845, .155, 30)], 36); add('rw_flap1', (V - pr, F, U), M['carbon'], loc=pr)
    V, F, U = wing([(-.518, -2.462, .922, .118, 50), (0, -2.458, .910, .122, 48), (.518, -2.462, .922, .118, 50)], 36); add('rw_flap2', (V - pr, F, U), acc if drv == 'RUS' else dark, loc=pr)
    eo = curve([(-2.02, .60), (-2.01, .80), (-2.05, .905), (-2.20, .945), (-2.50, .962), (-2.60, .95), (-2.615, .80), (-2.585, .60), (-2.53, .42), (-2.46, .33), (-2.36, .31), (-2.24, .36), (-2.12, .48)], 90, True); V, F, U = plate(eo, .012, bev=.004); pl = Pl(-2.64, -1.99, .29, .98); eu = pl.uv(V)
    panel('rw_ep', [(V + [0, .528, 0], F, eu), (V - [0, .528, 0], F, eu)], pl, 1024, 1024)
    add('rw_act', merge([sweep([(-2.17, 0, .80), (-2.28, 0, .865), (-2.40, 0, .90)], .010, .014, seg=8, n=10), sweep([(-2.20, s * .528, .35), (-2.05, s * .40, .28), (-1.92, s * .25, .26)], .035, .007, seg=10, n=12)][:1]), M['black'])
    # -------- rear structure, exhaust, lights, mirrors, antennas
    add('crash', merge([sweep([(-2.2, 0, .30), (-2.45, 0, .325), (-2.62, 0, .34)], [.075, .055, .042], [.07, .05, .040], seg=12, n=20, power=3.5)]), M['carbon'])
    V, F = box((-2.624, 0, .342), (.012, .062, .058)); add('light', (V, F, V[:, :2]), M['led'], False)
    ex = [(.046, 0), (.052, .0), (.054, .01), (.054, .16), (.048, .16), (.046, .1), (.040, -.0 + .12), (0, .12)]; V, F, U = lathe([(r, y) for r, y in [(0, .10), (.045, .10), (.047, .002), (.050, 0), (.053, .003), (.054, .18)]], 40); add('exhaust', (np.c_[-2.47 + V[:, 1], V[:, 0], .418 + V[:, 2]], [f[::-1] for f in F], U), M['metal'])
    mr = []; mg = []
    for s in (1, -1):
        V, F, U = sweep([(.690, s * .575, .735), (.665, s * .575, .735), (.615, s * .575, .735), (.590, s * .575, .735)], [.045, .088, .100, .098], [.012, .028, .033, .032], seg=14, n=26, power=3.2); mr.append((V, F, U))
        mr += [sweep([(.63, s * .50, .725), (.60, s * .42, .69), (.575, s * .235, .605)], .014, .004, seg=8, n=10), sweep([(.64, s * .56, .71), (.55, s * .57, .64), (.40, s * .58, .585)], .012, .004, seg=8, n=10)]
        V, F = box((.5885, s * .575, .735), (.002, .172, .050)); mg.append((V, F, V[:, :2]))
    add('mirrors', merge(mr), acc); add('mglass', merge(mg), M['mirror'], False)
    add('bits', merge([sweep([(1.72, 0, .545), (1.72, 0, .66)], .004, .004, up=(1, 0, 0), seg=4, n=8), sweep([(1.72, 0, .655), (1.80, 0, .655)], .004, .004, seg=4, n=8), sweep([(-.72, .02, .955), (-.73, .02, 1.035)], .012, .003, up=(0, 1, 0), seg=4, n=8), sweep([(1.18, .06, .625), (1.17, .06, .70)], .009, .003, up=(0, 1, 0), seg=4, n=8)]), M['black'])
    add('tcam', merge([sweep([(-.30, 0, 1.030), (-.36, 0, 1.032), (-.47, 0, 1.026)], [.02, .034, .02], [.012, .022, .010], seg=12, n=18), sweep([(-.38, 0, .98), (-.38, 0, 1.03)], .030, .010, up=(0, 1, 0), seg=4, n=12), wing([(-.105, -.335, 1.030, .06, 0), (0, -.325, 1.030, .07, 0), (.105, -.335, 1.030, .06, 0)], 14, n=10)]), M['black'])
    # -------- suspension
    A = []
    leg = lambda p, q, a=.040, b=.0085: sweep([p, q], a, b, seg=5, n=16)
    for s in (1, -1):
        m = lambda x, y, z: (x, s * y, z)
        A += [leg(m(1.715, .66, .490), m(1.93, .105, .468)), leg(m(1.700, .66, .490), m(1.36, .170, .520)), leg(m(1.70, .66, .205), m(1.95, .115, .290)), leg(m(1.69, .66, .205), m(1.34, .185, .285)),
              leg(m(1.67, .60, .235), m(1.60, .150, .530), .016, .012), leg(m(1.80, .66, .335), m(1.79, .140, .385), .030, .0085),
              leg(m(-1.70, .60, .490), m(-1.33, .20, .455)), leg(m(-1.70, .60, .490), m(-2.05, .12, .395)), leg(m(-1.70, .60, .205), m(-1.32, .28, .200)), leg(m(-1.70, .60, .205), m(-2.02, .13, .230)),
              leg(m(-1.62, .56, .24), m(-1.48, .19, .50), .016, .012), leg(m(-1.80, .60, .30), m(-1.98, .14, .30), .026, .008), leg(m(-1.70, .60, .355), m(-1.72, .14, .325), .030, .024)]
    add('susp', merge(A), M['carbon'])
    # -------- wheels
    for k, (x, y, hw, s) in dict(FL=(XF, YF, .140, 1), FR=(XF, -YF, .140, -1), RL=(XR, YR, .1875, 1), RR=(XR, -YR, .1875, -1)).items():
        up = bpy.data.objects.new(f'{drv}_{k}_up', None); C.objects.link(up); up.parent = root; up.location = (x, y, RW); up.rotation_mode = 'XYZ'
        sp = bpy.data.objects.new(f'{drv}_{k}_sp', None); C.objects.link(sp); sp.parent = up; sp.rotation_mode = 'XYZ'; P[k + '_up'], P[k + '_sp'] = up, sp
        g = lambda p: (p[0] * [1, s, 1], p[1] if s > 0 else [f[::-1] for f in p[1]], p[2])
        w = hw; half = [(.355, 0), (.3548, w * .35), (.3538, w * .62), (.350, w * .80), (.343, w * .905), (.331, w * .975), (.315, w * 1.012), (.296, w * 1.020), (.276, w * .995), (.258, w * .955), (.2455, w * .925), (.2375, w * .885)]
        q = curve(half, 40); pf = np.vstack([(q * [1, -1])[::-1], q[1:]]); V, F, U = lathe(pf, 128); U = U * [1, 1 / U[:, 1].max()]; o = add(k + '_tyre', g((V, [f[::-1] for f in F], np.concatenate([U.reshape(-1, 4, 2)[:, ::-1]]).reshape(-1, 2))), M['tyre'], parent=sp)
        if s < 0:                                                        # per-loop UVs must follow the flipped faces
            o.data.uv_layers[0].data.foreach_set('uv', U.astype(np.float32).ravel())
        e = w * .90; lip = [(.2385, e), (.2405, e + .004), (.2385, e + .008), (.231, e + .007), (.227, e - .004), (.223, e - .03), (.219, .02), (.219, -.05), (.223, -e + .03), (.231, -e - .006), (.2405, -e - .004), (.2385, -e)]; V, F, U = lathe(lip, 96); rim = [(V, F, np.zeros((len(V), 2)))]
        yo = e - .030                                                    # spoke plane near the outer face, dished towards the nut
        for i in range(10):
            a = 2 * np.pi * i / 10
            for da in (-.085, .085):
                c = lambda r, d, yy: (r * np.cos(a + d), yy, r * np.sin(a + d)); rim.append(sweep([c(.052, da * .6, yo - .040), c(.10, da * .8, yo - .030), c(.165, da * 1.35, yo - .010), c(.224, da * 1.9, yo + .004)], [.0125, .0105, .0095, .0145], [.017, .014, .012, .014], up=(0, 1, 0), seg=10, n=10, power=3))
        V, F, U = lathe([(0, yo - .012), (.030, yo - .014), (.046, yo - .022), (.062, yo - .036), (.066, yo - .056), (.060, yo - .07), (0, yo - .07)], 48); rim.append((V, [f[::-1] for f in F], np.zeros((len(V), 2)))); add(k + '_rim', g(merge(rim)), M['rim'], parent=sp)
        V, F, U = lathe([(0, yo + .012), (.012, yo + .012), (.014, yo + .006), (.024, yo + .006), (.027, yo - .002), (.031, yo - .014)], 6 * 4); add(k + '_nut', g((V, [f[::-1] for f in F], U)), M['nut'], parent=sp)
        rd = .168 if k[0] == 'F' else .150; yd = yo - .092; V, F, U = lathe([(.088, yd - .017), (rd, yd - .017), (rd + .001, yd - .014), (rd + .001, yd + .014), (rd, yd + .017), (.088, yd + .017), (.088, yd - .017)], 96); holes = []; add(k + '_disc', g((V, [f[::-1] for f in F], U)), M['disc'], parent=sp)
        V, F, U = lathe([(.030, yd + .02), (.086, yd + .012), (.092, yd + .004), (.092, yd - .02), (.03, yd - .02)], 48); add(k + '_bell', g((V, [f[::-1] for f in F], U)), M['metal'], parent=sp)
        # static: caliper, drum, duct
        an = np.linspace(np.radians(200 if k[0] == 'F' else 20), np.radians(275 if k[0] == 'F' else 95), 12); st_ = [sweep([(.150 * np.cos(q), yd, .150 * np.sin(q)) for q in an], .042, .036, up=(0, 1, 0) if False else (0, 1, .001), seg=14, n=14, power=4)]
        dy = yd - .045; V, F, U = lathe([(.0, dy), (.195, dy), (.200, dy + .01), (.200, dy + .03), (.197, dy + .03), (.197, dy + .012), (0, dy + .006)], 72); st_.append((V, F, np.zeros((len(V), 2)))); V, F, U = lathe([(.200, dy), (.198, -w * .9), (.17, -w * 1.02), (0, -w * 1.03)], 72); st_.append((V, F, U if len(U) == len(V) else np.zeros((len(V), 2))))
        st_.append(sweep([(.16, -w * 1.02, .06), (.17, -w * 1.02 - .05, .06), (.21, -w * 1.02 - .055, .06)], [.055, .05, .045], [.085, .075, .07], up=(0, 0, 1), seg=8, n=18, power=4)); add(k + '_stat', g(merge(st_)), M['carbon_matte'], parent=up)
    return root, P

if __name__ == '__main__':
    d = sys.argv[1]; reset(); os.makedirs(MT.TEX, exist_ok=True)
    if d == 'tex': PT.carbon_tile(MT.TEX); PT.tyre_tex(MT.TEX); sys.exit()
    r, P = build(d); print(d, sum(len(o.data.polygons) for o in P.values() if o.type == 'MESH'), 'polys', len(P), 'objects')
    bpy.ops.wm.save_as_mainfile(filepath=f'{D}/car_{d}.blend', relative_remap=True)
