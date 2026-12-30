"""Film timeline, car states and cameras. Pure numpy; preview and final render both read from here."""
from track import *
from duel import duel
import json

FPS = 24
WB, TRK_F, TRK_R, RW = 3.40, 1.62, 1.525, .355                        # wheelbase, wheel-centre tracks, wheel radius
SHOTS = {1: (96, 180), 2: (180, 252), 3: (252, 336), 4: (336, 420), 5: (420, 516), 6: (516, 624), 7: (624, 720), 8: (720, 840)}
def shot_of(f):
    for k, (a, b) in SHOTS.items():
        if a <= f < b: return k
def data_time(f, shot=None):
    f = np.asarray(f, float); shot = shot or shot_of(int(np.atleast_1d(f)[0]))
    return 8246 + (f - 720) / 72 if shot == 8 else 8236 + (f - 96) / 24

T = np.arange(8234, 8264, 1 / 72)
_A, _R, GAP = duel(T)
def noise(t, seed, f0=.3, f1=5., n=14, p=1.):
    """band-limited smooth noise, unit-ish amplitude, 1/f^p"""
    r = np.random.default_rng(seed); f = np.geomspace(f0, f1, n) * r.uniform(.9, 1.1, n); a = f ** -p; a /= np.sqrt((a ** 2).sum() / 2)
    return (a * np.sin(2 * np.pi * f * np.asarray(t)[..., None] + r.uniform(0, 2 * np.pi, n))).sum(-1)

class Car:
    def __init__(s, drv, d, seed):
        s.drv = drv; s.xy = d['xy'] - O[:2]; s.v = gaussian_filter1d(d['v'], 4); s.prog = d['s']
        s.sl = s.prog - 60 * LEN if s.prog[0] > 59.5 * LEN else s.prog % LEN       # s along lap 61, negative before the line
        s.yaw = gaussian_filter1d(d['yaw'], 7); s.lane = d['lane']
        tel = {k: [] for k in ('time', 'rpm', 'gear', 'throttle', 'brake')}
        from race_world import LST
        for l in (60, 61):
            k = json.load(open(f'tel/{drv}_{l}.json'))['tel']
            tel['time'] += list(np.array(k['time']) + LST[drv, l])
            for q in ('rpm', 'gear', 'throttle', 'brake'): tel[q] += [float(x) for x in k[q]]
        o = np.argsort(tel['time'], kind='stable'); s.tel = {k: np.array(v)[o] for k, v in tel.items()}
        g = lambda q, sig: gaussian_filter1d(np.interp(T, s.tel['time'], s.tel[q]), sig)
        s.thr, s.brk = np.clip(g('throttle', 4) / 100, 0, 1), np.clip(g('brake', 5) / max(1, s.tel['brake'].max()), 0, 1)
        ax = gaussian_filter1d(np.gradient(s.v, T), 6); s.kap = gaussian_filter1d(np.gradient(s.yaw, T) / np.maximum(s.v, 5), 8)
        ay = s.v ** 2 * s.kap
        aero = (s.v / 95) ** 2
        vib = lambda q, a: a * noise(T, seed + q, 3, 18, 16, .6) * np.clip(s.v / 60, .2, 1.3)
        s.heave = -.014 * aero + vib(1, .0016)
        s.pitch = np.radians(np.clip(-ax / 9.81, -2, 5.5) * .085) + vib(2, .0007)      # + = nose down
        s.roll = np.radians(np.clip(ay / 9.81, -5, 5) * .16) + vib(3, .0007)            # + = leans right (left-hand corner)
        s.steer = np.arctan(WB * s.kap) * 1.35 + np.radians(.25) * noise(T, seed + 4, .8, 6, 10, .8)
        s.spin = np.cumsum(s.v) / 72 / RW
        op = ((s.sl > -205) & (s.sl < 735) & (s.brk < .08) & (s.thr > .5)).astype(float)
        k = np.exp(-np.arange(0, 60) / 9.); k /= k.sum(); s.wing = np.convolve(np.r_[np.full(59, op[0]), op], k, 'valid')
        h = np.zeros(len(T))
        for i in range(1, len(T)):
            h[i] = h[i - 1] + (s.brk[i] * (s.v[i] / 90) ** 2 * 1.9 - h[i - 1] * (.45 + .4 * s.v[i] / 90)) / 72
        s.heat = 1 - np.exp(-1.15 * h)
        s.az = s._ground()
    def _ground(s):
        """road plane under the car: z, slope pitch, slope roll, and the four contact heights including kerbs"""
        c, n = np.c_[np.cos(s.yaw), np.sin(s.yaw)], np.c_[-np.sin(s.yaw), np.cos(s.yaw)]
        W = {}
        for k, (x, y) in {'FL': (WB / 2, TRK_F / 2), 'FR': (WB / 2, -TRK_F / 2), 'RL': (-WB / 2, TRK_R / 2), 'RR': (-WB / 2, -TRK_R / 2)}.items():
            q = s.xy + c * x + n * y; st, lt = to_track(q); W[k] = (height(st, lt, False), kerb_h(st, lt))
        s.contact = {k: a + b for k, (a, b) in W.items()}; f = {k: a + .35 * gaussian_filter1d(b, 3) for k, (a, b) in W.items()}
        zf, zr = (f['FL'] + f['FR']) / 2, (f['RL'] + f['RR']) / 2; zl, zz = (f['FL'] + f['RL']) / 2, (f['FR'] + f['RR']) / 2
        s.z = gaussian_filter1d((zf + zr) / 2, 2); s.gp = gaussian_filter1d(np.arctan((zr - zf) / WB), 3); s.gr = gaussian_filter1d(np.arctan((zl - zz) / 1.57), 3)
        return s.z
    def at(s, t):
        """interpolated state dict at data time(s) t; pitch + = nose down, roll + = right side down"""
        i = lambda a: np.interp(t, T, a)
        return dict(x=i(s.xy[:, 0]), y=i(s.xy[:, 1]), z=i(s.z) + i(s.heave), yaw=i(s.yaw), pitch=i(s.gp) + i(s.pitch), roll=i(s.gr) + i(s.roll),
                    steer=i(s.steer), spin=i(s.spin), wing=i(s.wing), heat=i(s.heat), v=i(s.v), s=i(s.sl), lane=i(s.lane), brk=i(s.brk), thr=i(s.thr),
                    contact={k: i(v) for k, v in s.contact.items()})
