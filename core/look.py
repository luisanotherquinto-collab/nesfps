"""Aspecto NES: texturas a pocos tonos y curva de luz (clean.py de DoomNes)."""
import numpy as np
from .codec import lin


def flatten_index(ix, pal, tones=5):
    """indices de paleta -> los mismos indices con pocos tonos fuertes y orillas duras"""
    from scipy.ndimage import median_filter
    from scipy.cluster.vq import kmeans2
    a = pal[ix]; b = median_filter(a, (3, 3, 1), mode='wrap'); a = np.where(np.abs(lin(a) - lin(b)).sum(-1, keepdims=True) > .16, a, b)
    X = lin(a.reshape(-1, 3)); k = min(tones, len(np.unique(X.round(3), axis=0)))
    if k < 2: return ix
    _, m = kmeans2(X, k, minit='++', seed=1, iter=25); px = a.reshape(-1, 3); mu = px.mean(0); out = np.zeros(len(X), np.uint8); P = lin(pal)
    for q in range(k):
        if (m == q).any(): out[m == q] = ((P - lin(np.clip(mu + (px[m == q].mean(0) - mu) * 1.3, 0, 255))) ** 2).sum(1).argmin()
    return out.reshape(ix.shape)


def grade(im, gain=1., sat=1.25, gamma=.68):
    """levanta sombras; el casi-gris se queda gris"""
    x = np.clip(np.asarray(im, np.float32) * (gain / 255.), 0, 1); y = (x @ np.array([.3, .59, .11], np.float32))[..., None]
    g = np.clip(y ** gamma * 1.16 - .02, 0, 1); c = np.abs(x - y).max(-1, keepdims=True) / np.maximum(y, .03); s = sat * np.clip((c - .12) / .2, 0, 1)
    return np.clip(g + (x - y) * (g / np.maximum(y, .03)) * s, 0, 1) * 255


def exposure(ims, target=.24, black=True):
    """ganancia para que la escena tipica no se hunda en negro ni se queme"""
    y = np.concatenate([(i[::4, ::4] @ np.array([.3, .59, .11], np.float32)).ravel() for i in ims]) / 255
    if not black and (y > .03).any(): y = y[y > .03]              # el cielo negro no cuenta
    return float(np.clip(target / max(np.percentile(y, 60), .02), .8, 3.2))
