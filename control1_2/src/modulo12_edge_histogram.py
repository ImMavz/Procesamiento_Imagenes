"""
Módulo 12: Descriptor de Histograma de Bordes — Estándar MPEG-7 (Edge Histogram Descriptor).
Divide la imagen en una cuadrícula 4x4 (16 bloques) y clasifica sub-bloques 2x2
según los 5 filtros direccionales estándar: Vertical, Horizontal, Diagonal 45°,
Diagonal 135° y No Orientado (isotrópico), conformando un vector de 80 características.
"""

import numpy as np


def filtros_mpeg7() -> list[tuple[str, np.ndarray]]:
    """Retorna los 5 filtros direccionales 2x2 definidos por el estándar MPEG-7 EHD."""
    s2 = np.sqrt(2.0)
    return [
        ("Vertical (90°)", np.array([[1.0, -1.0], [1.0, -1.0]], dtype=np.float64)),
        ("Horizontal (0°)", np.array([[1.0, 1.0], [-1.0, -1.0]], dtype=np.float64)),
        ("Diagonal 45°", np.array([[s2, 0.0], [0.0, -s2]], dtype=np.float64)),
        ("Diagonal 135°", np.array([[0.0, s2], [-s2, 0.0]], dtype=np.float64)),
        ("No Orientado", np.array([[2.0, -2.0], [-2.0, 2.0]], dtype=np.float64)),
    ]


def calcular_descriptor_ehd_mpeg7(imagen: np.ndarray,
                                  umbral_borde: float,
                                  num_bloques_grid: int = 4) -> dict:
    """
    Calcula el Descriptor de Histograma de Bordes (EHD) según el estándar MPEG-7:
    - Divide la imagen en num_bloques_grid x num_bloques_grid bloques (4x4 = 16 bloques).
    - Subdivide cada bloque en sub-bloques disjuntos de 2x2 píxeles.
    - Evalúa explícitamente los 5 filtros direccionales 2x2 mediante álgebra matricial
      en NumPy puro. Si max(|respuesta|) >= umbral_borde asigna la orientación dominante;
      si ningún filtro supera el umbral (región sin bordes), acumula el sub-bloque en el 5.º bin
      ("No Orientado / Sin Dirección").
    - Devuelve matriz (16, 5), frecuencias normalizadas y vector plano de 80 características.
    """
    img = imagen.copy().astype(np.float64)
    H, W = img.shape
    filtros = filtros_mpeg7()
    nombres_orient = [nombre for nombre, _ in filtros]
    matrices_f = [mat for _, mat in filtros]

    num_bloques = num_bloques_grid * num_bloques_grid
    histograma_bloques = np.zeros((num_bloques, 5), dtype=np.int64)
    histograma_norm = np.zeros((num_bloques, 5), dtype=np.float64)
    total_subbloques_por_bloque = np.zeros(num_bloques, dtype=np.int64)

    limites_y = np.linspace(0, H, num_bloques_grid + 1, dtype=int)
    limites_x = np.linspace(0, W, num_bloques_grid + 1, dtype=int)

    for bi in range(num_bloques_grid):
        for bj in range(num_bloques_grid):
            idx_bloque = bi * num_bloques_grid + bj
            bloque = img[limites_y[bi]:limites_y[bi + 1], limites_x[bj]:limites_x[bj + 1]]

            bh_par = (bloque.shape[0] // 2) * 2
            bw_par = (bloque.shape[1] // 2) * 2
            if bh_par == 0 or bw_par == 0:
                continue

            sub = bloque[:bh_par, :bw_par]
            tl = sub[0::2, 0::2]
            tr = sub[0::2, 1::2]
            bl = sub[1::2, 0::2]
            br = sub[1::2, 1::2]

            sub_conteo = int(tl.size)
            total_subbloques_por_bloque[idx_bloque] = sub_conteo

            # Evaluación algebraica exacta de los 5 filtros 2x2 sobre todos los sub-bloques
            respuestas = np.stack([
                np.abs(f[0, 0] * tl + f[0, 1] * tr + f[1, 0] * bl + f[1, 1] * br)
                for f in matrices_f
            ], axis=0)

            max_resp = np.max(respuestas, axis=0)
            orient_dom = np.argmax(respuestas, axis=0)
            activos = (max_resp >= umbral_borde)

            for k_idx in range(5):
                histograma_bloques[idx_bloque, k_idx] = int(np.sum(activos & (orient_dom == k_idx)))

            # Los sub-bloques sin borde significativo (< umbral_borde) se asignan al 5.º bin (sin dirección)
            histograma_bloques[idx_bloque, 4] += int(np.sum(~activos))

            histograma_norm[idx_bloque] = histograma_bloques[idx_bloque] / float(sub_conteo)

    return {
        'orientaciones': nombres_orient,
        'histograma_bloques': histograma_bloques,
        'histograma_normalizado': histograma_norm,
        'vector_80_crudo': histograma_bloques.flatten(),
        'vector_80_normalizado': histograma_norm.flatten(),
        'subbloques_por_bloque': total_subbloques_por_bloque,
        'limites_grid': (limites_y, limites_x)
    }
