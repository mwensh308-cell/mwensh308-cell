"""Final renderer. usage: render.py SHOT f0[:f1[:step]] [--w 2560] [--spp 128] [--noise .02] [--out dir] [--blur 1] [--t secs]
Resumable: frames whose EXR already exists are skipped. One EXR per frame: denoised combined (scene linear) + mist."""
import sys, os, time, argparse; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bl import *; import shots as SH; from track import *; from mathutils import Vector
ap = argparse.ArgumentParser(); ap.add_argument('shot', type=int); ap.add_argument('fr'); ap.add_argument('--w', type=int, default=2560); ap.add_argument('--spp', type=int, default=128); ap.add_argument('--noise', type=float, default=.02); ap.add_argument('--out', default='out/exr'); ap.add_argument('--blur', type=int, default=1); ap.add_argument('--th', type=int, default=0); ap.add_argument('--save'); A = ap.parse_args()
q = [int(x) for x in A.fr.split(':')]; FR = list(range(q[0], q[1] if len(q) > 1 else q[0] + 1, q[2] if len(q) > 2 else 1)); K = A.shot; SKY = .040; SUNAZ, SUNEL = np.radians(253.), np.radians(53.)
def setup():
    t0 = time.time(); bpy.ops.wm.open_mainfile(filepath=os.path.abspath('assets/env/env.blend')); sc = bpy.context.scene
    for d in ('ANT', 'RUS'):
        with bpy.data.libraries.load(os.path.abspath(f'assets/car/car_{d}.blend')) as (a, b): b.collections = ['CAR_' + d]
        sc.collection.children.link(b.collections[0])
    for o in bpy.data.objects:
        if o.type == 'MESH': o.cycles.use_motion_blur = False
    # light: physical sky plus a matching sun lamp (measured from the same sky model)
    w = bpy.data.worlds.new('sky'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; sk = nt.nodes.new('ShaderNodeTexSky'); sk.sun_disc = False; sk.sun_elevation = SUNEL; sk.sun_rotation = SUNAZ; sk.altitude = 130; sk.aerosol_density = 1.6; bg.inputs[1].default_value = SKY
    tc = nt.nodes.new('ShaderNodeTexCoord'); eq = nt.nodes.new('ShaderNodeTexEnvironment'); eq.image = bpy.data.images.load(os.path.abspath('assets/env/tex/clouds.exr')); eq.image.colorspace_settings.name = 'Non-Color'; nt.links.new(tc.outputs['Generated'], eq.inputs[0]); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(eq.outputs[0], sp.inputs[0])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(sp.outputs[0], mx.inputs[0]); nt.links.new(sk.outputs[0], mx.inputs[6]); cl = nt.nodes.new('ShaderNodeMix'); cl.data_type = 'RGBA'; nt.links.new(sp.outputs[1], cl.inputs[0]); cl.inputs[6].default_value = (10.5, 11.2, 12.2, 1); cl.inputs[7].default_value = (36, 34.5, 33, 1); nt.links.new(cl.outputs[2], mx.inputs[7]); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sx.inputs[0]); rp = nt.nodes.new('ShaderNodeMapRange'); rp.interpolation_type = 'SMOOTHERSTEP'; nt.links.new(sx.outputs[2], rp.inputs[0]); rp.inputs[1].default_value = -.05; rp.inputs[2].default_value = .55; rp.inputs[3].default_value = 1.75; rp.inputs[4].default_value = 1.0
    hz = nt.nodes.new('ShaderNodeVectorMath'); hz.operation = 'SCALE'; nt.links.new(mx.outputs[2], hz.inputs[0]); nt.links.new(rp.outputs[0], hz.inputs[3]); nt.links.new(hz.outputs[0], bg.inputs[0])
    w.cycles.sampling_method = 'MANUAL'; w.cycles.sample_map_resolution = 1024
    sl = bpy.data.lights.new('sun', 'SUN'); so = bpy.data.objects.new('sun', sl); sc.collection.objects.link(so); E = np.array([50.5, 43.2, 33.56]) * np.pi * SKY; sl.energy = E.max(); sl.color = E / E.max(); sl.angle = np.radians(.545)
    so.rotation_euler = Vector((np.sin(SUNAZ) * np.cos(SUNEL), np.cos(SUNAZ) * np.cos(SUNEL), np.sin(SUNEL))).to_track_quat('Z', 'Y').to_euler()
    haze(); animate(sc); settings(sc); print('setup %.1fs' % (time.time() - t0), flush=True); return sc
