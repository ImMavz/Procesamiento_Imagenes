"""
Módulo 8: Detector de Bordes de Canny Completo (From Scratch).
Implementación explícita de:
1. Cuantización direccional del gradiente en {0°, 45°, 90°, 135°}.
2. Supresión de No-Máximos (NMS) para adelgazamiento de bordes a 1 píxel.
3. Umbralización con Histéresis (doble umbral + conectividad 8 por BFS).
"""

from collections import deque
import numpy as np


def cuantizar_direccion_gradiente(direccion_deg: np.ndarray) -> np.ndarray:
    """
    Discretiza el ángulo del vector gradiente en [0°, 360°) hacia los 4 ejes
    principales en [0°, 180°): 0° (horizontal), 45° (diagonal \\), 90° (vertical)
    y 135° (diagonal /).
    """
    ang = np.mod(direccion_deg.copy().astype(np.float64), 180.0)
    cuantizada = np.zeros_like(ang, dtype=np.int32)

    # 0°: [0, 22.5) U [157.5, 180)
    cuantizada[(ang < 22.5) | (ang >= 157.5)] = 0
    # 45°: [22.5, 67.5)
    cuantizada[(ang >= 22.5) & (ang < 67.5)] = 45
    # 90°: [67.5, 112.5)
    cuantizada[(ang >= 67.5) & (ang < 112.5)] = 90
    # 135°: [112.5, 157.5)
    cuantizada[(ang >= 112.5) & (ang < 157.5)] = 135

    return cuantizada


def supresion_no_maximos(magnitud: np.ndarray, direccion_cuantizada: np.ndarray) -> np.ndarray:
    """
    Supresión de No-Máximos (NMS): compara la magnitud del gradiente en (i, j)
    contra sus dos vecinos adyacentes sobre la dirección cuantizada del gradiente.
    Conserva únicamente máximos locales, adelgazando los contornos a 1 píxel.
    """
    M = magnitud.copy().astype(np.float64)
    H, W = M.shape
    nms = np.zeros((H, W), dtype=np.float64)

    for i in range(1, H - 1):
        for j in range(1, W - 1):
            val = M[i, j]
            if val <= 0.0:
                continue

            ang = direccion_cuantizada[i, j]
            if ang == 0:
                q = M[i, j + 1]
                r = M[i, j - 1]
            elif ang == 45:
                q = M[i + 1, j + 1]
                r = M[i - 1, j - 1]
            elif ang == 90:
                q = M[i + 1, j]
                r = M[i - 1, j]
            else:  # 135°
                q = M[i + 1, j - 1]
                r = M[i - 1, j + 1]

            if val >= q and val >= r:
                nms[i, j] = val

    return nms


def umbralizacion_histeresis(nms: np.ndarray, umbral_bajo: float, umbral_alto: float) -> dict[str, np.ndarray]:
    """
    Umbralización con Histéresis mediante doble umbral y seguimiento de bordes por
    conectividad en vecindad-8 usando cola BFS explícita.
    """
    if umbral_bajo > umbral_alto:
        raise ValueError("El umbral bajo no puede superar al umbral alto.")

    img_nms = nms.copy().astype(np.float64)
    H, W = img_nms.shape

    fuertes = (img_nms >= umbral_alto)
    debiles = (img_nms >= umbral_bajo) & (img_nms < umbral_alto)

    bordes_canny = np.zeros((H, W), dtype=np.uint8)
    bordes_canny[fuertes] = 1

    cola = deque()
    ys, xs = np.where(fuertes)
    for r, c in zip(ys, xs):
        cola.append((int(r), int(c)))

    vecinos_8 = [(-1, -1), (-1, 0), (-1, 1),
                 (0, -1),           (0, 1),
                 (1, -1),  (1, 0),  (1, 1)]

    while cola:
        r, c = cola.popleft()
        for dr, dc in vecinos_8:
            nr, nc = r + dr, c + dc
            if 0 <= nr < H and 0 <= nc < W:
                if debiles[nr, nc] and bordes_canny[nr, nc] == 0:
                    bordes_canny[nr, nc] = 1
                    cola.append((nr, nc))

    return {
        'bordes_fuertes': fuertes.astype(np.uint8),
        'bordes_debiles': debiles.astype(np.uint8),
        'bordes_canny': bordes_canny
    }


def aplicar_canny(magnitud: np.ndarray, direccion_deg: np.ndarray,
                  umbral_bajo: float, umbral_alto: float) -> dict[str, np.ndarray]:
    """
    Ejecuta las 3 etapas posteriores al suavizado/Sobel del detector de Canny:
    cuantización angular, supresión de no-máximos e histéresis con doble umbral.
    """
    dir_cuant = cuantizar_direccion_gradiente(direccion_deg)
    nms = supresion_no_maximos(magnitud, dir_cuant)
    hist_res = umbralizacion_histeresis(nms, umbral_bajo, umbral_alto)

    return {
        'direccion_cuantizada': dir_cuant,
        'nms': nms,
        'bordes_fuertes': hist_res['bordes_fuertes'],
        'bordes_debiles': hist_res['bordes_debiles'],
        'bordes_canny': hist_res['bordes_canny']
    }
