"""
Módulo 10: Morfología Matemática Binaria y Elementos Estructurales (From Scratch).
Implementación conjuntista de Erosión, Dilatación, Apertura y Cierre mediante
traslaciones explícitas sobre la matriz binaria en NumPy puro.
"""

from collections import deque
import numpy as np


def crear_elemento_estructural(forma: str = '3x3', tamano: int | tuple[int, int] = 3) -> np.ndarray:
    """
    Genera un elemento estructural binario de dimensiones positivas (cuadrado o rectangular,
    pares o impares).
    Formas compactas soportadas (máx. dimensión 5):
        - '3x1': Segmento vertical 3x1.
        - '1x3': Segmento horizontal 1x3.
        - '2x2': Diagonal de unos 2x2.
        - '3x3': Cruz isotrópica 3x3 (4-vecinos + centro, peso 5).
        - '4x4': Estrella de 4 puntas 4x4 (peso 12).
        - '5x5': Rombo 5x5 (|x| + |y| <= 2, peso 13).
    Formas clásicas NxN soportadas:
        - 'cuadrado', 'disco', 'rombo', 'cruz', 'linea_horizontal', 'linea_vertical'.
    """
    forma_norm = forma.lower().strip()
    predefinidos = {
        '3x1': np.ones((3, 1), dtype=np.uint8),
        '1x3': np.ones((1, 3), dtype=np.uint8),
        '2x2': np.array([
            [1, 0],
            [0, 1]
        ], dtype=np.uint8),
        '3x3': np.array([
            [0, 1, 0],
            [1, 1, 1],
            [0, 1, 0]
        ], dtype=np.uint8),
        '4x4': np.array([
            [0, 1, 1, 0],
            [1, 1, 1, 1],
            [1, 1, 1, 1],
            [0, 1, 1, 0]
        ], dtype=np.uint8),
        '5x5': np.array([
            [0, 0, 1, 0, 0],
            [0, 1, 1, 1, 0],
            [1, 1, 1, 1, 1],
            [0, 1, 1, 1, 0],
            [0, 0, 1, 0, 0]
        ], dtype=np.uint8),
    }
    if forma_norm in predefinidos:
        return predefinidos[forma_norm].copy()

    if isinstance(tamano, tuple):
        kh, kw = tamano
        if kh % 2 == 0 or kw % 2 == 0 or kh < 1 or kw < 1:
            raise ValueError("Las dimensiones del elemento estructural deben ser enteros impares positivos.")
        if forma_norm == 'cuadrado':
            return np.ones((kh, kw), dtype=np.uint8)
        raise ValueError(f"Forma '{forma}' no soporta dimensiones rectangulares; use 'cuadrado'.")

    if tamano % 2 == 0 or tamano < 1:
        raise ValueError("El tamaño del elemento estructural debe ser un entero impar positivo.")

    radio = tamano // 2
    y, x = np.mgrid[-radio:radio + 1, -radio:radio + 1]

    if forma_norm == 'cuadrado':
        se = np.ones((tamano, tamano), dtype=np.uint8)
    elif forma_norm == 'disco':
        se = ((x ** 2 + y ** 2) <= (radio ** 2)).astype(np.uint8)
    elif forma_norm == 'rombo':
        se = ((np.abs(x) + np.abs(y)) <= radio).astype(np.uint8)
    elif forma_norm == 'cruz':
        se = ((x == 0) | (y == 0)).astype(np.uint8)
    elif forma_norm == 'linea_horizontal':
        se = (y == 0).astype(np.uint8)
    elif forma_norm == 'linea_vertical':
        se = (x == 0).astype(np.uint8)
    else:
        raise ValueError(f"Forma de elemento estructural no reconocida: {forma}")

    return se


def erosion_binaria(imagen_binaria: np.ndarray, elemento_estructural: np.ndarray) -> np.ndarray:
    """
    Erosión morfológica binaria A (-) B por intersección conjuntista de traslaciones:
    un píxel es 1 si y solo si todo el elemento estructural B cabe contenido en A.
    Soporta dimensiones pares e impares mediante anclaje en (Kh // 2, Kw // 2).
    """
    A = (imagen_binaria.copy() > 0)
    B = (elemento_estructural > 0)
    H, W = A.shape
    Kh, Kw = B.shape
    if Kh < 1 or Kw < 1:
        raise ValueError("El elemento estructural debe tener dimensiones positivas.")

    oh, ow = Kh // 2, Kw // 2
    pad = np.zeros((H + Kh - 1, W + Kw - 1), dtype=bool)
    pad[oh:oh + H, ow:ow + W] = A

    resultado = np.ones((H, W), dtype=bool)
    ys, xs = np.where(B)
    for dy, dx in zip(ys, xs):
        resultado &= pad[dy:dy + H, dx:dx + W]

    return resultado.astype(np.uint8)


