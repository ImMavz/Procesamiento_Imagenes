"""
Módulo 11: Segmentación Topográfica por Watershed Basado en Marcadores (From Scratch).
Incluye etiquetado manual de componentes conectados en vecindad-8 (BFS),
construcción de marcadores internos/externos e inundación por prioridad topográfica.
"""

import heapq
from collections import deque
import numpy as np
from src.modulo10_morphology import erosion_binaria, dilatacion_binaria


def etiquetar_componentes_conectados(mascara_binaria: np.ndarray,
                                     area_minima: int = 1) -> tuple[np.ndarray, int]:
    """
    Etiqueta componentes conectados en vecindad-8 mediante búsqueda en anchura (BFS).
    Filtra regiones espurias con área menor que `area_minima`.
    Retorna matriz de etiquetas {0, 1, ..., N} y conteo total N.
    """
    img = (mascara_binaria.copy() > 0)
    H, W = img.shape
    etiquetas = np.zeros((H, W), dtype=np.int32)
    vecinos_8 = [(-1, -1), (-1, 0), (-1, 1),
                 (0, -1),           (0, 1),
                 (1, -1),  (1, 0),  (1, 1)]

    etiqueta_actual = 0
    visitado = np.zeros((H, W), dtype=bool)

    for i in range(H):
        for j in range(W):
            if img[i, j] and not visitado[i, j]:
                cola = deque([(i, j)])
                visitado[i, j] = True
                pixeles_comp = [(i, j)]

                while cola:
                    r, c = cola.popleft()
                    for dr, dc in vecinos_8:
                        nr, nc = r + dr, c + dc
                        if 0 <= nr < H and 0 <= nc < W and img[nr, nc] and not visitado[nr, nc]:
                            visitado[nr, nc] = True
                            cola.append((nr, nc))
                            pixeles_comp.append((nr, nc))

                if len(pixeles_comp) >= area_minima:
                    etiqueta_actual += 1
                    for pr, pc in pixeles_comp:
                        etiquetas[pr, pc] = etiqueta_actual

    return etiquetas, etiqueta_actual


def construir_marcadores_watershed(mascara_limpia: np.ndarray,
                                   se_erosion: np.ndarray,
                                   se_dilatacion: np.ndarray,
                                   area_minima_fg: int = 30,
                                   mascara_fondo_base: np.ndarray = None) -> dict:
    """
    Genera el mapa de marcadores para Watershed combinando:
    - Fondo seguro (etiqueta = 1): complemento de la dilatación morfológica de `mascara_fondo_base`
      (si se provee, p. ej. máscara completa cabeza/aire en RM) o de `mascara_limpia`.
    - Regiones internas seguras (etiquetas >= 2): componentes conectados de la erosión de `mascara_limpia`.
    - Zona desconocida (etiqueta = 0): región de transición donde inundará Watershed.
    """
    mask_fg = (mascara_limpia.copy() > 0).astype(np.uint8)
    mask_bg_src = (mascara_fondo_base.copy() > 0).astype(np.uint8) if mascara_fondo_base is not None else mask_fg
    fondo_dilatado = dilatacion_binaria(mask_bg_src, se_dilatacion)
    fondo_seguro = (1 - fondo_dilatado).astype(np.uint8)
    frente_seguro = erosion_binaria(mask_fg, se_erosion)

    comp_fg, num_obj = etiquetar_componentes_conectados(frente_seguro, area_minima=area_minima_fg)

    marcadores = np.zeros(mask_fg.shape, dtype=np.int32)
    marcadores[fondo_seguro == 1] = 1
    marcadores[comp_fg > 0] = comp_fg[comp_fg > 0] + 1

    zona_desconocida = (marcadores == 0).astype(np.uint8)

    return {
        'marcadores': marcadores,
        'fondo_seguro': fondo_seguro,
        'frente_seguro': frente_seguro,
        'zona_desconocida': zona_desconocida,
        'num_objetos': num_obj
    }


def transformada_distancia_morfologica(mascara_binaria: np.ndarray,
                                       se: np.ndarray) -> np.ndarray:
    """
    Calcula la transformada de distancia discreta desde cero mediante erosiones
    morfológicas sucesivas: cada píxel almacena cuántas erosiones soporta antes
    de desaparecer, aislando los núcleos profundos de regiones que se tocan.
    """
    actual = (mascara_binaria.copy() > 0).astype(np.uint8)
    distancia = np.zeros(actual.shape, dtype=np.int32)
    while np.any(actual):
        distancia += actual
        actual = erosion_binaria(actual, se)
    return distancia