ANT, RUS = Car('ANT', _A, 100), Car('RUS', _R, 200)

def rot(yaw, pitch, roll):
    """car->world 3x3 (x forward, y left, z up)"""
    cy, sy, cp, sp, cr, sr = np.cos(yaw), np.sin(yaw), np.cos(pitch), np.sin(pitch), np.cos(roll), np.sin(roll)
    return np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]]) @ np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]]) @ np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
def car_point(car, t, p):
    q = car.at(t); return np.array([q['x'], q['y'], q['z']]) + rot(q['yaw'], q['pitch'], q['roll']) @ np.asarray(p, float)

def look(pos, target, roll=0., dyaw=0., dpitch=0.):
    """camera rotation matrix (columns right, up, back)"""
    d = np.asarray(target, float) - pos; az = np.arctan2(d[1], d[0]) + dyaw; el = np.arctan2(d[2], np.hypot(d[0], d[1])) + dpitch
    f = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)]); r = np.cross(f, [0, 0, 1.]); r /= np.linalg.norm(r); u = np.cross(r, f)
    c, s = np.cos(roll), np.sin(roll); r, u = c * r + s * u, c * u - s * r
    return np.stack([r, u, -f], 1)

def _u(t, shot):
    a, b = SHOTS[shot]; ta, tb = data_time(a, shot), data_time(b, shot); return (t - ta) / (tb - ta)
def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def lerp(a, b, x): return a + (b - a) * x
def N(t, seed, amp, f0=.3, f1=5., p=1.): return amp * float(noise(np.float64(t), seed, f0, f1, 14, p))

