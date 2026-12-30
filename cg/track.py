"""Track-space helpers on top of race_world: smoothed reference line, road edges, heights, barriers.
Everything is metres in a local frame whose origin sits at Turn 1. lat > 0 is LEFT of travel."""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from race_world import spl, LEN, project, gaussian_filter1d
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree

O = np.array([-300., -690., 162.7])
S0, S1, DS = -420., 1850., .5
sg = np.arange(S0, S1 + DS / 2, DS)
_p = spl(sg % LEN)
_p = np.c_[gaussian_filter1d(_p[:, 0], 4 / DS), gaussian_filter1d(_p[:, 1], 4 / DS)]
REF = _p - O[:2]
_t = np.gradient(REF, DS, axis=0); _t /= np.linalg.norm(_t, axis=1)[:, None]
TAN = _t; NOR = np.c_[-_t[:, 1], _t[:, 0]]
HEAD = np.unwrap(np.arctan2(_t[:, 1], _t[:, 0]))
KAPPA = gaussian_filter1d(np.gradient(HEAD, DS), 7 / DS)             # + = left-hander

def _road_z():
    acc = []
    for d in ('ANT', 'RUS'):
        for l in (60, 61):
            k = json.load(open(f'tel/{d}_{l}.json'))['tel']
            p = np.c_[k['x'], k['y']].astype(float) / 10; z = np.array(k['z'], float) / 10
            s, _ = project(p); s = np.where(s > S1 + 200, s - LEN, s)
            o = np.argsort(s); s, z = s[o], z[o]
            b = np.arange(S0 - 60, S1 + 60, 10.); i = np.digitize(s, b)
            zb = np.array([z[i == j].mean() if (i == j).any() else np.nan for j in range(1, len(b))])
            c = b[:-1] + 5; ok = ~np.isnan(zb); acc.append(np.interp(sg, c[ok], zb[ok]))
    return gaussian_filter1d(np.mean(acc, 0), 14 / DS) - O[2]
ZR = _road_z()
BANK = np.clip(-KAPPA * 2.2, -.035, .035)                            # superelevation: outside of the corner is higher

_E = np.array([(-420, 5.0, -8.0), (-250, 4.5, -8.5), (0, 4.5, -8.6), (500, 4.2, -8.9), (650, 3.6, -9.5), (738, 3.5, -9.2),
               (775, 5.4, -6.4), (800, 8.6, -3.3), (814, 9.6, -2.55), (838, 8.6, -3.5), (865, 5.4, -6.9), (893, 2.6, -9.7),
               (915, 3.0, -9.4), (960, 6.0, -6.5), (1000, 7.4, -5.1), (1100, 8.2, -4.3), (1190, 8.4, -4.15), (1250, 7.4, -5.1),
               (1320, 7.2, -5.6), (1400, 6.9, -5.9), (1480, 6.6, -6.2), (1600, 5.5, -7.0), (1850, 6.2, -6.2)])
def _edges():
    """turn the hand-set edges into two smooth roadside curves, so no kink shows under a long lens"""
    l, r = PchipInterpolator(_E[:, 0], _E[:, 1])(sg), PchipInterpolator(_E[:, 0], _E[:, 2])(sg); out = []
    for e in (l, r):
        P = REF + NOR * e[:, None]; q = P.copy()
        for k in (0, 1): q[:, k] = gaussian_filter1d(P[:, k], 13 / DS)
        t = cKDTree(q); d, j = t.query(REF, k=1)                      # signed offset of the smoothed curve along each normal
        off = np.empty(len(sg))
        for i in range(len(sg)):
            a = slice(max(0, i - 60), i + 61); v = q[a] - REF[i]; x, y = v @ TAN[i], v @ NOR[i]
            m = np.argmin(np.abs(x) + 1e3 * (np.sign(y) != np.sign(e[i]))); off[i] = y[m]
        out.append(gaussian_filter1d(off, 3 / DS))
    return out