def construir_marcadores_watershed_multiclase(mascaras_clases: list[tuple[np.ndarray, int, int]],
                                              se_distancia: np.ndarray,
                                              mascara_fondo_base: np.ndarray,
                                              se_dilatacion_fondo: np.ndarray) -> dict:
    """
    Construye marcadores Watershed combinando múltiples clases tisulares (p. ej.
    sustancia blanca/brillante + sustancia gris/corteza en RM T1) separadas
    mediante transformada de distancia morfológica.

    Parámetros:
        mascaras_clases: Lista de tuplas (mascara_binaria, dist_minima, area_minima).
        se_distancia: Elemento estructural usado en las erosiones sucesivas.
        mascara_fondo_base: Máscara envolvente del objeto global (p. ej. cabeza completa).
        se_dilatacion_fondo: Elemento estructural para alejar el fondo seguro.
    """
    mask_bg_src = (mascara_fondo_base.copy() > 0).astype(np.uint8)
    fondo_dilatado = dilatacion_binaria(mask_bg_src, se_dilatacion_fondo)
    fondo_seguro = (1 - fondo_dilatado).astype(np.uint8)

    marcadores = np.zeros(mask_bg_src.shape, dtype=np.int32)
    marcadores[fondo_seguro == 1] = 1

    frente_seguro = np.zeros(mask_bg_src.shape, dtype=np.uint8)
    siguiente_etiqueta = 2
    total_objetos = 0

    for mascara_c, dist_min, area_min in mascaras_clases:
        dist = transformada_distancia_morfologica(mascara_c, se_distancia)
        nucleos = ((dist >= dist_min) & (frente_seguro == 0) & (fondo_seguro == 0)).astype(np.uint8)
        comp, n_comp = etiquetar_componentes_conectados(nucleos, area_minima=area_min)
        if n_comp > 0:
            activos = (comp > 0)
            marcadores[activos] = comp[activos] + (siguiente_etiqueta - 1)
            frente_seguro[activos] = 1
            siguiente_etiqueta += n_comp
            total_objetos += n_comp

    zona_desconocida = (marcadores == 0).astype(np.uint8)
    return {
        'marcadores': marcadores,
        'fondo_seguro': fondo_seguro,
        'frente_seguro': frente_seguro,
        'zona_desconocida': zona_desconocida,
        'num_objetos': total_objetos
    }


def watershed_por_marcadores(superficie_gradiente: np.ndarray,
                             marcadores: np.ndarray) -> dict:
    """
    Algoritmo topográfico de Watershed basado en marcadores (inundación por niveles
    mediante cola de prioridad min-heap sobre la magnitud del gradiente).

    Convención de etiquetas en la salida:
        -1 : Línea divisoria de aguas (watershed dam / frontera entre cuencas).
         1 : Cuenca del fondo seguro.
        >=2: Cuencas de los objetos / estructuras segmentadas.
    """
    grad = superficie_gradiente.copy().astype(np.float64)
    etiquetas = marcadores.copy().astype(np.int32)
    H, W = grad.shape

    vecinos_8 = [(-1, -1), (-1, 0), (-1, 1),
                 (0, -1),           (0, 1),
                 (1, -1),  (1, 0),  (1, 1)]

    en_cola = (etiquetas > 0)
    heap = []
    contador = 0

    # Inicializar la frontera de inundación con píxeles desconocidos adyacentes a marcadores
    ys, xs = np.where(etiquetas > 0)
    for r, c in zip(ys, xs):
        r_i, c_i = int(r), int(c)
        for dr, dc in vecinos_8:
            nr, nc = r_i + dr, c_i + dc
            if 0 <= nr < H and 0 <= nc < W and not en_cola[nr, nc]:
                en_cola[nr, nc] = True
                heapq.heappush(heap, (grad[nr, nc], contador, nr, nc))
                contador += 1

    while heap:
        _, _, r, c = heapq.heappop(heap)

        etiqueta_vecina = 0
        es_dique = False

        for dr, dc in vecinos_8:
            nr, nc = r + dr, c + dc
            if 0 <= nr < H and 0 <= nc < W:
                lbl = etiquetas[nr, nc]
                if lbl > 0:
                    if etiqueta_vecina == 0:
                        etiqueta_vecina = lbl
                    elif lbl != etiqueta_vecina:
                        es_dique = True
                        break

        if es_dique:
            etiquetas[r, c] = -1
        elif etiqueta_vecina > 0:
            etiquetas[r, c] = etiqueta_vecina

        # Expandir la frontera de exploración a vecinos aún no visitados
        for dr, dc in vecinos_8:
            nr, nc = r + dr, c + dc
            if 0 <= nr < H and 0 <= nc < W and not en_cola[nr, nc]:
                en_cola[nr, nc] = True
                heapq.heappush(heap, (grad[nr, nc], contador, nr, nc))
                contador += 1

    bordes_watershed = (etiquetas == -1).astype(np.uint8)
    etiquetas_positivas = np.unique(etiquetas[etiquetas > 1])

    return {
        'etiquetas': etiquetas,
        'bordes_watershed': bordes_watershed,
        'num_regiones_fg': int(len(etiquetas_positivas))
    }
