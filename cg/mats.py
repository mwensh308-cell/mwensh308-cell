"""Shader builders. A tiny node DSL keeps them readable."""
import bpy, os
TEX = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets/car/tex')
class G:
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.t.nodes.new('ShaderNodeOutputMaterial')
    def n(s, kind, inp=None, **props):
        k = s.t.nodes.new('ShaderNode' + kind)
        for a, b in props.items(): setattr(k, a, b)
        for a, b in (inp or {}).items(): s.set(k.inputs[a], b)
        return k
    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif isinstance(v, bpy.types.Node): s.t.links.new(v.outputs[0], sock)
        else:
            if hasattr(sock.default_value, '__len__') and not hasattr(v, '__len__'): v = [v] * len(sock.default_value)
            if hasattr(v, '__len__') and len(sock.default_value) == 4 and len(v) == 3: v = (*v, 1)
            sock.default_value = v
    def math(s, op, a, b=0., c=None, clamp=False):
        k = s.t.nodes.new('ShaderNodeMath'); k.operation = op; k.use_clamp = clamp; s.set(k.inputs[0], a); s.set(k.inputs[1], b)
        if c is not None: s.set(k.inputs[2], c)
        return k.outputs[0]
    def mix(s, f, a, b, mode='MIX'):
        k = s.t.nodes.new('ShaderNodeMix'); k.data_type = 'RGBA'; k.blend_type = mode; k.clamp_factor = True
        s.set(k.inputs[0], f); s.set(k.inputs[6], a); s.set(k.inputs[7], b); return k.outputs[2]
    def lerp(s, f, a, b):
        k = s.t.nodes.new('ShaderNodeMix'); s.set(k.inputs[0], f); s.set(k.inputs[2], a); s.set(k.inputs[3], b); return k.outputs[0]
    def ramp(s, f, lo, hi, a=0., b=1.):
        return s.n('MapRange', {'Value': f, 'From Min': lo, 'From Max': hi, 'To Min': a, 'To Max': b}, interpolation_type='SMOOTHSTEP').outputs[0]
    def img(s, path, vec=None, data=False, interp='Linear', ext='REPEAT'):
        im = bpy.data.images.load(os.path.abspath(path), check_existing=True)
        if data: im.colorspace_settings.name = 'Non-Color'
        k = s.t.nodes.new('ShaderNodeTexImage'); k.image = im; k.interpolation = interp; k.extension = ext
        if vec is not None: s.set(k.inputs[0], vec)
        return k
    def uv(s, name='UVMap', scale=None):
        k = s.n('UVMap', uv_map=name).outputs[0]
        return k if scale is None else s.n('Mapping', {'Vector': k, 'Scale': scale}).outputs[0]
    def noise(s, vec, scale, detail=3, rough=.5, dist=0): return s.n('TexNoise', {'Vector': vec, 'Scale': scale, 'Detail': detail, 'Roughness': rough, 'Distortion': dist}).outputs[0]
    def bump(s, h, dist, strength=1., normal=None):
        k = s.n('Bump', {'Height': h, 'Distance': dist, 'Strength': strength})
        if normal is not None: s.set(k.inputs['Normal'], normal)
        return k.outputs[0]
    def bsdf(s, **kw):
        k = s.n('BsdfPrincipled'); 
        for a, b in kw.items(): s.set(k.inputs[a.replace('_', ' ')], b)
        s.t.links.new(k.outputs[0], s.out.inputs[0]); return k

def carbon_nodes(g, uvsock, tile=.012):
    v = g.n('Mapping', {'Vector': uvsock, 'Scale': (1 / tile, 1 / tile, 1)}).outputs[0]
    c = g.img(TEX + '/carbon_c.png', v, True).outputs[0]; n = g.n('NormalMap', {'Color': g.img(TEX + '/carbon_n.png', v, True).outputs[0], 'Strength': .45}).outputs[0]
    return g.mix(1., (.075, .075, .08), c, 'MULTIPLY'), n
def carbon(name='carbon', gloss=1., rough=.32, tint=None, dirt=.35):
    g = G(name); obj = g.n('TexCoord').outputs['Object']; c, n = carbon_nodes(g, g.uv())
    d = g.math('MULTIPLY', g.ramp(g.noise(obj, 9, 4, .6), .45, .75), dirt); c = g.mix(g.math('MULTIPLY', d, .5), c, (.16, .145, .13))
    if tint: c = tint
    g.bsdf(Base_Color=c, Roughness=rough, Normal=n if not tint else (0, 0, 0), Coat_Weight=gloss, Coat_Roughness=g.lerp(d, .06, .38), Coat_IOR=1.5, Specular_IOR_Level=.6)
    if tint: g.m.node_tree.nodes['Principled BSDF'].inputs['Normal'].is_linked
    return g.m
