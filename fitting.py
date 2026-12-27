"""Robust rigid arc fit shared by offline and physical calibration."""

import numpy as np


def fit_samples(pan, x, y):
    pan, x, y = map(lambda t: np.asarray(t, dtype=float), (pan, x, y))
    if len(pan) < 3 or not np.isfinite([pan, x, y]).all() or np.ptp(pan) < 1:
        raise ValueError("Need finite, distinct angles and mallet positions")
    best = []
    for sign in [1, -1]:
        a = np.radians(pan * sign)
        c, s = np.cos(a), np.sin(a)
        z = np.zeros_like(a)
        mat = np.vstack([np.c_[z + 1, z, c, -s], np.c_[z, z + 1, s, c]])
        rhs = np.r_[x, y]
        good = np.ones(len(x), bool)
        for _ in range(4):
            mask = np.tile(good, 2)
            q = np.linalg.lstsq(mat[mask], rhs[mask], rcond=None)[0]
            with np.errstate(all="ignore"):
                residual = (mat @ q - rhs).reshape(2, -1)
            error = np.linalg.norm(residual, axis=0)
            good = error < max(6, 2 * np.median(error))
        best.append((float(np.median(error)), sign, q, int(good.sum())))
    return min(best, key=lambda row: row[0])
