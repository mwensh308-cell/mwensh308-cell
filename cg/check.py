"""Pre-render checks over every CG frame: data against the brief, car overlap, wheels on the ground, road limits, cameras above ground."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shots import *
bad = 0
def ok(name, cond, info=''):
    global bad; bad += not cond; print(('PASS ' if cond else 'FAIL ') + name, info)
g = lambda t: float(np.interp(t, T, GAP))
for t, want in ((8236, -28.0), (8237, -29.5), (8240, -22.9), (8243, -7.0), (8246, 1.2), (8250, 8.2), (8262, 4.5)): ok(f'gap at {t}', abs(g(t) - want) < .15, f'{g(t):.1f} m (brief {want})')
ok('frames', sum(b - a for a, b in SHOTS.values()) == 744 and 96 + 744 + 120 == 960, '744 CG + 216 graphics = 960 = 40.0 s at 24 fps')
def corners(q, L0=-2.65, L1=2.75, W=.95):
    c, s = np.cos(q['yaw']), np.sin(q['yaw']); return np.array([[q['x'] + x * c - y * s, q['y'] + x * s + y * c] for x, y in ((L0, -W), (L0, W), (L1, W), (L1, -W))])
def sep(A, B):
    m = -9.
    for P in (A, B):
        for i in range(2): e = P[i + 1] - P[i]; n = np.array([-e[1], e[0]]) / np.hypot(*e); a, b = A @ n, B @ n; m = max(m, a.min() - b.max(), b.min() - a.max())
    return m
S, gnd, cams, lim = [], [], [], []
for k, (a, b) in SHOTS.items():
    for f in range(a, b):
        t = float(data_time(f, k)); A, R = ANT.at(t), RUS.at(t); S.append((sep(corners(A), corners(R)), f)); c = camera(k, t)
        cams.append((c['pos'][2] - (float(terrain_z(c['pos'][None, :2])[0]) if k in (3, 6) else float(height(*to_track(c['pos'][None, :2]), False)[0]) if k != 5 else 0), f))
        for q in (A, R):
            for w, (x, y) in dict(FL=(WB / 2, TRK_F / 2), FR=(WB / 2, -TRK_F / 2), RL=(-WB / 2, TRK_R / 2), RR=(-WB / 2, -TRK_R / 2)).items():
                M = rot(q['yaw'], q['pitch'], q['roll']); hub = M @ np.array([x, y, 0]) + [q['x'], q['y'], q['z']]; s_, l_ = to_track(hub[None, :2]); road = float((height(s_, l_, False) + kerb_h(s_, l_))[0]); gnd.append((q['contact'][w] - road, f)); lim.append((min(float(eL(s_)[0] - l_[0]), float(l_[0] - eR(s_)[0])), f, w))
ok('no car overlap', min(S)[0] > 0, 'closest %.2f m at frame %d' % min(S))
e = np.abs([x for x, _ in gnd]); ok('wheels on the ground', e.max() < .02, 'largest contact error %.1f mm, mean %.2f mm' % (e.max() * 1e3, e.mean() * 1e3))
ok('wheels within road and kerb', min(lim)[0] > -1.6, 'widest use %.2f m past the edge line at frame %d (%s)' % (-min(lim)[0], min(lim)[1], min(lim)[2]))
ok('cameras above ground', min(cams)[0] > .15, 'lowest %.2f m at frame %d' % min(cams)); print('checks failed:', bad); sys.exit(bad > 0)
