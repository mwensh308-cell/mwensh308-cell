"""Equirectangular cloud layer: R coverage, G how sunlit. Thin high cloud plus small cumulus near the horizon. Original noise, no photographs."""
import numpy as np, cv2, OpenEXR
from scipy.ndimage import map_coordinates, gaussian_filter
W, H = 6144, 3072; r = np.random.default_rng(12); base = [gaussian_filter(r.standard_normal((512, 512)), 1.0, mode='wrap') for _ in range(10)]; base = [b / b.std() for b in base]
def fbm(x, y, o=9, g=.55, k0=0):
    s, a, t = 0, 1, 0
    for i in range(o): s = s + a * map_coordinates(base[(i + k0) % 10], [y * 2 ** i + 31 * i, x * 2 ** i + 17 * i], order=1, mode='grid-wrap'); t += a * a; a *= g
    return s / np.sqrt(t)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
yy, xx = np.mgrid[0:H // 2, 0:W]; el = np.pi / 2 * (1 - (yy + .5) / (H // 2)); az = 2 * np.pi * (.5 - (xx + .5) / W)  # Blender: centre = +x... +y to the left
d = np.stack([np.cos(el) * np.cos(az + np.pi) * -1, np.cos(el) * np.sin(az + np.pi) * -1, np.sin(el)], -1); pz = 1 / np.maximum(d[..., 2] + .035, .02); X, Y = d[..., 0] * pz, d[..., 1] * pz
wx, wy = fbm(X * 1.1, Y * 1.1, 5, .5, 2), fbm(X * 1.1 + 40, Y * 1.1, 5, .5, 5); a = np.radians(25); U, V = X * np.cos(a) + Y * np.sin(a), -X * np.sin(a) + Y * np.cos(a)
ci = fbm(U * .9 + .25 * wx, V * 3.4 + .35 * wy, 9, .60); cov = fbm(X * .45 + 9, Y * .45, 4, .5, 3); cir = ss(.1, 2.8, ci + .8 * cov) * .46 * ss(.0, .25, el)
E2 = np.degrees(el); th = np.degrees(az); cu = np.zeros_like(el); lit = np.zeros_like(el)                 # cumulus: thresholded billows with flat bases, low on the sky
for k, (e0, h0, s) in enumerate(((3.2, 2.4, 9.), (5.2, 3.6, 14.), (9.0, 5.5, 24.))):
    p = fbm(th / s + 50 * k, np.zeros_like(th) + 3 * k, 4, .5, k); top = e0 + h0 * np.clip(p - .55 + .35 * fbm(th / s * 5, E2 / s * 5, 7, .58, k + 2), 0, 2.2); body = ss(-.12 * h0, .35 * h0, top - E2) * ss(e0 - .12 * h0, e0 + .10 * h0, E2 + .06 * h0 * wx); l = np.clip(.35 + .75 * (E2 - e0) / (h0 * 1.1) + .16 * fbm(th / s * 9, E2 / s * 9, 6, .6, k + 4), 0, 1); m = body * .90; lit = lit * (1 - m) + l * m; cu = cu + m * (1 - cu)
R = cir + cu * (1 - cir); G = np.where(R > 1e-3, (cir * .80 + (lit) * (1 - cir)) / np.maximum(R, 1e-3), .8); R = R * (1 - .55 * ss(6, 0, E2)); out = np.zeros((H, W, 3), np.float32); out[:H // 2, :, 0] = R; out[:H // 2, :, 1] = np.clip(G, 0, 1)
OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION}, {'RGB': out.astype(np.float16)}).write('assets/env/tex/clouds.exr'); print('clouds', R.mean())
