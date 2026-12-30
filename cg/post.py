"""Scene-linear EXR -> graded frame. Haze from depth, shimmer, lens bloom, AgX, grain. usage: post.py in.exr out.png [shot] [ev]"""
import sys, numpy as np, cv2, OpenEXR, PyOpenColorIO as OCIO
from scipy.ndimage import gaussian_filter
CFG = OCIO.Config.CreateFromFile('/home/user/venv/lib/python3.13/site-packages/bpy/5.2/datafiles/colormanagement/config.ocio')
_P = {}
def agx(rgb, look='AgX - High Contrast'):
    if look not in _P:                                                  # look in its own process space, then the view (same order as Blender)
        ps = CFG.getLook(look).getProcessSpace(); G = OCIO.GroupTransform(); G.appendTransform(OCIO.LookTransform(src='Linear Rec.709', dst=ps, looks=look, skipColorSpaceConversion=False)); v = OCIO.DisplayViewTransform(src=ps, display='sRGB', view='AgX'); v.setLooksBypass(True); G.appendTransform(v); _P[look] = CFG.getProcessor(G).getDefaultCPUProcessor()
    a = np.ascontiguousarray(rgb, np.float32); _P[look].applyRGB(a); return a
def load(f):
    p = {q.name().split('.')[-1]: list(q.channels.values())[0].pixels for q in OpenEXR.File(f).parts}
    return np.asarray(p['Combined'], np.float32)[..., :3], np.asarray(p['Mist'], np.float32) * 12000.
SET = {1: dict(ev=0.12, shim=.0), 2: dict(ev=0.12, shim=.0, barrel=.055), 3: dict(ev=0.12, shim=1., look=0), 4: dict(ev=0.12), 5: dict(ev=0.12), 6: dict(ev=0.12, shim=.45), 7: dict(ev=0.12), 8: dict(ev=0.12, shim=.10)}
def warp(im, x, y, border=cv2.BORDER_REFLECT):
    return np.expm1(np.maximum(cv2.remap(np.log1p(im.astype(np.float32)), x, y, cv2.INTER_CUBIC, borderMode=border), 0))   # log domain: no dark rings round sun glints
def grade(rgb, d, shot, frame, ev=0., grain=1.):
    S = SET[shot]; H, W = rgb.shape[:2]; px = W / 2560; rgb = np.clip(rgb, 0, 400)
    if S.get('shim'):                                                   # refractive heat haze: grows with path length, boils upwards
        r = np.random.default_rng(77); a = S['shim'] * px; dx = np.zeros((H, W), np.float32); dy = dx.copy()
        for k, (sy, sx, am, sp) in enumerate(((34, 90, 1.0, 7.), (13, 34, .75, 13.), (5, 13, .55, 21.))):
            for b, D in ((0, dx), (1, dy)): n = r.standard_normal((int(H / px / sy) + 90, int(W / px / sx) + 8)).astype(np.float32); n = gaussian_filter(n, 1.); n /= n.std(); v = frame * sp / sy; M = np.float32([[1 / (sx * px), 0, 3], [0, 1 / (sy * px), (v % 60) + 3]]); D += am * cv2.warpAffine(n, M, (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
        amp = np.clip(cv2.GaussianBlur(np.where(d > 11900, 900, d).astype(np.float32), (0, 0), 6 * px) / 420, 0, 1.6) ** 1.4 * a; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); rgb = warp(rgb, xx + .7 * dx * amp, yy + 1.1 * dy * amp); sf = cv2.GaussianBlur(rgb, (0, 0), 1.9 * a); w_ = np.clip(amp / 1.4, 0, 1)[..., None]; rgb = rgb * (1 - w_) + sf * w_
    rgb = rgb * np.array([1.015, 1., .985]) * 2 ** (S['ev'] + ev); hi = np.clip(rgb - 1.6, 0, 30); bl = sum(w * cv2.GaussianBlur(hi.astype(np.float32), (0, 0), s * px) for s, w in ((3, .10), (12, .045), (48, .020))); rgb = rgb + bl + .010 * cv2.GaussianBlur(rgb.astype(np.float32), (0, 0), 90 * px)      # veiling glare and bloom
    if S.get('barrel'):                                                 # small action camera behind the helmet: mild barrel distortion
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); u, v = (xx - W / 2) / (W / 2), (yy - H / 2) / (W / 2); q = u * u + v * v; k = S['barrel']; m = (1 + k * q) / (1 + k * 1.316); rgb = warp(rgb, u * m * W / 2 + W / 2, v * m * W / 2 + H / 2)
        r = np.random.default_rng(31); sp = np.zeros((H, W), np.float32)                                   # specks of rubber and flies on the lens cover, fixed for the whole shot
        for _ in range(34): cv2.circle(sp, (int(r.uniform(0, W)), int(r.uniform(0, H))), max(1, int(r.gamma(2, 2.6) * px)), float(r.uniform(.25, 1)), -1, cv2.LINE_AA)
        sp = cv2.GaussianBlur(sp, (0, 0), 3.4 * px); rgb = rgb * (1 - .30 * np.clip(sp, 0, 1))[..., None]
    y, x = np.mgrid[0:H, 0:W]; r2 = ((x - W / 2) ** 2 + (y - H / 2) ** 2) / (W / 2) ** 2; rgb = rgb * (1 - .20 * r2 ** 1.3)[..., None]
    if px >= .3: s = 1 + .00022; cx, cy = W / 2, H / 2; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); rgb = rgb.astype(np.float32); rgb[..., 0] = cv2.remap(rgb[..., 0], (xx - cx) / s + cx, (yy - cy) / s + cy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); rgb[..., 2] = cv2.remap(rgb[..., 2], (xx - cx) * s + cx, (yy - cy) * s + cy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    o = agx(rgb); g = np.random.default_rng(1000 + frame).standard_normal((H, W, 3)).astype(np.float32); g = cv2.GaussianBlur(g, (0, 0), .55 * max(px, .5)); g = g / g.std(); g = .75 * g.mean(-1, keepdims=True) * 1.6 + .35 * g; lum = o.mean(-1, keepdims=True); o = o + grain * g * .0082 * (.35 + 1.3 * np.sqrt(np.clip(lum * (1 - lum), 0, 1)))
    return np.clip(o, 0, 1)
if __name__ == '__main__':
    import re; f = sys.argv[1]; m = re.search(r's(\d)_(\d{4})', f); rgb, d = load(f); o = grade(rgb, d, int(m[1]), int(m[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 0.); cv2.imwrite(sys.argv[2], (o[..., ::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 95]); print(sys.argv[2], 'mean', o.mean().round(3))
