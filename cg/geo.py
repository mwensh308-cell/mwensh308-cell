"""Parametric surfaces for the car. Everything returns (V, F, UV) with UV in metres unless noted."""
import numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline
from bl import grid_faces

def curve(P, n, closed=False):
    """smooth resample of control points with uniform arc spacing"""
    P = np.asarray(P, float); P = np.vstack([P, P[:1]]) if closed else P
    u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1) ** .5)]
    f = CubicSpline(u, P, bc_type='periodic' if closed else 'natural'); q = f(np.linspace(0, u[-1], 400))
    a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; t = np.linspace(0, a[-1], n + 1)[:-1] if closed else np.linspace(0, a[-1], n)
    return np.stack([np.interp(t, a, q[:, k]) for k in range(q.shape[1])], 1)

class Loft:
    """closed, left-right symmetric body. stations: {x: [(y, z) half profile, bottom centre -> top centre]}"""
    def __init__(s, st, nu=140, nh=44, deform=None):
        xs = np.array(sorted(st)); K = np.array([st[x] for x in xs], float)                # (M, K, 2)
        s.x0, s.x1 = xs[0], xs[-1]; f = PchipInterpolator(xs, K, axis=0)
        w = np.linspace(0, 1, nu); X = s.x0 + (s.x1 - s.x0) * (.5 - .5 * np.cos(np.pi * w)) * .35 + (s.x1 - s.x0) * w * .65
        rings = []
        for x in X:
            h = curve(f(x), nh); h[0, 0] = h[-1, 0] = 0; h[:, 0] = np.maximum(h[:, 0], 0)
            rings.append(np.vstack([h, (h * [-1, 1])[-2:0:-1]]))
        R = np.array(rings); s.G = np.concatenate([np.broadcast_to(X[:, None, None], R.shape[:2] + (1,)), R], -1)   # (nu, nv, 3)
        if deform: s.G = deform(s.G)
        s.nu, s.nv = s.G.shape[:2]
    def mesh(s, caps=True):
        G = np.concatenate([s.G, s.G[:, :1]], 1); nu, nv = G.shape[:2]                      # seam duplicated for UVs
        V = s.G.reshape(-1, 3); F = [list(q) for q in grid_faces(nu, s.nv, True, flip=False)]
        uu = np.linspace(0, 1, nu); vv = np.linspace(0, 1, nv); L = []
        for i in range(nu - 1):
            for j in range(s.nv): L += [(uu[i], vv[j]), (uu[i + 1], vv[j]), (uu[i + 1], vv[j + 1]), (uu[i], vv[j + 1])]
        if caps:
            F += [list(range(s.nv)), list(range((nu - 1) * s.nv, nu * s.nv))[::-1]]; L += [(0, v) for v in vv[:-1]] + [(1, v) for v in vv[:-1]][::-1]
        return V, F, np.array(L)
    def texpos(s, W, H):
        """world position and normal of every texel of a W x H texture (rows run bottom-up in v)"""
        from scipy.ndimage import map_coordinates
        G = np.concatenate([s.G, s.G[:, :1]], 1); u = (np.arange(W) + .5) / W * (G.shape[0] - 1); v = (np.arange(H) + .5) / H * (G.shape[1] - 1)
        U, Vv = np.meshgrid(u, v); P = np.stack([map_coordinates(G[..., k], [U, Vv], order=1, mode='nearest') for k in range(3)], -1)
        du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0); n = np.cross(du, dv); n /= np.linalg.norm(n, axis=-1)[..., None] + 1e-9
        c = P - np.stack([P[..., 0], 0 * P[..., 1], np.broadcast_to(P[..., 2].mean(0)[None], P.shape[:2])], -1); n *= np.sign((n * c).sum(-1).mean())
        return P.astype(np.float32), n.astype(np.float32)

def airfoil(n=22, t=.10, camber=.06, p=.4):
    """unit chord, x from 0 (LE) to 1 (TE), inverted (downforce) camber; closed loop"""
    b = np.linspace(0, np.pi, n); x = .5 * (1 - np.cos(b)); yt = 5 * t * (.2969 * np.sqrt(x) - .126 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1036 * x ** 4) + .0035
    yc = -np.where(x < p, camber / p ** 2 * (2 * p * x - x ** 2), camber / (1 - p) ** 2 * (1 - 2 * p + 2 * p * x - x ** 2))
    return np.r_[np.c_[x, yc + yt][::-1], np.c_[x, yc - yt][1:]]
