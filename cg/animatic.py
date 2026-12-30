"""540p animatic of all 960 frames: block preview + tags + gap + placeholder graphics. Silent. usage: animatic.py frames|video"""
import sys, os, json, numpy as np, subprocess; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shots as SH; from PIL import Image, ImageDraw, ImageFont
from multiprocessing import Pool
W, H = 960, 540; F = lambda n, s: ImageFont.truetype(f'assets/fonts/{n}.ttf', s); BG = (11, 10, 31); RAMP = np.array([[74, 12, 107], [207, 68, 70], [251, 155, 6], [247, 243, 161]], float); COL = {'ANT': (128, 237, 153), 'RUS': (76, 201, 240)}; WHITE = (236, 236, 244); DIM = (150, 148, 176)
ramp = lambda u: tuple(int(x) for x in [np.interp(u, [0, .33, .67, 1], RAMP[:, i]) for i in range(3)])
ease = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))
DISC = 'CG reconstruction from public timing data. Not broadcast footage. Unofficial.'
tel = json.load(open('tel/ANT_61.json'))['tel']; SPD = np.array(tel['speed'], float); DST = np.array(tel['distance'], float) if 'distance' in tel else np.linspace(0, 1, len(SPD)); DST = DST / DST.max()
def project(c, p):
    q = c['R'].T @ (np.asarray(p) - c['pos']); 
    return None if q[2] > -.3 else (W / 2 + q[0] / -q[2] * c['lens'] / 36 * W, H / 2 - q[1] / -q[2] * c['lens'] / 36 * W)
def alpha(im, fn):
    o = Image.new('RGBA', im.size); fn(ImageDraw.Draw(o)); return Image.alpha_composite(im.convert('RGBA'), o).convert('RGB')
def cg(f):
    im = Image.open(f'work/prev/f{f:04d}.jpg').convert('RGB'); K = SH.shot_of(f); t = float(SH.data_time(f, K)); c = SH.camera(K, t); g = float(np.interp(t, SH.T, SH.GAP))
    def d(D):
        pts = {k: project(c, SH.car_point(o, t, [-.6, 0, 1.25])) for k, o in (('ANT', SH.ANT), ('RUS', SH.RUS))}
        if K == 2: pts['ANT'] = None
        for k, p in pts.items():
            if not p or not (10 < p[0] < W - 10 and 30 < p[1] < H): continue
            x, y = p; up = 30 + (14 if k == 'RUS' and pts.get('ANT') and abs(pts['ANT'][0] - x) < 60 else 0); y1 = max(y - up, 24); D.line([x, y - 4, x, y1 + 9], fill=COL[k] + (255,), width=1); D.rectangle([x - 19, y1 - 9, x + 19, y1 + 9], fill=BG + (225,)); D.rectangle([x - 19, y1 - 9, x - 16, y1 + 9], fill=COL[k] + (255,)); D.text((x + 1.5, y1), k, font=F('SairaXC-700', 17), fill=WHITE + (255,), anchor='mm')
        D.rectangle([36, H - 66, 172, H - 30], fill=BG + (215,)); D.text((46, H - 48), 'GAP', font=F('SairaXC-500', 17), fill=DIM + (255,), anchor='lm'); D.text((162, H - 48), f'{abs(g):4.1f} m', font=F('JBMono-700', 19), fill=(ramp(1 - min(abs(g), 30) / 30 * .7) if g < 0 else COL['ANT']) + (255,), anchor='rm')
        if K == 8: D.text((W - 36, H - 48), 'ONE THIRD SPEED', font=F('SairaXC-500', 17), fill=WHITE + (255,), anchor='rm')
    return alpha(im, d)
def opening(f):
    im = Image.new('RGB', (W, H), BG); D = ImageDraw.Draw(im); u = ease(f / 58); m = ease((f - 58) / 20); n = 700; x = np.linspace(0, 1, n); v = np.interp(x, DST, SPD); y0 = 370 - (v - 60) / 290 * 210; y = y0 * (1 - m) + (270 + 78) * m; X = 60 + x * (W - 120); X = X * (1 - m) + (330 + x * 300) * m; k = int(u * (n - 1))
    for i in range(k): D.line([X[i], y[i], X[i + 1], y[i + 1]], fill=ramp((v[i] - 60) / 290), width=3)
    if m < .5 and k > 2: D.text((X[k] + (8 if X[k] < 850 else -60), y[k] - 16), f'{v[k]:.0f}', font=F('JBMono-500', 15), fill=WHITE)
    if m > 0: im = alpha(im, lambda D: D.text((W / 2, 262), 'LAP 61', font=F('SairaXC-800', 150), fill=(247, 243, 161, int(255 * m)), anchor='mm')); D = ImageDraw.Draw(im)
    D.text((W / 2, H - 40), DISC, font=F('JBMono-500', 13), fill=DIM, anchor='mm'); return im
def closing(f):
    im = Image.new('RGB', (W, H), BG); D = ImageDraw.Draw(im); q = f - 840; u = ease(q / 58); t0, t1 = 8236., 8247.; tt = np.linspace(t0, t1, 500); g = -np.interp(tt, SH.T, SH.GAP); X = 90 + (tt - t0) / (t1 - t0) * 780; Y = lambda a: 410 - a / 32 * 290
    if q < 82:
        for a in (0, 10, 20, 30): D.line([90, Y(a), 870, Y(a)], fill=(42, 38, 74), width=1); D.text((78, Y(a)), f'{a}', font=F('JBMono-500', 13), fill=DIM, anchor='rm')
        k = int(u * 498)
        for i in range(k): D.line([X[i], Y(g[i]), X[i + 1], Y(g[i + 1])], fill=ramp(1 - np.clip(g[i], 0, 30) / 30 * .85), width=4)
        D.text((90, 72), 'GAP TO RUSSELL', font=F('SairaXC-700', 34), fill=WHITE, anchor='lm'); D.text((870, 72), f'{max(g[k], 0):4.1f} m', font=F('JBMono-700', 34), fill=(247, 243, 161), anchor='rm')
    else:
        m = ease((q - 82) / 10); im = alpha(im, lambda D: (D.text((W / 2, 235), 'LAP 61', font=F('SairaXC-800', 110), fill=(247, 243, 161, int(255 * m)), anchor='mm'), D.text((W / 2, 322), 'Barcelona-Catalunya, 2026', font=F('SairaXC-500', 30), fill=WHITE + (int(255 * m),), anchor='mm'), D.text((W / 2, H - 40), DISC, font=F('JBMono-500', 13), fill=DIM + (int(255 * m),), anchor='mm')))
    return im
def one(f):
    o = f'work/anim/f{f:04d}.jpg'; (opening(f) if f < 96 else cg(f) if f < 840 else closing(f)).save(o, quality=93); return f
if __name__ == '__main__':
    os.makedirs('work/anim', exist_ok=True); os.makedirs('out', exist_ok=True)
    with Pool(4) as p: print(len(list(p.imap_unordered(one, range(960), 16))))
    subprocess.run('ffmpeg -y -v error -framerate 24 -i work/anim/f%04d.jpg -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p -movflags +faststart out/lap61-animatic-540p.mp4'.split(), check=True)
