"""quick look at the car. usage: carview.py DRV view[,view] [samples] [w]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bl import *; import shots as SH; from mathutils import Vector
drv, views = sys.argv[1], sys.argv[2].split(','); spp = int(sys.argv[3]) if len(sys.argv) > 3 else 24; W = int(sys.argv[4]) if len(sys.argv) > 4 else 960
sc = reset(); p = os.path.abspath('assets/car/car_%s.blend' % drv)
with bpy.data.libraries.load(p) as (a, b): b.collections = ['CAR_' + drv]
sc.collection.children.link(b.collections[0]); w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; sk = nt.nodes.new('ShaderNodeTexSky')
sk.sun_elevation = np.radians(53); sk.sun_rotation = np.radians(120); sk.sun_disc = True; print(sk.sky_type); nt.links.new(sk.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = .10
V, F = box((0, 0, -.5), (400, 400, 1)); mesh('g', V, F, [flat('g', (.10, .10, .102), .8)])
for k in ('FL', 'FR', 'RL', 'RR'): bpy.data.objects[f'{drv}_{k}_disc'].color = (0, 0, 0, 1)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = .02
sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = spp; c.use_denoising = True; c.max_bounces = 6; c.caustics_reflective = c.caustics_refractive = False; sc.render.resolution_x, sc.render.resolution_y = W, W * 9 // 16; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 93
VW = dict(f34=((6.2, 3.4, 1.1), (.35, 0, .42), 50), side=((.0, 9.5, 1.0), (.05, 0, .48), 50), r34=((-6.0, 3.2, 1.5), (-.3, 0, .42), 50), top=((.8, -2.5, 9), (.1, 0, .3), 45), front=((7.5, -.6, .7), (0, 0, .5), 50), onb=((-.40, .09, 1.085), (4.6, .16, .35), 19), cock=((1.9, 1.5, 1.5), (.2, 0, .75), 45), whl=((2.6, 2.6, .6), (1.7, .8, .35), 60), low=((4.2, 1.9, .35), (1.2, .1, .4), 35))
for v in views:
    e, t, l = VW[v]; cam.location = e; cam.rotation_euler = (Vector(e) - Vector(t)).to_track_quat('Z', 'Y').to_euler(); cam.data.lens = l; sc.render.filepath = os.path.abspath(f'work/car_{drv}_{v}.jpg'); bpy.ops.render.render(write_still=True)