def wing(st, nspan=40, prof=None, n=22):
    """st rows: (y, x_LE, z_LE, chord, angle_deg). + angle = trailing edge up. Chord runs rearwards (-x)."""
    st = np.array(st, float); st = st[np.argsort(st[:, 0])]; y = np.linspace(st[0, 0], st[-1, 0], nspan); I = PchipInterpolator(st[:, 0], st[:, 1:])(y)
    pr = airfoil(n) if prof is None else prof; R = []
    for yy, (xl, zl, c, a) in zip(y, I):
        a = np.radians(a); q = pr * c; R.append(np.c_[xl - (q[:, 0] * np.cos(a) - q[:, 1] * np.sin(a)), np.full(len(q), yy), zl + q[:, 0] * np.sin(a) + q[:, 1] * np.cos(a)])
    R = np.array(R); m = R.shape[1]; V = R.reshape(-1, 3); F = [list(f) for f in grid_faces(nspan, m, True)] + [list(range(m)), list(range((nspan - 1) * m, nspan * m))[::-1]]
    UV = np.stack([np.repeat(y[:, None], m, 1), -R[..., 0]], -1).reshape(-1, 2)
    return V, F, UV
def sweep(P, a, b, up=(0, 0, 1), n=20, seg=14, closed_ends=True, power=2.):
    """super-ellipse section (half sizes a across, b along 'up') swept along a smoothed path; a,b scalars or per-control arrays"""
    C = curve(P, seg) if len(P) > 2 else np.linspace(P[0], P[1], seg); m = len(C); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    a = np.interp(np.linspace(0, 1, m), np.linspace(0, 1, np.size(a)), np.atleast_1d(a)); b = np.interp(np.linspace(0, 1, m), np.linspace(0, 1, np.size(b)), np.atleast_1d(b))
    U = np.broadcast_to(np.asarray(up, float), T.shape); U = U - (U * T).sum(1)[:, None] * T; U /= np.linalg.norm(U, axis=1)[:, None]; S = np.cross(T, U)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False); c, s = np.cos(th), np.sin(th); c, s = np.sign(c) * abs(c) ** (2 / power), np.sign(s) * abs(s) ** (2 / power)
    V = (C[:, None] + S[:, None] * (a[:, None] * c)[..., None] + U[:, None] * (b[:, None] * s)[..., None]).reshape(-1, 3)
    F = [list(f) for f in grid_faces(m, n, True, True)]
    if closed_ends: F += [list(range(n))[::-1], list(range((m - 1) * n, m * n))]
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; UV = np.stack(np.broadcast_arrays(L[:, None], th[None] * .03), -1).reshape(-1, 2)
    return V, F, UV
def lathe(prof, n=96, axis='y'):
    """prof: (r, y) points; revolve about the y axis"""
    prof = np.asarray(prof, float); th = np.linspace(0, 2 * np.pi, n, endpoint=False); m = len(prof)
    V = np.stack([prof[:, 0][:, None] * np.cos(th), np.repeat(prof[:, 1][:, None], n, 1), prof[:, 0][:, None] * np.sin(th)], -1).reshape(-1, 3)
    a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]
    F = grid_faces(m, n, True); uv = []
    for i in range(m - 1):
        for j in range(n): uv += [(j / n, a[i]), (j / n, a[i + 1]), ((j + 1) / n, a[i + 1]), ((j + 1) / n, a[i])]
    return V, [list(f) for f in F], np.array(uv)
def plate(outline, thick, n_up=None, bev=.0015):
    """flat plate in the (a,b) plane given as Nx2 outline, extruded +-thick/2 along c with a small edge chamfer; returns local V (a,c,b)"""
    P = np.asarray(outline, float); d = np.roll(P, -1, 0) - np.roll(P, 1, 0); nrm = np.c_[d[:, 1], -d[:, 0]] / (np.linalg.norm(d, axis=1)[:, None] + 1e-9); area = .5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    nrm *= np.sign(area); inn = P - nrm * bev; h = thick / 2; m = len(P)
    lay = [(inn, -h), (P, -h + bev), (P, h - bev), (inn, h)]; V = np.vstack([np.c_[q[:, 0], np.full(m, c), q[:, 1]] for q, c in lay])
    F = [[i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j] for i in range(3) for j in range(m)] + [list(range(m))[::-1], list(range(3 * m, 4 * m))]
    if area > 0: F = [f[::-1] for f in F]
    return V, F, V[:, [0, 2]]
def merge(parts):
    """[(V,F,UV per vertex)] -> single"""
    VV, FF, UU, n = [], [], [], 0
    for V, F, U in parts:
        VV.append(V); FF += [[int(i) + n for i in f] for f in F]; UU.append(U if len(U) == len(V) else np.zeros((len(V), 2))); n += len(V)
    return np.vstack(VV), FF, np.vstack(UU)
def mirror(p):
    V, F, U = p; return V * [1, -1, 1], [f[::-1] for f in F], U
