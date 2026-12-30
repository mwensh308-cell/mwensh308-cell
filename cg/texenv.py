"""Bakes every circuit texture from scratch with numpy. usage: texenv.py [detail|road|verge]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
from PIL import Image; Image.MAX_IMAGE_PIXELS = None
D = 'assets/env/tex'; rng = np.random.default_rng(61)
def ss(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def nz(h, w, sy, sx, seed, wrap=True):
    """unit-variance noise with correlation lengths sy, sx in pixels; computed coarse and upsampled"""
    r = np.random.default_rng(seed); fy, fx = max(1, int(sy / 2)), max(1, int(sx / 2)); a = r.standard_normal((h // fy + 5, w // fx + 5)).astype(np.float32); a = gaussian_filter(a, (sy / fy / 1., sx / fx / 1.), mode='wrap' if wrap else 'reflect')
    if wrap: a = r.standard_normal((max(2, h // fy), max(2, w // fx))).astype(np.float32); a = gaussian_filter(a, (sy / fy, sx / fx), mode='wrap'); a = np.pad(a, 2, mode='wrap'); H, W = a.shape; M = np.float32([[1 / fx, 0, 2 + .5 / fx - .5], [0, 1 / fy, 2 + .5 / fy - .5]]); a = cv2.warpAffine(a, M, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    else: a = cv2.resize(a, (w, h), interpolation=cv2.INTER_CUBIC)
    return (a - a.mean()) / (a.std() + 1e-9)
def save(name, *ch):
    a = np.stack(ch, -1) if len(ch) > 1 else ch[0]; Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{D}/{name}.png', compress_level=2)
def stones(n, count, seed, jitter=.25):
    """periodic cellular field: d1, d2 (pixels) and per-cell randoms"""
    r = np.random.default_rng(seed); P = r.random((count, 2)) * n; Q = np.vstack([P + [i * n, j * n] for i in (-1, 0, 1) for j in (-1, 0, 1)]); keep = ((Q > -60) & (Q < n + 60)).all(1); idx = np.tile(np.arange(count), 9)[keep]; t = cKDTree(Q[keep])
    y, x = np.mgrid[0:n, 0:n]; d, j = t.query(np.c_[y.ravel(), x.ravel()], k=2, workers=4); return d[:, 0].reshape(n, n), d[:, 1].reshape(n, n), idx[j[:, 0]].reshape(n, n), r
def detail():
    n = 2048                                                             # asphalt, 1.6 m tile
    d1, d2, c, r = stones(n, 26000, 1); e1, e2, c2, r2 = stones(n, 90000, 2); m = 26000
    dome = np.sqrt(np.clip(1 - (d1 / (d2 + .01)) ** 2, 0, 1)); dome2 = np.clip(1 - (e1 / (e2 + .01)) ** 2, 0, 1); size = r.random(m)[c]; tone = r.normal(0, 1, m)[c]; warm = r.normal(0, 1, m)[c]; big = size > .42
    h = np.where(big, .45 + .55 * dome * (.6 + .4 * size), .30 + .25 * dome2); wear = nz(n, n, 90, 90, 5); fine = nz(n, n, 1.2, 1.2, 6)
    a = np.where(big, .50 + .13 * tone * dome, .34 + .05 * r2.normal(0, 1, 90000)[c2]) + .035 * wear + .03 * fine; a *= .72 + .28 * ss(.25, .6, h)
    pol = np.where(big, ss(.6, .95, dome), 0); save('asphalt', a, h, np.clip(.86 - .22 * pol + .05 * fine, 0, 1)); save('asphalt_w', .5 + .1 * warm * big, a, a)
    d1, d2, c, r = stones(n, 9000, 11); dome = np.sqrt(np.clip(1 - (d1 / (d2 + .01)) ** 2, 0, 1)); t = r.normal(0, 1, 9000)[c]; w = r.normal(0, 1, 9000)[c]                                                   # gravel, 1.2 m tile
    g = np.clip(.50 + .13 * t, .16, .95) * (.35 + .65 * ss(.1, .75, dome)) + .02 * nz(n, n, 1.5, 1.5, 12); save('gravel', g * (1 + .035 * w), g * .93, g * (.80 - .05 * w)); save('gravel_h', np.clip(dome * (.6 + .15 * t), 0, 1))
    y, x = np.mgrid[0:n, 0:n].astype(np.float32); G = np.zeros((n, n, 3), np.float32); hh = np.zeros((n, n), np.float32); r = np.random.default_rng(20)                                                     # dry grass, 2.5 m tile: thousands of painted blades over thatch
    base = np.stack([.33 + .05 * nz(n, n, 30, 30, 21), .29 + .05 * nz(n, n, 30, 30, 21), .19 + .03 * nz(n, n, 24, 24, 22)], -1) * (.72 + .12 * nz(n, n, 2, 2, 23)[..., None]); G[:] = base
    pal = np.array([[.62, .55, .34], [.55, .50, .29], [.44, .46, .22], [.33, .39, .16], [.70, .63, .43], [.40, .36, .22]], np.float32); clump = nz(n, n, 60, 60, 24)
    cv = G.copy(); hv = hh.copy()
    for k in range(52000):
        px, py = r.random(2) * n; cl = clump[int(py), int(px)]; w = [.26, .2, .14 + .12 * (cl > .3), .08 + .16 * (cl > .6), .22, .1]; w = np.array(w) / sum(w); q = pal[r.choice(6, p=w)] * r.uniform(.6, 1.08); ang = r.uniform(0, 2 * np.pi); L = r.uniform(18, 62); bend = r.normal(0, .5); pts = []
        for u in np.linspace(0, 1, 5): a_ = ang + bend * u; pts.append((px + L * u * np.cos(a_), py + L * u * np.sin(a_)))
        pts = np.array(pts); 
        for ox in ((0, -n) if pts[:, 0].max() > n else (0, n) if pts[:, 0].min() < 0 else (0,)):
            for oy in ((0, -n) if pts[:, 1].max() > n else (0, n) if pts[:, 1].min() < 0 else (0,)):
                p = ((pts + [ox, oy]) * 8).astype(np.int32); th = 1 + (r.random() < .35); cv2.polylines(cv, [p.reshape(-1, 1, 2)], False, q.tolist(), th, cv2.LINE_AA, 3); cv2.polylines(hv, [p.reshape(-1, 1, 2)], False, float(.3 + .7 * k / 52000), th, cv2.LINE_AA, 3)
    save('grass', cv[..., 0], cv[..., 1], cv[..., 2]); save('grass_h', hv)
    save('noise', *(np.clip(.5 + .22 * (nz(1024, 1024, s, s, 40 + i) * .6 + nz(1024, 1024, s / 4, s / 4, 50 + i) * .3 + nz(1024, 1024, s / 14, s / 14, 60 + i) * .2), 0, 1) for i, s in enumerate((40, 90, 24))))
    a = np.zeros((512, 512), np.float32)                                                                    # chain-link, alpha
    for i in range(-8, 17):
        for sg in (1, -1): cv2.line(a, (int(i * 64), 0), (int(i * 64 + sg * 512), 512), 1., 5, cv2.LINE_AA)
    save('fence', a)
def road():
    from track import eL, eR, KERBS
    S0, S1, NX, NY, LW = -300., 1700., 10000, 1100, 11.; lat = np.linspace(LW, -LW, NY)[:, None]; r = np.random.default_rng(7)
    sc = np.arange(S0, S1 + 1, 1.); I = np.interp(sc, [-300, -200, 0, 400, 600, 680, 740, 830, 900, 960, 1050, 1250, 1400, 1700], [.75, .5, .34, .30, .40, .85, 1., 1., .95, .85, .9, .95, .6, .5]); spread = np.interp(sc, [-300, 400, 640, 760, 900, 1000, 1250, 1400], [.95, 1.35, 1.05, .75, .75, 1.0, .85, 1.2])
    R = np.zeros((NY, len(sc)), np.float32)
    for k in range(90):
        off = gaussian_filter(r.standard_normal(len(sc) + 200), 45)[100:-100]; off = off / off.std() * spread + r.normal(0, .15)
        for tr, w in ((.79, .150), (-.79, .150)): R += np.exp(-np.abs((lat - off - tr) / w) ** 4) / 90
    R = R / R.max(0).mean() * 1.0; R = np.clip(R * 1.15, 0, 1.25) * I
    skids = [(r.uniform(585, 735), r.uniform(18, 75), r.normal(.2, 1.3), r.normal(0, .010), r.uniform(.17, .27), r.uniform(.25, .75)) for _ in range(46)] + [(r.uniform(775, 860), r.uniform(8, 26), r.normal(1.2, 1.6), r.normal(.03, .03), r.uniform(.16, .25), r.uniform(.2, .5)) for _ in range(16)] + [(r.uniform(1010, 1080), r.uniform(10, 34), r.normal(0, 1.2), r.normal(0, .015), .22, r.uniform(.2, .5)) for _ in range(14)]
    for g in range(26):                                                   # wheelspin off the grid slots
        s = -9. - 8 * g; la = 1.9 if g % 2 else -3.4; skids += [(s + .3, r.uniform(9, 26), la + q, r.normal(0, .006), .34, r.uniform(.25, .6)) for q in (.77, -.77)]
    patches = [(r.uniform(-280, 1650), r.uniform(6, 60), r.uniform(-8, 4), r.uniform(1.2, 4.2), r.uniform(-.16, .10)) for _ in range(34)]; joints = np.sort(r.uniform(S0, S1, 26)); lanes = np.array([-8.2, -4.35, -.42, 3.55, 7.6]); lt = r.normal(0, .045, 6)
    for k in range(4):
        a = S0 + 500 * k; s = a + (np.arange(NX) + .5) * .05; f = lambda A: cv2.resize(A[:, int(a - S0):int(a - S0) + 501], (NX, NY), interpolation=cv2.INTER_LINEAR); rb = f(R)
        st = nz(NY, NX, 1.3, 180, 70 + k, False); st2 = nz(NY, NX, 5, 900, 80 + k, False); mott = nz(NY, NX, 40, 30, 90 + k, False); spk = nz(NY, NX, 1.0, 1.4, 95 + k, False); rb = rb * np.clip(1 + .20 * st + .16 * st2 + .10 * mott, .3, 1.7)
        for s0, L, l0, dr, w, q in skids:
            i0, i1 = np.searchsorted(s, [s0, s0 + L]); 
            if i1 <= i0: continue
            x = (s[i0:i1] - s0) / L; c = l0 + dr * (s[i0:i1] - s0) + .06 * np.sin(x * 5 + q * 9); env = np.clip(x / .10, 0, 1) ** .6 * np.clip((1 - x) / .05, 0, 1); pu = np.clip(1 + .35 * np.sign(np.sin(x * L * 2.1)) * (q > .55), 0, 1.4); y0, y1 = np.searchsorted(-lat[:, 0], [-(c.max() + w), -(c.min() - w)]); la = lat[y0:y1]; d = np.abs(la - c) / (w / 2); rib = .75 + .25 * np.cos((la - c) / w * 2 * np.pi * 3)
            m = (1 - ss(.86, 1.06, d)) * env * pu * q * rib * np.clip(1 + .30 * st[y0:y1, i0:i1] + .25 * spk[y0:y1, i0:i1], 0, 1.6); rb[y0:y1, i0:i1] = np.maximum(rb[y0:y1, i0:i1], m + .35 * rb[y0:y1, i0:i1])
        wob = .012 * nz(1, NX, 1, 60, 99 + k, False)[0]; tone = .5 + lt[np.searchsorted(lanes, lat[:, 0])][:, None] + .035 * mott + .03 * nz(NY, NX, 160, 240, 100 + k, False) + 0 * rb; jn = np.zeros_like(rb)
        for l in lanes: jn = np.maximum(jn, (1 - ss(.012, .040, np.abs(lat - l - wob))) * np.clip(.7 + .3 * st2, 0, 1))
        for j in joints: jn = np.maximum(jn, (1 - ss(.02, .07, np.abs(s - j - .02 * nz(NY, 1, 30, 1, 5, False)))) * .8)
        for s0, L, l0, w, q in patches:
            m = ((s > s0) & (s < s0 + L))[None] & (lat > l0) & (lat < l0 + w); tone = tone + q * m; ed = np.maximum((np.abs(np.abs(s - s0 - L / 2) - L / 2) < .05)[None] & (lat > l0) & (lat < l0 + w), (np.abs(np.abs(lat - l0 - w / 2) - w / 2) < .03) & ((s > s0) & (s < s0 + L))[None]); jn = np.maximum(jn, ed * np.clip(.75 + .3 * spk, 0, 1))
        cr = nz(NY, NX, 14, 34, 120 + k, False); jn = np.maximum(jn, .0 * (1 - ss(.0, .022, np.abs(cr))) * (nz(NY, NX, 120, 200, 130 + k, False) > 1.1))                                                              # crack families
        L_, R_ = eL(s), eR(s); pt = np.zeros_like(rb); pt = np.maximum(pt, ((lat < L_) & (lat > L_ - .13))); pt = np.maximum(pt, (lat > R_) & (lat < R_ + .13)); pt = np.maximum(pt, (np.abs(s) < .45)[None] & (lat < L_) & (lat > R_))
        for g in range(26):
            s1 = -9. - 8 * g; la = 1.9 if g % 2 else -3.4; pt = np.maximum(pt, ((np.abs(s - s1) < .08)[None] & (np.abs(lat - la) < 1.35))); pt = np.maximum(pt, ((s < s1) & (s > s1 - 1.0))[None] & (np.abs(np.abs(lat - la) - 1.31) < .05))
        wear = np.clip(1.05 - .16 * np.abs(spk) - .10 * np.clip(mott, 0, 2) - .55 * rb, 0, 1); pt = pt * wear; edge = np.maximum(ss(1.6, .1, L_ - lat), ss(1.6, .1, lat - R_)) * (.55 + .25 * mott); dust = np.clip(edge * .6, 0, 1)
        save(f'road{k}', np.clip(rb / 1.5, 0, 1), np.clip(tone + .10 * dust, 0, 1), pt); save(f'roadb{k}', jn, dust, dust * 0)
def verge():
    from track import eL, eR, bL, bR
    S0, S1, r = -400., 1800., 5; NX, NY = 22000 // 2, 1600; s = S0 + (np.arange(NX) + .5) * .2; lat = np.linspace(80, -80, NY)[:, None]; L, R = eL(s), eR(s); n1, n2, n3 = nz(NY, NX, 5, 4, 1, False), nz(NY, NX, 22, 16, 2, False), nz(NY, NX, 2, 2, 3, False); w = .22 * n1 + .16 * n3
    seg = lambda a, b, f=10: ss(a - f, a + f, s) * ss(b + f, b - f, s)
    o = np.where(lat > 0, lat - L, R - lat); left = lat > 0; asp = np.zeros((NY, NX), np.float32); gr = asp.copy(); so = asp.copy()
    asp = np.maximum(asp, left * ss(.10, -.10, o - (1.1 + 22 * seg(620, 838, 26)) + .25 * w)); asp = np.maximum(asp, left * ss(.1, -.1, o - 1.0 - 4 * seg(1290, 1430) + .2 * w)); asp = np.maximum(asp, ~left * ss(.1, -.1, o - np.where(s < 600, 30, .35) + .2 * w)); asp = np.maximum(asp, ~left * ss(.10, -.10, o - .9 - 5 * seg(930, 1010) + .2 * w))
    gr = np.maximum(gr, left * ss(-.2, .2, o - 1.1 - 22 * seg(620, 838, 26) - .3 + .6 * w) * seg(690, 862, 8)); gr = np.maximum(gr, left * ss(-.2, .2, o - 3.2 + .8 * w) * ss(.2, -.2, o - 27 + 1.5 * w) * seg(970, 1290, 10)); gr = np.maximum(gr, ~left * ss(-.2, .2, o - 5 + .8 * w) * ss(.2, -.2, o - 20 + 1.5 * w) * seg(900, 985, 9))
    so = np.clip(ss(1.1, 2.1, n2 + .5 * n1) * .8 + left * ss(1.5, .2, o - 1.2 + .5 * n1) * .55 + ~left * ss(1.3, .2, o - 1.6 + .5 * n1) * .55, 0, 1); gr *= 1 - asp; save('verge', gr, asp, so)
if __name__ == '__main__':
    for f in sys.argv[1:]: globals()[f](); print(f, 'ok', flush=True)
