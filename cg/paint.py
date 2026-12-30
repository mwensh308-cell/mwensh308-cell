"""Livery and wear baking. All art here is original; text is driver code/number only."""
import numpy as np, os
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, map_coordinates
FD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets/fonts/')
def srgb(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
def text_mask(txt, font='SairaXC-800', size=400, slant=0.):
    f = ImageFont.truetype(FD + font + '.ttf', size); b = f.getbbox(txt); im = Image.new('L', (b[2] - b[0] + 8, b[3] - b[1] + 8)); ImageDraw.Draw(im).text((4 - b[0], 4 - b[1]), txt, font=f, fill=255)
    if slant: w = int(im.height * abs(slant)); im2 = Image.new('L', (im.width + w, im.height)); im2.paste(im, (0, 0)); im = im2.transform(im2.size, Image.AFFINE, (1, slant, -w if slant < 0 else 0, 0, 1, 0), Image.BICUBIC)
    return np.asarray(im, np.float32) / 255
def decal(P, mask, centre, right, up, h):
    """project mask (height h metres) onto texel positions; returns coverage 0..1"""
    r, u = np.asarray(right, float), np.asarray(up, float); d = P - np.asarray(centre, np.float32); H, W = mask.shape; w = h * W / H
    a, b = (d @ r) / w + .5, .5 - (d @ u) / h
    return map_coordinates(mask, [np.clip(b, -.01, 1.01) * (H - 1), np.clip(a, -.01, 1.01) * (W - 1)], order=1, mode='constant', cval=0) * ((a > 0) & (a < 1) & (b > 0) & (b < 1))
_rng = np.random.default_rng(5)
_nz = _rng.random((64, 256, 256)).astype(np.float32)
def vnoise(P, scale, seed=0, aniso=(1, 1, 1)):
    """trilinear-ish value noise on positions, 0..1"""
    q = P * np.asarray(aniso, np.float32) / scale + seed * 17.3
    return map_coordinates(_nz, [q[..., 2], q[..., 1], q[..., 0]], order=1, mode='grid-wrap')
def fbm(P, scale, o=4, seed=0, aniso=(1, 1, 1)):
    a, s, t = .5, 0, 0
    for i in range(o): s = s + a * vnoise(P, scale / 2 ** i, seed + i, aniso); t += a; a *= .5
    return s / t
def ss(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def line(d, w): return 1 - ss(w * .5, w * .5 + .0008, np.abs(d))

LIV = {'ANT': dict(main='#80ED99', dark='#0B2426', acc='#E9FFF0', num='12', nut='#80ED99'),
       'RUS': dict(main='#4CC9F0', dark='#101440', acc='#EAF9FF', num='63', nut='#4CC9F0')}

def livery(drv, part, P, N):
    """returns albedo (sRGB), carbon mask, dirt mask, height"""
    L = LIV[drv]; m, d, ac = srgb(L['main']), srgb(L['dark']), srgb(L['acc']); x, y, z = P[..., 0], P[..., 1], P[..., 2]; ay = np.abs(y); sh = P.shape[:2]
    dk = np.zeros(sh, np.float32); white = np.zeros(sh, np.float32); carbon = np.zeros(sh, np.float32); h = np.zeros(sh, np.float32); gap = np.zeros(sh, np.float32)
    aa = lambda q, w=.0010: ss(-w, w, q)
    side = np.sign(y)
    if drv == 'ANT':                                                     # raked blades: diagonals that lean with speed
        k = x + 1.25 * (z - .3)
        if part == 'chassis':
            dk = np.maximum(aa(.055 + .105 * ss(1.86, 1.76, x) + .16 * np.clip((1.45 - x), 0, 1.2) - ay) * aa(N[..., 2] - .25, .02), aa(.33 - .06 * x - z))
            for c, w in ((1.02, .05), (.88, .028), (.78, .014)): dk = np.maximum(dk, aa(w / 2 - np.abs(k - c)) * aa(z - .30))
        elif part == 'rear':
            dk = np.maximum(aa(-.86 - k), aa(.235 - z + .03 * x))
            for c, w in ((-.72, .07), (-.55, .040), (-.43, .022), (-.35, .010)): dk = np.maximum(dk, aa(w / 2 - np.abs(k - c)))
        elif part == 'air': dk = aa(-.62 - x + .35 * (z - .8))
        elif part == 'fin': dk = aa(-1.52 - (x + .8 * (z - .6)))
        elif part == 'rw_ep': dk = aa(z - .62 - .35 * (x + 2.3)); dk = 1 - dk
        elif part == 'fw_ep': dk = aa(.16 - z + .2 * (x - 2.3))
    else:                                                               # a low dark hull with a breaking wave edge and a dot fade
        wave = .40 + .10 * np.sin(2.1 * x + .7) - .05 * x
        if part == 'chassis':
            dk = np.maximum(aa(wave - .06 - z), aa(ay - (.065 + .10 * np.clip(2.1 - x, 0, 1)) + .0) * 0)
            dk = np.maximum(dk, aa(N[..., 2] - .55, .02) * aa(x - 1.36))
            white = aa(.010 - np.abs(ay - .036)) * aa(N[..., 2] - .3, .02) * aa(x - 1.80)
        elif part == 'rear':
            q = z - (.36 + .16 * ss(.3, -1.6, x)); dk = aa(-q)
            c = .032; gx, gz = (x / c) % 1 - .5, ((z + .5 * c * (np.floor(x / c) % 2)) / c) % 1 - .5; rr = np.hypot(gx, gz) * c
            dk = np.maximum(dk, aa(.0165 * np.clip(1 - q / .16, 0, 1) - rr) * (q < .16))
        elif part == 'air': dk = aa(.80 - z + .1 * (x + .5))
        elif part == 'fin': dk = aa(.52 - z - .25 * (x + 1.6))
        elif part == 'rw_ep': dk = aa(.56 + .08 * np.sin(9 * x) - z)
        elif part == 'fw_ep': dk = aa(x - 2.36 + .3 * (z - .15))
    col = m * (1 - dk[..., None]) + d * dk[..., None]
    num, code = text_mask(L['num'], slant=.0), text_mask(drv, 'SairaXC-700')
    def put(mask, c, r, u, hh, rgb, cond):
        nonlocal col
        a = (decal(P, mask, c, r, u, hh) * cond)[..., None]; col = col * (1 - a) + np.asarray(rgb, np.float32) * a
    if part == 'chassis':
        put(num, (1.62, 0, 0), (0, 1, 0), (-.97, 0, 0), .24, ac, N[..., 2] > .3)                                         # reads from the front camera
        for s in (1, -1): put(code, (1.12, 0, .485), (-s, 0, 0), (0, 0, 1), .072, ac if drv == 'RUS' else d, (N[..., 1] * s > .3))
        gap = np.maximum.reduce([line(x - 1.36, .0022), line(x - 2.30, .0016) * (z > .27), line(x - .92, .0014) * (z > .45)])
        for s in (1, -1): gap = np.maximum(gap, line(np.hypot(x - 1.05, y - s * .11) - .035, .0016) * (N[..., 2] > .6))
    if part == 'rear':
        for s in (1, -1):
            put(num, (-.30, 0, .43), (-s, 0, 0), (0, 0, 1), .19, ac, (N[..., 1] * s > .25) & (ay > .4))
            put(code, (-.02, 0, .395), (-s, 0, 0), (0, 0, 1), .10, ac, (N[..., 1] * s > .25) & (ay > .4))
        gap = np.maximum.reduce([line(ay - (.42 + .02 * x), .0020) * (x < .05) * (x > -1.7) * (N[..., 2] > .2), line(x + 1.62, .002), line(x + .52, .0018) * (z > .42)])
        lou = aa(.0062 - np.abs((x * 1.0 + .25 * ay) % .036 - .018)) * aa(.10 - np.abs(ay - .52 - .10 * (x + .9))) * aa(x + 1.12) * aa(-.72 - x) * (N[..., 2] > .3)  # cooling louvres
        col = col * (1 - .96 * lou[..., None]); h -= 1.0 * lou
    if part == 'fin':
        for s in (1, -1): put(num, (-1.42, 0, .715), (-s, 0, 0), (0, 0, 1), .125, ac, (N[..., 1] * s > 0))
    if part == 'rw_ep':
        for s in (1, -1): put(code, (-2.31, 0, .74), (-s, 0, 0), (0, 0, 1), .13, ac if drv == 'RUS' else d, (N[..., 1] * s > 0))
    if part == 'air': gap = line(x + .46, .0018)
    col = col * (1 - white[..., None]) + ac * white[..., None]
    if part in ('chassis', 'rear'): carbon = aa(.135 - z + .02 * np.sin(4 * x)) 
    # wear: chips on forward-facing low surfaces, oily streaks that run aft, film low down
    chips = np.zeros(sh, np.float32); front = np.clip(N[..., 0] * 1.5 + .12, 0, 1) * (1.3 if part in ('chassis', 'fw_ep') else .6)
    v = vnoise(P, .0042, 3); chips = ss(.955 - .055 * front, .965 - .055 * front, v) * (vnoise(P, .09, 9) > .45) * (front > .15)
    streak = ss(.52, .80, fbm(P, .055, 4, 21, (.09, 1, 1))) * .55 + ss(.55, .9, fbm(P, .4, 3, 31)) * .35; low = ss(.62, .10, z)
    dirt = np.clip(streak * (.30 + .75 * low) + .10 * low + .25 * ss(.75, .95, vnoise(P, .011, 5)) * low, 0, 1)
    col = col * (1 - chips[..., None]) + np.array([.10, .10, .11], np.float32) * chips[..., None]; col = col * (1 - .85 * gap[..., None])
    film = np.array([.25, .23, .21], np.float32); a = (dirt * .42)[..., None]; col = col * (1 - a) + film * a
    h = h - gap - .25 * chips
    return np.clip(col, 0, 1), np.clip(carbon, 0, 1), np.clip(dirt + chips * .5, 0, 1), np.clip(.5 + .5 * h, 0, 1)
def save(name, col, carbon, dirt, h, D):
    os.makedirs(D, exist_ok=True); Image.fromarray((col[::-1] * 255 + .5).astype(np.uint8)).save(f'{D}/{name}_col.png')
    Image.fromarray((np.stack([carbon, dirt, h], -1)[::-1] * 255 + .5).astype(np.uint8)).save(f'{D}/{name}_msk.png')

def helmet_tex(drv, D, W=2048, H=1024):
    L = LIV[drv]; m, d, ac = srgb(L['main']), srgb(L['dark']), srgb(L['acc']); az, el = np.meshgrid((np.arange(W) + .5) / W * 2 * np.pi - np.pi, ((np.arange(H) + .5) / H - .5) * np.pi)
    c = np.broadcast_to(d, (H, W, 3)).copy(); aa = lambda q: ss(-.006, .006, q)
    if drv == 'ANT': a = np.maximum.reduce([aa(.10 - np.abs(el - .75 - .35 * np.cos(az * 2)) * 1.), aa(.035 - np.abs(el - .48 - .35 * np.cos(az * 2))), aa(np.cos(3 * az + 5 * el) - .92) * (el < -.1)])
    else: a = np.maximum.reduce([aa(np.sin(az * 6 + np.sin(el * 3)) * .22 + .62 - el) * aa(el - .20), aa(.05 - np.abs(el + .35 + .1 * np.sin(az * 2)))])
    c = c * (1 - a[..., None]) + m * a[..., None]; w = aa(.018 - np.abs(el - 1.12)); c = c * (1 - w[..., None]) + ac * w[..., None]
    save('helmet_' + drv, c.astype(np.float32), np.zeros((H, W)), np.full((H, W), .12), np.full((H, W), .5), D)
def carbon_tile(D, n=512, k=8):
    """2x2 twill, k tows per tile: albedo variation + tangent normal"""
    t = (np.arange(n) + .5) / n * k; X, Y = np.meshgrid(t, t); i, j = np.floor(X).astype(int), np.floor(Y).astype(int); over = ((i + j) % 4) < 2
    fx, fy = X % 1 - .5, Y % 1 - .5; nx = np.where(over, fx * 1.1, (Y * 14 % 1 - .5) * .12 * 0 + 0); ny = np.where(over, 0, fy * 1.1)
    nx = nx + np.where(over, 0, .25 * np.sin(2 * np.pi * (X * .5 + Y * .5))); fib = np.where(over, np.sin(X * 2 * np.pi * 9), np.sin(Y * 2 * np.pi * 9)) * .06
    N = np.stack([nx + np.where(over, fib, 0), ny + np.where(over, 0, fib), np.ones_like(nx)], -1); N /= np.linalg.norm(N, axis=-1)[..., None]
    Image.fromarray(((N * .5 + .5) * 255).astype(np.uint8)).save(D + '/carbon_n.png'); a = np.where(over, .30, .22) + fib * .4; Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(D + '/carbon_c.png')
def tyre_tex(D, W=4096, H=1024, seed=1):
    """u: around, v: 0 inner bead .. 1 outer bead by arc length. R albedo, G roughness, B height"""
    r = np.random.default_rng(seed); u, v = np.meshgrid((np.arange(W) + .5) / W, (np.arange(H) + .5) / H)
    n = lambda sx, sy: gaussian_filter(r.standard_normal((H, W)), (sy, sx), mode='wrap'); k = lambda a: a / a.std()
    tread = ss(.27, .30, v) * ss(.73, .70, v); gr = k(n(40, 1.6)); fine = k(n(1.2, 1.2)); mid = k(n(14, 9)); blot = k(n(70, 40))
    alb = .034 + .006 * tread * (gr * .6 + mid * .7 + blot * .6) + .004 * fine; rough = .62 + .20 * tread + .05 * tread * mid + .03 * fine; hh = .5 + tread * (.05 * gr + .055 * fine + .05 * mid)
    pick = ss(1.9, 2.4, k(n(5, 3))) * tread; alb += .012 * pick; hh += .30 * pick                                       # rubber pick-up
    scuff = ss(.25, .29, v) * ss(.33, .30, v) + ss(.75, .71, v) * ss(.67, .70, v); alb += .035 * scuff * np.clip(.5 + .5 * mid, 0, 1)
    dust = (1 - tread) * np.clip(.5 + .4 * blot + .2 * mid, 0, 1); alb += .016 * dust
    for c in (.105, .895): hh += .10 * line((v - c), .004) + .10 * line(v - c - np.sign(.5 - c) * .012, .003)              # moulding ribs
    band = np.zeros_like(u)
    for c in (.155, .845): band = np.maximum(band, (np.abs(v - c) < .0125) * ((u * 4 % 1 > .10) & (u * 4 % 1 < .90)) * 1.) 
    for c in (.155, .845): band = np.maximum(band, (np.abs(v - c) < .0125) * ((u * 4 % 1 > .02) & (u * 4 % 1 < .045)) * 1.)
    band *= np.clip(.93 - .10 * np.abs(mid) - .06 * np.abs(fine), 0, 1)
    save_ = np.stack([np.clip(alb, 0, 1), np.clip(rough, 0, 1), np.clip(hh, 0, 1)], -1); Image.fromarray((save_[::-1] * 255).astype(np.uint8)).save(D + '/tyre_msk.png'); Image.fromarray((band[::-1] * 255).astype(np.uint8)).save(D + '/tyre_band.png')
