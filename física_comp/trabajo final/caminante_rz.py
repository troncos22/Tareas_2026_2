"""Caminante de Laplace en (r, z) para el trabajo final (H3)."""
import time

import numpy as np
from numba import njit


@njit(cache=True)
def caminatas(i0, j0, M, phi_borde, fijo, semilla, sesgo=True):
    """Lanza M caminantes desde el nodo (i0, j0) hasta tocar un nodo fijo.

    sesgo=True usa las probabilidades de la ecuación en (r, z); sesgo=False usa
    1/4 en todas direcciones (con reflexión en el eje), es decir, el problema cartesiano.
    Devuelve el potencial del nodo de llegada y el número de pasos de cada caminante.
    """
    np.random.seed(semilla)
    nr = phi_borde.shape[0]
    # probabilidades acumuladas de cada fila: r-, r+, z- (z+ es el resto)
    acum = np.empty((nr, 3))
    for i in range(nr):
        if i == 0:
            p_menos, p_mas = 0.0, (2.0/3.0 if sesgo else 0.5)
        elif sesgo:
            p_menos, p_mas = (1.0 - 0.5/i)/4.0, (1.0 + 0.5/i)/4.0
        else:
            p_menos, p_mas = 0.25, 0.25
        p_z = (1.0 - p_menos - p_mas)/2.0
        acum[i, 0] = p_menos
        acum[i, 1] = p_menos + p_mas
        acum[i, 2] = p_menos + p_mas + p_z

    valores = np.empty(M)
    pasos = np.empty(M, dtype=np.int64)
    for k in range(M):
        i, j, n = i0, j0, 0
        while not fijo[i, j]:
            u = np.random.random()
            if u < acum[i, 0]:
                i -= 1
            elif u < acum[i, 1]:
                i += 1
            elif u < acum[i, 2]:
                j -= 1
            else:
                j += 1
            n += 1
        valores[k] = phi_borde[i, j]
        pasos[k] = n
    return valores, pasos


def trabajador(tarea):
    """Corre un bloque de caminantes y devuelve sumas parciales (para el Pool)."""
    i0, j0, M, phi_borde, fijo, semilla, sesgo = tarea
    t0 = time.perf_counter()
    valores, pasos = caminatas(i0, j0, M, phi_borde, fijo, semilla, sesgo)
    return valores.sum(), (valores**2).sum(), M, pasos.sum(), time.perf_counter() - t0