def paint(name, tex, flake=.10):
    g = G(name); uv = g.uv(); geo = g.n('TexCoord').outputs['Object']; col = g.img(f'{TEX}/{tex}_col.png', uv, ext='EXTEND').outputs[0]; mk = g.n('SeparateColor', {0: g.img(f'{TEX}/{tex}_msk.png', uv, True, ext='EXTEND').outputs[0]})
    cb, dirt, h = mk.outputs[0], mk.outputs[1], mk.outputs[2]; b = g.bump(h, .0016, .9)
    fl = g.n('TexVoronoi', {'Vector': geo, 'Scale': 2400}); fn = g.n('NormalMap', {'Color': g.mix(flake, (.5, .5, 1), fl.outputs[1]), 'Strength': 1.}, space='TANGENT').outputs[0]
    cc = g.mix(g.math('GREATER_THAN', cb, .5), col, (.014, .014, .015))
    peel = g.bump(g.noise(geo, 260, 1), .00012, .35, b)
    g.bsdf(Base_Color=cc, Metallic=g.math('MULTIPLY', g.math('SUBTRACT', 1., cb), .16), Roughness=g.lerp(dirt, .36, .62), Normal=fn, Specular_IOR_Level=.5,
           Coat_Weight=g.lerp(dirt, 1., .55), Coat_Roughness=g.lerp(dirt, .025, .42), Coat_IOR=1.52, Coat_Normal=peel)
    return g.m
def plain(name, rgb, rough=.5, metal=0., coat=0., coat_r=.05, **kw):
    g = G(name); g.bsdf(Base_Color=rgb, Roughness=rough, Metallic=metal, Coat_Weight=coat, Coat_Roughness=coat_r, **kw); return g.m
def worn(name, rgb, two=None, amt=.30):
    """painted carbon with grime, wind-blown streaks and stone chips; two = (axis limit, colour) switches to a second tone inboard"""
    g = G(name); P = g.n('TexCoord').outputs['Object']; n = g.noise(P, 9, 6, .62); f = g.noise(g.n('Mapping', {'Vector': P, 'Scale': (6, 70, 70)}).outputs[0], 1., 4, .6); d = g.math('MULTIPLY_ADD', g.ramp(n, .42, .74), .45, g.math('MULTIPLY', g.ramp(f, .50, .80), .30)); v = g.n('TexVoronoi', {'Vector': P, 'Scale': 95}); ch = g.math('MULTIPLY', g.math('LESS_THAN', v.outputs[0], .10), g.math('GREATER_THAN', g.n('SeparateColor', {0: v.outputs[1]}).outputs[0], .80))
    c = rgb
    if two: y = g.math('ABSOLUTE', g.n('SeparateXYZ', {0: P}).outputs[1]); c = g.mix(g.math('GREATER_THAN', y, two[0]), two[1], rgb); c = g.mix(g.math('LESS_THAN', g.math('ABSOLUTE', g.math('SUBTRACT', y, two[0] - .018)), .0055), c, two[2])
    if two: amt = g.lerp(g.math('GREATER_THAN', y, two[0]), .07, amt)
    c = g.mix(g.math('MULTIPLY', d, amt), c, (.17, .15, .125)); c = g.mix(ch, c, (.05, .05, .05)); g.bsdf(Base_Color=c, Metallic=.12, Roughness=g.lerp(d, .34, .6), Coat_Weight=g.lerp(d, 1., .45), Coat_Roughness=g.lerp(d, .03, .4), Coat_IOR=1.5); return g.m
def tyre():
    g = G('tyre'); uv = g.uv(); k = g.n('SeparateColor', {0: g.img(TEX + '/tyre_msk.png', uv, True).outputs[0]}); band = g.img(TEX + '/tyre_band.png', uv, True).outputs[0]
    c = g.mix(band, g.n('CombineColor', {0: k.outputs[0], 1: g.math('MULTIPLY', k.outputs[0], 1.0), 2: g.math('MULTIPLY', k.outputs[0], 1.02)}), (.52, .51, .49))
    c = g.mix(1., c, (.62, .62, .62), 'MULTIPLY'); g.bsdf(Base_Color=c, Roughness=k.outputs[1], Specular_IOR_Level=.38, Normal=g.bump(k.outputs[2], .0022, .8)); return g.m
def disc():
    """carbon brake disc; object colour red channel drives heat 0..1"""
    g = G('disc'); heat = g.n('SeparateColor', {0: g.n('ObjectInfo').outputs['Color']}).outputs[0]; uv = g.uv(); v = g.n('SeparateXYZ', {0: uv}); r = v.outputs[1]
    edge = g.ramp(g.noise(g.n('TexCoord').outputs['Object'], 40, 3), .3, .7, .72, 1.08); h = g.math('MULTIPLY', heat, edge); T = g.math('MULTIPLY_ADD', h, 640, 720)
    e = g.math('MULTIPLY', g.math('POWER', h, 3.), 3.6)
    g.bsdf(Base_Color=(.035, .034, .033), Roughness=.42, Metallic=.2, Emission_Color=g.n('Blackbody', {0: T}).outputs[0], Emission_Strength=e); return g.m
def glass_dark(name='visor', tint=(.02, .022, .03)):
    g = G(name); g.bsdf(Base_Color=tint, Roughness=.08, Metallic=.65, Coat_Weight=1., Coat_Roughness=.012, Specular_IOR_Level=.8); return g.m