def dilatacion_binaria(imagen_binaria: np.ndarray, elemento_estructural: np.ndarray) -> np.ndarray:
    """
    Dilatación morfológica binaria A (+) B por unión conjuntista de traslaciones
    del elemento estructural reflejado B_hat, manteniendo el anclaje dual sin desplazamiento.
    """
    A = (imagen_binaria.copy() > 0)
    B_ref = np.flipud(np.fliplr(elemento_estructural > 0))
    H, W = A.shape
    Kh, Kw = B_ref.shape
    if Kh < 1 or Kw < 1:
        raise ValueError("El elemento estructural debe tener dimensiones positivas.")

    oh_ref = Kh - 1 - (Kh // 2)
    ow_ref = Kw - 1 - (Kw // 2)
    pad = np.zeros((H + Kh - 1, W + Kw - 1), dtype=bool)
    pad[oh_ref:oh_ref + H, ow_ref:ow_ref + W] = A

    resultado = np.zeros((H, W), dtype=bool)
    ys, xs = np.where(B_ref)
    for dy, dx in zip(ys, xs):
        resultado |= pad[dy:dy + H, dx:dx + W]

    return resultado.astype(np.uint8)


def apertura_binaria(imagen_binaria: np.ndarray, elemento_estructural: np.ndarray) -> np.ndarray:
    """Apertura morfológica: Erosión seguida de Dilatación (A o B = (A (-) B) (+) B)."""
    erosionada = erosion_binaria(imagen_binaria, elemento_estructural)
    return dilatacion_binaria(erosionada, elemento_estructural)


def cierre_binario(imagen_binaria: np.ndarray, elemento_estructural: np.ndarray) -> np.ndarray:
    """Cierre morfológico: Dilatación seguida de Erosión (A • B = (A (+) B) (-) B)."""
    dilatada = dilatacion_binaria(imagen_binaria, elemento_estructural)
    return erosion_binaria(dilatada, elemento_estructural)


def rellenar_huecos_binarios(mascara_binaria: np.ndarray) -> np.ndarray:
    """
    Rellena el interior de contornos binarios cerrados mediante búsqueda en anchura (BFS)
    desde el borde exterior de la imagen (flood-fill morfológico en vecindad-4).
    """
    m = (mascara_binaria.copy() > 0)
    H, W = m.shape
    externo = np.zeros((H, W), dtype=bool)
    cola = deque()

    for r in range(H):
        for c in (0, W - 1):
            if not m[r, c] and not externo[r, c]:
                externo[r, c] = True
                cola.append((r, c))
    for c in range(W):
        for r in (0, H - 1):
            if not m[r, c] and not externo[r, c]:
                externo[r, c] = True
                cola.append((r, c))

    while cola:
        r, c = cola.popleft()
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = r + dr, c + dc
            if 0 <= nr < H and 0 <= nc < W and not m[nr, nc] and not externo[nr, nc]:
                externo[nr, nc] = True
                cola.append((nr, nc))

    return (~externo).astype(np.uint8)


def cerrar_y_rellenar_contorno(mascara_binaria: np.ndarray,
                               elemento_estructural: np.ndarray,
                               pasos: int = 8) -> np.ndarray:
    """
    Cierra pequeñas brechas de un contorno binario mediante `pasos` dilataciones sucesivas,
    rellena su interior por BFS desde el borde externo y aplica `pasos` erosiones para
    restaurar exactamente la silueta sólida original sin capturar sombras del fondo.
    """
    m = (mascara_binaria.copy() > 0).astype(np.uint8)
    for _ in range(pasos):
        m = dilatacion_binaria(m, elemento_estructural)
    m = rellenar_huecos_binarios(m)
    for _ in range(pasos):
        m = erosion_binaria(m, elemento_estructural)
    return m
