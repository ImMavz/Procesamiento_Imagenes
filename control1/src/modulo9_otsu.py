"""
Módulo 9: Umbralización Automática de Otsu (From Scratch).
Maximiza la varianza entre clases sigma_B^2(t) sobre el rango dinámico real de cada modalidad.
"""

import numpy as np


def umbral_otsu(imagen: np.ndarray, bins: int = 256,
                rango: tuple[float, float] = None,
                mascara_valida: np.ndarray = None,
                invertir: bool = False) -> dict:
    """
    Calcula el umbral óptimo de Otsu maximizando la varianza entre clases:
        sigma_B^2(t) = w0(t) * w1(t) * (mu0(t) - mu1(t))^2

    Parámetros:
        imagen: Matriz 2D suavizada en su escala física original (sin comprimir a 8 bits).
        bins: Número de niveles discretos para evaluar candidatos t.
        rango: Tupla (v_min, v_max) opcional.
        mascara_valida: Máscara booleana opcional para excluir fondo de aire en RM/TAC.
        invertir: Si True, la clase positiva (1) corresponde a valores < umbral óptimo.
    """
    img = imagen.copy().astype(np.float64)

    if mascara_valida is not None:
        datos = img[mascara_valida.astype(bool)].flatten()
    else:
        datos = img.flatten()

    if len(datos) == 0:
        raise ValueError("La región válida de entrada para Otsu está vacía.")

    v_min = float(datos.min()) if rango is None else float(rango[0])
    v_max = float(datos.max()) if rango is None else float(rango[1])
    if v_min == v_max:
        return {
            'umbral': v_min,
            'varianza_maxima': 0.0,
            'varianza_entre_clases': np.zeros(bins - 1, dtype=np.float64),
            'centros_bins': np.full(bins, v_min, dtype=np.float64),
            'histograma': np.zeros(bins, dtype=np.int64),
            'bordes_bins': np.linspace(v_min, v_max + 1.0, bins + 1),
            'mascara_binaria': np.zeros(img.shape, dtype=np.uint8)
        }

    ancho_bin = (v_max - v_min) / bins
    bordes_bins = np.linspace(v_min, v_max, bins + 1)
    centros_bins = (bordes_bins[:-1] + bordes_bins[1:]) / 2.0

    indices = np.clip(np.floor((datos - v_min) / ancho_bin).astype(np.int64), 0, bins - 1)
    hist = np.zeros(bins, dtype=np.int64)
    np.add.at(hist, indices, 1)

    prob = hist.astype(np.float64) / np.sum(hist)
    varianza_entre_clases = np.zeros(bins - 1, dtype=np.float64)

    mejor_var = -1.0
    umbral_optimo = float(centros_bins[0])

    # Recorrido explícito de niveles candidatos t
    for t_idx in range(bins - 1):
        w0 = float(np.sum(prob[:t_idx + 1]))
        w1 = float(np.sum(prob[t_idx + 1:]))

        if w0 <= 0.0 or w1 <= 0.0:
            continue

        mu0 = float(np.sum(prob[:t_idx + 1] * centros_bins[:t_idx + 1]) / w0)
        mu1 = float(np.sum(prob[t_idx + 1:] * centros_bins[t_idx + 1:]) / w1)

        var_b = w0 * w1 * ((mu0 - mu1) ** 2)
        varianza_entre_clases[t_idx] = var_b

        if var_b > mejor_var:
            mejor_var = var_b
            umbral_optimo = float(bordes_bins[t_idx + 1])

    if invertir:
        mascara = (img < umbral_optimo).astype(np.uint8)
    else:
        mascara = (img >= umbral_optimo).astype(np.uint8)

    return {
        'umbral': umbral_optimo,
        'varianza_maxima': mejor_var,
        'varianza_entre_clases': varianza_entre_clases,
        'centros_bins': centros_bins,
        'histograma': hist,
        'bordes_bins': bordes_bins,
        'mascara_binaria': mascara
    }