def haze():
    """aerial perspective inside every environment shader, so fence, leaf and blur edges get exactly their own share of air"""
    L = 8200.; air = np.array([.56, .66, .80]) * .62 / .92
    for m in bpy.data.materials:
        if not m.node_tree or m.name.startswith('paint_'): continue
        t = m.node_tree; o = next((n for n in t.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'), None)
        if not o or not o.inputs[0].links: continue
        src = o.inputs[0].links[0].from_socket; N = lambda k: t.nodes.new('ShaderNode' + k); cd, lp, a, b, c, e, mx = N('CameraData'), N('LightPath'), N('Math'), N('Math'), N('Math'), N('Emission'), N('MixShader')
        a.operation = 'MULTIPLY'; t.links.new(cd.outputs['View Distance'], a.inputs[0]); a.inputs[1].default_value = -1 / L; b.operation = 'EXPONENT'; t.links.new(a.outputs[0], b.inputs[0]); c.operation = 'MULTIPLY_ADD'; t.links.new(b.outputs[0], c.inputs[0]); c.inputs[1].default_value = -1.; c.inputs[2].default_value = 1.
        d = N('Math'); d.operation = 'MULTIPLY'; t.links.new(c.outputs[0], d.inputs[0]); t.links.new(lp.outputs['Is Camera Ray'], d.inputs[1]); e.inputs[0].default_value = (*air, 1); t.links.new(d.outputs[0], mx.inputs[0]); t.links.new(src, mx.inputs[1]); t.links.new(e.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0]); m.cycles.emission_sampling = 'NONE'
def animate(sc):
    fr = np.arange(FR[0] - 2, FR[-1] + 3); ts = SH.data_time(fr, K); cyc = lambda o, n: (setattr(o.cycles, 'use_motion_blur', bool(A.blur)), setattr(o.cycles, 'motion_steps', n))
    for car in (SH.ANT, SH.RUS):
        d = car.drv; O_ = lambda n: bpy.data.objects[f'{d}_{n}']; S = [car.at(t) for t in ts]; Rm = [SH.rot(s['yaw'], s['pitch'], s['roll']) for s in S]; P = np.array([[s['x'], s['y'], s['z']] for s in S]); quat_keys(O_('root'), fr, Rm, P)
        for o in bpy.data.collections['CAR_' + d].all_objects:
            if o.type == 'MESH': cyc(o, 1)
        for k, (x, y) in dict(FL=(1.7, .81), FR=(1.7, -.81), RL=(-1.7, .7625), RR=(-1.7, -.7625)).items():
            z = [(s['contact'][k] + SH.RW - .0045 - p[2] - (R @ [x, y, 0])[2]) for s, p, R in zip(S, P, Rm)]; up, sp = O_(k + '_up'), O_(k + '_sp'); keys(up, 'location', fr, np.c_[np.full(len(fr), x), np.full(len(fr), y), z])
            keys(up, 'rotation_euler', fr, np.c_[np.full(len(fr), np.radians(-2.6 if y > 0 else 2.6) * (-1 if k[0] == 'F' else -.5)), np.zeros(len(fr)), [s['steer'] if k[0] == 'F' else 0 for s in S]])
            sn = np.array([s['spin'] for s in S]); sn = sn - 2 * np.pi * np.floor(sn[0] / 2 / np.pi); keys(sp, 'rotation_euler', fr, np.c_[0 * sn, sn, 0 * sn])
            for c in sp.children: cyc(c, 4 if K != 8 else 3)
            h = [s['heat'] for s in S]; keys(O_(k + '_disc'), 'color', fr, np.c_[h, h, h, np.ones(len(h))])
        w = np.array([s['wing'] for s in S]); 
        for n, a in (('fw_flap1', 13), ('fw_flap2', 25), ('rw_flap1', 25), ('rw_flap2', 25)): keys(O_(n), 'rotation_euler', fr, np.c_[0 * w, -np.radians(a) * w, 0 * w])
        # tyre contact patch: squash the lowest millimetres is handled by sinking the wheel 4.5 mm
    if K == 2: bpy.data.objects['ANT_tcam'].hide_render = True
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; C = [SH.camera(K, float(t)) for t in ts]; quat_keys(cam, fr, [c['R'] for c in C], [c['pos'] for c in C]); keys(cam.data, 'lens', fr, [c['lens'] for c in C]); cam.data.sensor_width = 36
    cam.data.dof.use_dof = True; keys(cam.data, 'dof.focus_distance', fr, [c['focus'] for c in C]); cam.data.dof.aperture_fstop = C[0]['fstop']; cam.data.dof.aperture_blades = 9; cam.data.dof.aperture_rotation = .3; cam.data.clip_start = .03; cam.data.clip_end = 20000
    r = np.random.default_rng(8)
    for o in bpy.data.objects:                                           # crowd: interleaved groups that bob and lean out of phase
        if 'crowd' in o: p = r.uniform(0, 6.28, 3); f = r.uniform(.5, 1.6); tt = np.asarray(ts); keys(o, 'location', fr, np.c_[.02 * np.sin(2 * np.pi * f * .6 * tt + p[0]), .02 * np.sin(2 * np.pi * f * .5 * tt + p[1]), .022 * np.abs(np.sin(np.pi * f * tt + p[2]))])
    sc.frame_start, sc.frame_end = int(fr[0]), int(fr[-1])
def settings(sc):
    r = sc.render; r.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = A.spp; c.use_adaptive_sampling = True; c.adaptive_threshold = A.noise; c.adaptive_min_samples = 24; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'; c.denoising_quality = 'HIGH'
    c.max_bounces = 7; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 2; c.transparent_max_bounces = 10; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6; c.sample_clamp_direct = 0; c.blur_glossy = .6; c.use_light_tree = False; c.pixel_filter_type = 'BLACKMAN_HARRIS'; c.filter_width = 1.5
    r.use_motion_blur = bool(A.blur); r.motion_blur_shutter = .5; r.motion_blur_position = 'CENTER'; r.use_persistent_data = True; r.resolution_x = A.w; r.resolution_y = A.w * 9 // 16; r.threads_mode = 'FIXED' if A.th else 'AUTO'
    if A.th: r.threads = A.th
    v = sc.view_layers[0]; v.use_pass_mist = True; ms = sc.world.mist_settings; ms.start = 0; ms.depth = 12000; ms.falloff = 'LINEAR'; im = r.image_settings
    try: im.media_type = 'MULTI_LAYER_IMAGE'
    except Exception as e: print(e)
    im.file_format = 'OPEN_EXR_MULTILAYER'; im.color_depth = '16'; im.exr_codec = 'DWAA' if False else 'ZIP'; r.use_file_extension = True
if __name__ == '__main__':
    os.makedirs(A.out, exist_ok=True); todo = [f for f in FR if not os.path.exists(f'{A.out}/s{K}_{f:04d}.exr')]
    if todo:
        sc = setup()
        if A.save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A.save))
        for f in todo:
            t0 = time.time(); sc.frame_set(f); tmp = os.path.abspath(f'{A.out}/.tmp_s{K}_{f:04d}.exr'); sc.render.filepath = tmp; bpy.ops.render.render(write_still=True); os.replace(tmp, f'{A.out}/s{K}_{f:04d}.exr'); dt = time.time() - t0
            print(f'FRAME shot {K} f {f} {dt:.1f}s', flush=True); open(f'{A.out}/timing.csv', 'a').write(f'{K},{f},{A.w},{A.spp},{A.noise},{dt:.2f}\n')