from scipy.spatial import cKDTree
_l, _r = _edges()
eL = lambda s: np.interp(s, sg, _l); eR = lambda s: np.interp(s, sg, _r)
_B = np.array([(-420, 15), (-250, 15), (480, 15), (600, 19), (680, 40), (740, 66), (800, 72), (850, 60), (893, 42), (950, 36),
               (1000, 38), (1100, 44), (1200, 46), (1300, 36), (1400, 24), (1500, 19), (1850, 18)], float)
bL = PchipInterpolator(_B[:, 0], _B[:, 1])
_B2 = np.array([(-420, -10.9), (500, -11.2), (560, -13), (640, -24), (760, -25), (814, -23), (860, -26), (893, -31), (950, -31), (1000, -28),
                (1100, -30), (1250, -30), (1300, -25), (1400, -18), (1500, -16), (1850, -16)], float)
bR = PchipInterpolator(_B2[:, 0], _B2[:, 1])
# kerbs: side, s-start, s-end, width
KERBS = [('R', 778, 842, 1.35), ('L', 846, 866, 1.0), ('L', 868, 926, 1.35), ('R', 936, 992, 1.3), ('R', 1070, 1238, 1.3), ('L', 1290, 1425, 1.4),
         ('L', -262, -185, 1.3), ('R', 690, 722, 1.0)]

def ip(a, s): return np.interp(s, sg, a)
def frame(s):
    s = np.asarray(s, float)
    p = np.stack([ip(REF[:, 0], s), ip(REF[:, 1], s)], -1); h = ip(HEAD, s)
    return p, np.stack([np.cos(h), np.sin(h)], -1), np.stack([-np.sin(h), np.cos(h)], -1)

def kerb_h(s, lat):
    """kerb height above the road plane, zero elsewhere"""
    s, lat = np.broadcast_arrays(np.asarray(s, float), np.asarray(lat, float)); h = np.zeros(s.shape)
    for side, a, b, w in KERBS:
        x = (lat - eL(s)) if side == 'L' else (eR(s) - lat)
        env = np.clip((s - a) / 6, 0, 1) * np.clip((b - s) / 6, 0, 1)
        prof = np.interp(x, [0, .06, w * .55, w * .8, w, w + .12], [0, .012, .052, .058, .03, 0], left=0, right=0)
        saw = .006 * (np.abs((s * 2.2) % 1 - .5) * 2) * ((x > .1) & (x < w - .1))
        h = np.maximum(h, env * (prof + saw))
    return h

def height(s, lat, kerbs=True):
    s, lat = np.broadcast_arrays(np.asarray(s, float), np.asarray(lat, float))
    L, R = eL(s), eR(s); l = np.clip(lat, R - 2, L + 2)
    z = ip(ZR, s) + ip(BANK, s) * l
    out = np.maximum(lat - (L + 2), 0) + np.maximum(R - 2 - lat, 0)
    z = z - .012 * np.minimum(out, 12)                               # verges fall away gently for drainage
    return z + kerb_h(s, lat) if kerbs else z

def world(s, lat, dz=0., kerbs=True):
    s, lat = np.broadcast_arrays(np.asarray(s, float), np.asarray(lat, float))
    p, t, n = frame(s)
    return np.concatenate([p + n * lat[..., None], (height(s, lat, kerbs) + dz)[..., None]], -1)

_tree = cKDTree(REF)
def to_track(xy):
    """local xy -> (s, lat)"""
    xy = np.atleast_2d(xy); d, j = _tree.query(xy); r = xy - REF[j]
    return sg[j] + (r * TAN[j]).sum(1), (r * NOR[j]).sum(1)

def terrain_z(xy):
    """height of open ground anywhere, agrees with the verge near the track"""
    xy = np.atleast_2d(xy); k = min(400, len(REF[::8]))
    q = REF[::8]; zz = ZR[::8]; out = np.empty(len(xy))
    for i in range(0, len(xy), 20000):
        d2 = ((xy[i:i + 20000, None] - q[None]) ** 2).sum(-1); w = 1 / (d2 + 9) ** 2
        out[i:i + 20000] = (w * zz).sum(1) / w.sum(1)
    return out - .15
