from race_world import *
def duel(t):
    A, R = poses('ANT', [60, 61], t), poses('RUS', [60, 61], t)
    gap = A['s'] - R['s']                                         # + means Antonelli ahead, metres
    w = np.clip((25 - np.abs(gap)) / 15, 0, 1); w = gaussian_filter1d(w * w * (3 - 2 * w), 8)
    for car, side in ((A, -1), (R, +1)):                          # - is right of travel: the inside of Turns 1 and 3
        base = gaussian_filter1d(car['lat'], 2); mid = np.clip(base, -3.6, 3.6)
        car['lane'] = (1 - w) * np.clip(base, -5, 5) + w * (mid + side * 1.3)
        s = gaussian_filter1d(car['s'], 2); d = spl(s % LEN, 1); d /= np.linalg.norm(d, axis=1)[:, None]
        car['xy'] = spl(s % LEN) + np.c_[-d[:, 1], d[:, 0]] * car['lane'][:, None]
        v = np.gradient(car['xy'], t, axis=0); car['yaw'] = np.unwrap(np.arctan2(v[:, 1], v[:, 0]))
    return A, R, gap