def camera(shot, t):
    """returns dict(pos, R, lens, focus, fstop). t is data time."""
    u = float(_u(t, shot)); a, r = ANT.at(t), RUS.at(t)
    A, Rr = np.array([a['x'], a['y'], a['z'] + .5]), np.array([r['x'], r['y'], r['z'] + .5])
    if shot == 1:                                                    # chase drone
        s = a['s'] - lerp(7.4, 8.8, smooth(u)) + N(t, 1, .16, .2, 1.5); lat = lerp(1.9, 1.55, smooth(u)) + N(t, 2, .10, .2, 1.8)
        pos = world(s, lat, lerp(1.55, 1.15, smooth(u)) + N(t, 3, .035, .3, 3), False)
        tg = world(a['s'] + 13, .25 + N(t - .1, 4, .12, .3, 2), .62, False)
        R = look(pos, tg, N(t, 5, .010, .3, 2.5), N(t, 6, .0016, 2, 11, .5), N(t, 7, .0016, 2, 11, .5))
        return dict(pos=pos, R=R, lens=26, focus=np.linalg.norm(A - pos), fstop=5.6)
    if shot == 2:                                                    # onboard, on the roll-hoop fairing, slightly offset
        M = rot(a['yaw'], a['pitch'], a['roll']); k = np.clip(a['v'] / 90, .3, 1)
        pos = car_point(ANT, t, [-.345 + N(t, 11, .0010, 6, 26, .3) * k, .085, 1.150 + N(t, 12, .0016, 6, 26, .3) * k])
        f = M @ np.array([np.cos(np.radians(9.4)), .013, -np.sin(np.radians(9.4))])
        R = look(pos, pos + f, a['roll'] * -1 + N(t, 13, .0014, 5, 24, .4), N(t, 14, .0011, 5, 24, .4), N(t, 15, .0015, 5, 24, .4))
        return dict(pos=pos, R=R, lens=17.5, focus=5.5, fstop=8)
    if shot == 3:                                                    # 400 mm from beyond Turn 1
        base, tan, nor = frame(690.); pos = np.r_[base + tan * 184 + nor * 6.5, 0]; pos[2] = float(terrain_z(pos[:2])[0]) + 4.6
        lag = .05; aa, rr = ANT.at(t - lag), RUS.at(t - lag)
        m = np.array([.5 * (aa['x'] + rr['x']), .5 * (aa['y'] + rr['y']), .5 * (aa['z'] + rr['z']) + 1.9])
        R = look(pos, m, N(t, 21, .0006), N(t, 22, .00085, .35, 5, .9), N(t, 23, .00065, .35, 6, .9))
        d = np.linalg.norm(Rr - pos); hunt = 1 + .035 * np.exp(-((u - .10) / .07) ** 2) * np.sin(u * 60) + N(t, 24, .004, .5, 2)
        return dict(pos=pos, R=R, lens=400, focus=d * hunt, fstop=2.8)
    if shot == 4:                                                    # inside kerb, Turn 1
        pos = world(812., float(eR(812.)) - 2.15, .30, False)
        lag = .045; aa, rr = ANT.at(t - lag), RUS.at(t - lag); w = smooth((u - .45) / .4)
        m = lerp(np.array([aa['x'], aa['y'], aa['z'] + .55]), np.array([rr['x'], rr['y'], rr['z'] + .55]), .35 * w + .12)
        near = np.exp(-(min(np.linalg.norm(A - pos), np.linalg.norm(Rr - pos)) / 7.) ** 2)
        R = look(pos, m, N(t, 31, .004) + N(t, 32, .012, 5, 14, .3) * near, N(t, 33, .0030, .5, 5) + N(t, 34, .010, 6, 16, .3) * near, N(t, 35, .0026, .5, 5) + N(t, 36, .012, 6, 16, .3) * near + .035)
        return dict(pos=pos, R=R, lens=32, focus=max(1.8, np.linalg.norm(A - pos)), fstop=4)
    if shot == 5:                                                    # helicopter
        p0, tn, nr = frame(955.); c = p0 - nr * 78 + tn * lerp(-34, 26, u)
        pos = np.r_[c, 72 + ip(ZR, 955.) + N(t, 41, .5, .1, .6)]
        aa, rr = ANT.at(t - .10), RUS.at(t - .10); m = np.array([.5 * (aa['x'] + rr['x']), .5 * (aa['y'] + rr['y']), aa['z']])
        R = look(pos, m, .02 + N(t, 42, .006, .15, 1), N(t, 43, .0040, .2, 1.6), N(t, 44, .0030, .2, 1.6))
        return dict(pos=pos, R=R, lens=lerp(66, 90, smooth(u)), focus=np.linalg.norm(m - pos), fstop=5.6)
    if shot == 6:                                                    # long-lens pan, outside of Turn 3
        pos = world(1196., float(bL(1196.)) + 5., 0, False); pos[2] = float(terrain_z(pos[:2])[0]) + 3.4
        lag = .06; aa, rr = ANT.at(t - lag), RUS.at(t - lag); m = np.array([.42 * aa['x'] + .58 * rr['x'], .42 * aa['y'] + .58 * rr['y'], .5 * (aa['z'] + rr['z']) + .55])
        d = np.linalg.norm(m - pos); R = look(pos, m, N(t, 51, .0014), N(t, 52, .0034, .35, 4.5, .9), N(t, 53, .0020, .35, 5, .9))
        hunt = 1 + .02 * np.exp(-((u - .30) / .06) ** 2) * np.sin(u * 70) + N(t, 54, .004, .5, 2)
        return dict(pos=pos, R=R, lens=float(np.clip(d * 2.05, 115, 300)), focus=np.linalg.norm(Rr - pos) * hunt, fstop=4)
    if shot == 7:                                                    # chase drone, Turn 3 exit
        s = r['s'] - lerp(8.2, 10.5, smooth(u)) + N(t, 61, .18, .2, 1.5); lat = lerp(r['lane'] - 2.4, r['lane'] - 3.0, smooth(u)) + N(t, 62, .14, .2, 1.8)
        pos = world(s, lat, lerp(1.7, 3.0, smooth(u)) + N(t, 63, .05, .3, 3), False)
        tg = world(a['s'] + 6, .5 * (a['lane'] + r['lane']) + N(t - .1, 64, .12, .3, 2), .55, False)
        R = look(pos, tg, N(t, 65, .012, .3, 2.5), N(t, 66, .0016, 2, 11, .5), N(t, 67, .0016, 2, 11, .5))
        return dict(pos=pos, R=R, lens=28, focus=np.linalg.norm(Rr - pos), fstop=5.6)
    if shot == 8:                                                    # hero, 85 mm. Camera time is film time / 3, so noise slows with it
        pos = world(827., float(eL(827.)) + 3.9, 0, False); pos[2] += .72
        lag = .02; aa, rr = ANT.at(t - lag), RUS.at(t - lag); w = .5 + .14 * smooth((u - .70) / .3); m = np.array([w * aa['x'] + (1 - w) * rr['x'], w * aa['y'] + (1 - w) * rr['y'], .5 * (aa['z'] + rr['z']) + 1.02])
        R = look(pos, m, N(t, 71, .003), N(t, 72, .0022, .5, 8, .9), N(t, 73, .0016, .5, 8, .9))
        return dict(pos=pos, R=R, lens=85, focus=min(np.linalg.norm(Rr - pos), np.linalg.norm(A - pos)) - 1.2, fstop=2.8)

