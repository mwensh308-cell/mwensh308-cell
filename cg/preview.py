"""Block-car preview. usage: preview.py shot[,shot..] [step [first [end]]]   (first/end: film frames, to split work over cores)"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bl import *; import shots as SH; from track import *
sc = reset(); w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.42, .58, .85, 1); bg.inputs[1].default_value = .9
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 4; sun.data.angle = .009
az, el = np.radians(253), np.radians(53); d = Matrix(((1, 0, 0), (0, 1, 0), (0, 0, 1))); from mathutils import Vector
sun.rotation_euler = Vector((np.sin(az) * np.cos(el), np.cos(az) * np.cos(el), np.sin(el))).to_track_quat('Z', 'Y').to_euler()
M = {k: flat(k, c) for k, c in dict(road=(.11, .11, .115), grass=(.17, .19, .07), gravel=(.45, .38, .28), run=(.19, .19, .2), white=(.75, .75, .75), red=(.5, .04, .03), wall=(.55, .55, .55), stand=(.35, .37, .42), crowd=(.5, .4, .35), dark=(.02, .02, .025), hill=(.10, .14, .09), tyre=(.015, .015, .015)).items()}
def ribbon(name, s, l0, l1, n, mat, dz=0., kerbs=False):
    x = np.linspace(0, 1, n); L = l0[:, None] * (1 - x) + l1[:, None] * x; V = world(s[:, None], L, dz, kerbs)
    return mesh(name, V.reshape(-1, 3), grid_faces(len(s), n), [mat] if not isinstance(mat, list) else mat)
s = np.arange(-415, 1840, 4.); L, R = eL(s), eR(s)
ribbon('road', s, R, L, 5, M['road']); ribbon('vl', s, L, np.asarray(bL(s)), 8, M['grass'], -.01); ribbon('vr', s, np.asarray(bR(s)), R, 8, M['grass'], -.01)
for a, b, m, side, o0, o1 in ((600, 860, 'run', 'L', 0, 22), (690, 850, 'gravel', 'L', 22, 60), (965, 1330, 'gravel', 'L', 3, 28), (-250, 560, 'run', 'R', 0, 2)):
    q = np.arange(a, b, 4.); e = eL(q) if side == 'L' else eR(q); g = 1 if side == 'L' else -1; lim = np.abs(bL(q) if side == 'L' else bR(q)) - .5
    o1v = np.minimum(np.abs(e) + o1, lim); o0v = np.minimum(np.abs(e) + o0, lim); ribbon('z' + m + str(a), q, g * (o0v if g > 0 else o1v), g * (o1v if g > 0 else o0v), 5, M[m], .02)
for side, a, b, wd in KERBS:
    q = np.arange(a, b + .1, 1.); e = eL(q) if side == 'L' else eR(q); l0, l1 = (e, e + wd) if side == 'L' else (e - wd, e)
    o = ribbon('kerb', q, l0 - .02, l1 + .14, 6, [M['red'], M['white']], .01, True); o.data.polygons.foreach_set('material_index', np.repeat((np.arange(len(q) - 1) // 2) % 2, 5))
for e in (L - .12, R): ribbon('line', s, e, e + .12, 2, M['white'], .012)
for nm, e, h in (('wl', bL(s), 1.1), ('wr', bR(s), 1.1)):
    P = world(s, e, -.2); mesh(nm, np.vstack([P, P + [0, 0, h + .2]]), np.c_[np.arange(len(s) - 1), np.arange(1, len(s)), np.arange(1, len(s)) + len(s), np.arange(len(s) - 1) + len(s)], [M['wall']])
gx = np.arange(-900, 1100, 12.); X, Y = np.meshgrid(gx, gx, indexing='ij'); XY = np.c_[X.ravel(), Y.ravel()]; st, lt = to_track(XY)
ins = (lt < bL(st)) & (lt > bR(st)); mesh('terrain', np.c_[XY, terrain_z(XY) - 1.2 * ins - .2], grid_faces(len(gx), len(gx)), [M['grass']])
def stand(a, b, l0, depth, h, roof=0):
    q = np.arange(a, b, 8.); P0, P1 = world(q, np.full(len(q), l0), .5), world(q, np.full(len(q), l0 + np.sign(l0) * depth), h)
    mesh('st', np.vstack([P0, P1, P1 - [0, 0, h + 1]]), np.vstack([np.c_[i * len(q) + np.arange(len(q) - 1), i * len(q) + np.arange(1, len(q)), (i + 1) * len(q) + np.arange(1, len(q)), (i + 1) * len(q) + np.arange(len(q) - 1)] for i in (0, 1)]), [M['crowd']])
    if roof: r0, r1 = world(q, np.full(len(q), l0 + np.sign(l0) * 4), h + roof), world(q, np.full(len(q), l0 + np.sign(l0) * (depth + 3)), h + roof - 1); mesh('rf', np.vstack([r0, r1]), grid_faces(2, len(q)), [M['stand']])
stand(-90, 260, 22, 26, 14, 7); stand(330, 580, 21, 18, 9); stand(1040, 1270, 60, 24, 11); 
q = np.arange(-90, 330, 10.); 
for l, h0, h1 in ((-27, 0, 13), ): P = world(q, np.full(len(q), l)); Pb = world(q, np.full(len(q), l - 18.)); mesh('pit', np.vstack([P, P + [0, 0, h1], Pb + [0, 0, h1]]), grid_faces(3, len(q)), [M['stand']])
for k in range(0, 1): 
    a, b = world(4, 7.5), world(4, -10.); V, F = join([box(a + [0, 0, 3.5], (.5, .5, 7)), box(b + [0, 0, 3.5], (.5, .5, 7))]); mesh('gantry', V, F, [M['dark']]); n = b - a; V, F = box((0, 0, 0), (np.linalg.norm(n), .8, 1.2)); g = mesh('gb', V, F, [M['dark']]); g.location = (a + b) / 2 + [0, 0, 6.6]; g.rotation_euler[2] = np.arctan2(n[1], n[0])
r = np.linspace(0, 2 * np.pi, 160, endpoint=False); H = 60 + 90 * np.abs(np.sin(r * 2.3) + .5 * np.sin(r * 7 + 1)); D = 3500
mesh('hills', np.vstack([np.c_[D * np.cos(r), D * np.sin(r), -20 + 0 * r], np.c_[1.15 * D * np.cos(r), 1.15 * D * np.sin(r), H]]), grid_faces(2, 160, True), [M['hill']])
def blockcar(nm, col):
    c = flat(nm + '1', hexlin(col), .35); D = M['dark']; e = bpy.data.objects.new(nm, None); sc.collection.objects.link(e); e.rotation_mode = 'QUATERNION'
    main = [box((.9, 0, .36), (2.2, .42, .36)), box((-.7, 0, .52), (1.7, .5, .62)), box((-.35, 0, .33), (1.7, 1.35, .42)), box((2.35, 0, .2), (.9, .3, .16))]
    dk = [box((0, 0, .07), (3.0, 1.45, .06)), box((2.45, 0, .13), (.5, 1.85, .05)), box((-2.35, 0, .85), (.4, 1.05, .06)), box((-2.35, .53, .6), (.5, .03, .6)), box((-2.35, -.53, .6), (.5, .03, .6)), box((.35, 0, .92), (.9, .6, .05)), box((0, 0, .8), (.26, .24, .25))]
    for i, (p, m) in enumerate(((main, c), (dk, D))): V, F = join(p); o = mesh(nm + str(i), V, F, [m]); o.parent = e
    W = {}; a = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    for k, (x, y, wd) in dict(FL=(1.7, .81, .28), FR=(1.7, -.81, .28), RL=(-1.7, .7625, .375), RR=(-1.7, -.7625, .375)).items():
        V = np.vstack([np.c_[.355 * np.cos(a), np.full(24, t * wd / 2), .355 * np.sin(a)] for t in (-1, 1)]); F = [[i, (i + 1) % 24, (i + 1) % 24 + 24, i + 24] for i in range(24)] + [list(range(24))[::-1], list(range(24, 48))]
        V2, F2 = box((.18, 0, 0), (.2, wd + .02, .05)); VV, FF = join([(V, F), (V2, F2)]); o = mesh(nm + k, VV, FF, [M['tyre'], c], mat_idx=[0] * len(F) + [1] * 6); o.parent = e; o.rotation_mode = 'ZYX'; o.location = (x, y, .355); W[k] = o
    return e, W
cars = [(SH.ANT, *blockcar('ANT', '#80ED99')), (SH.RUS, *blockcar('RUS', '#4CC9F0'))]
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_end = 9000; cam.data.clip_start = .03
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = 5; cy.use_adaptive_sampling = False; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_quality = 'FAST'; cy.max_bounces = 2; cy.diffuse_bounces = 1; cy.caustics_reflective = cy.caustics_refractive = False
sc.render.use_persistent_data = True; sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('TH', 1)); sc.render.resolution_x, sc.render.resolution_y = 960, 540; sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = -.3
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92; os.makedirs('work/prev', exist_ok=True)
step = int(sys.argv[2]) if len(sys.argv) > 2 else 1; F0, F1 = (list(map(int, sys.argv[3:5])) + [0, 9999][len(sys.argv[3:5]):])
for k in map(int, sys.argv[1].split(',')):
    a, b = SH.SHOTS[k]; a, b = max(a, F0), min(b, F1); t0 = time.time()
    for f in range(a, b, step):
        t = float(SH.data_time(f, k)); C = SH.camera(k, t); m = Matrix(C['R'].tolist()).to_4x4(); m.translation = C['pos'].tolist(); cam.matrix_world = m; cam.data.lens = C['lens']
        for c, e, W in cars:
            q = c.at(t); Rm = SH.rot(q['yaw'], q['pitch'], q['roll']); e.rotation_quaternion = Matrix(Rm.tolist()).to_quaternion(); e.location = (q['x'], q['y'], q['z'])
            for n, o in W.items():
                p = np.array([o.location[0], o.location[1], 0]); wz = q['contact'][n] + SH.RW; base = q['z'] + (Rm @ p)[2]; o.location[2] = wz - base; o.rotation_euler = (0, q['spin'], q['steer'] if n[0] == 'F' else 0)
        sc.render.filepath = os.path.abspath(f'work/prev/f{f:04d}.jpg'); bpy.ops.render.render(write_still=True)
    print('shot', k, 'done %.2f s/frame' % ((time.time() - t0) / max(1, len(range(a, b, step)))), flush=True)
