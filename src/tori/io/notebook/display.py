import matplotlib.pyplot as plt
import numpy as np


def view(image, *, cmap=None):
    plt.figure(figsize=view.figsize)
    plt.imshow(image, cmap=cmap)
    plt.axis('off')


view.figsize = (10, 10)


def show_random_colormap(A, seed=None):
    A = np.asarray(A)
    values = np.unique(A)
    rng = np.random.default_rng(seed)
    colors = rng.random((len(values), 3))
    lut = {v: colors[i] for i, v in enumerate(values)}
    h, w = A.shape
    img = np.zeros((h, w, 3), dtype=float)
    for v, color in lut.items():
        img[v == A] = color
    view(img)