if __name__ == '__main__':
    for c in (ANT, RUS):
        for t in (8237, 8240, 8243, 8244, 8245, 8246, 8246.6, 8247.3, 8250, 8254, 8258):
            q = c.at(t); print(c.drv, t, 's %.0f v %.0f lane %.2f steer %.1f° pitch %.2f roll %.2f wing %.2f heat %.2f brk %.2f thr %.2f z %.3f contacts %s' % (q['s'], q['v'] * 3.6, q['lane'], np.degrees(q['steer']), np.degrees(q['pitch']), np.degrees(q['roll']), q['wing'], q['heat'], q['brk'], q['thr'], q['z'], {k: round(float(v - q['z']), 3) for k, v in q['contact'].items()}))
    for k, (f0, f1) in SHOTS.items():
        for f in (f0, (f0 + f1) // 2, f1 - 1):
            t = float(data_time(f, k)); C = camera(k, t); P = C['pos']
            pr = []
            for c in (ANT, RUS):
                q = c.at(t); d = C['R'].T @ (np.array([q['x'], q['y'], q['z'] + .5]) - P); pr.append('%s d=%.0f px=%.0f x=%.2f y=%.2f' % (c.drv, -d[2], 5.4 / -d[2] * C['lens'] / 36 * 2560, d[0] / -d[2] * C['lens'] / 18, d[1] / -d[2] * C['lens'] / 10.125))
            print('shot', k, 'f', f, 't %.2f' % t, 'lens %.0f' % C['lens'], pr)
