"""Telemetry -> smooth world-space car poses. Units: metres, session seconds."""
import json, os, numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
S = json.load(open('session_laptimes.json')); C = json.load(open('corners.json'))
num = lambda v: None if v in ('None', None) else float(v)
LST = {(S['drv'][i], int(S['lap'][i])): num(S['lST'][i]) for i in range(len(S['lap']))}
END = {(S['drv'][i], int(S['lap'][i])): num(S['sesT'][i]) for i in range(len(S['lap']))}
c = np.c_[C['TrackX'], C['TrackY']].astype(float) / 10          # raw files are in 1/10 m
c = c[np.r_[True, np.linalg.norm(np.diff(c, axis=0), axis=1) > .5]]
c = np.vstack([c, c[:1]])
u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
spl = CubicSpline(u, c, bc_type='periodic'); LEN = u[-1]
G = np.arange(0, LEN, .5); GP = spl(G)
def project(p):
    j = np.array([np.argmin(((GP - q) ** 2).sum(1)) for q in p]); s = G[j]
    d = spl(s, 1); n = np.c_[-d[:, 1], d[:, 0]] / np.linalg.norm(d, axis=1)[:, None]
    return s, ((p - GP[j]) * n).sum(1)
def poses(drv, laps, t):
    T, P, V = [], [], []
    for l in laps:
        f = f'tel/{drv}_{l}.json'
        if not os.path.exists(f) or LST.get((drv, l)) is None: continue
        k = json.load(open(f))['tel']
        T += list(np.array(k['time']) + LST[drv, l]); V += k['speed']; P += list(zip(k['x'], k['y'], k['z']))
    T, V, P = np.array(T), np.array(V, float) / 3.6, np.array(P, float) / 10
    o = np.argsort(T, kind='stable'); T, V, P = T[o], V[o], P[o]
    k = np.r_[True, np.diff(T) > 1e-3]; T, V, P = T[k], V[k], P[k]
    b = np.minimum(np.searchsorted(T, T + 1.5), len(T) - 1)
    V[np.linalg.norm(P[b, :2] - P[:, :2], axis=1) < .3] = 0        # parked car: x/y freeze but the speed channel stays stale
    g = np.arange(T[0], T[-1], .05)                               # uniform 20 Hz grid
    s, lat = project(P[:, :2]); s = np.unwrap(s, period=LEN)
    v = np.interp(g, T, V); si = np.r_[0, np.cumsum((v[1:] + v[:-1]) / 2 * .05)]
    drift = gaussian_filter1d(np.interp(g, T, s) - si, 1.5 / .05) # position anchors, speed drives
    lat = gaussian_filter1d(np.interp(g, T, lat), .7 / .05); z = gaussian_filter1d(np.interp(g, T, P[:, 2]), 1 / .05)
    prog = si + drift; e = END[drv, laps[0]]                      # anchor: line crossed at end of lap N => progress N*LEN
    prog += round((laps[0] * LEN - np.interp(e, g, prog)) / LEN) * LEN
    ss = np.interp(t, g, prog); la = np.interp(t, g, lat)
    d = spl(ss % LEN, 1); d /= np.linalg.norm(d, axis=1)[:, None]
    xy = spl(ss % LEN) + np.c_[-d[:, 1], d[:, 0]] * la[:, None]
    return dict(s=ss, lat=la, xyz=np.c_[xy, np.interp(t, g, z)], yaw=np.unwrap(np.arctan2(d[:, 1], d[:, 0])), v=np.interp(t, g, v))
