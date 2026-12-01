"""
Módulo 10: Morfología Matemática Binaria y Elementos Estructurales (From Scratch).
Implementación conjuntista de Erosión, Dilatación, Apertura y Cierre mediante
traslaciones explícitas sobre la matriz binaria en NumPy puro.
"""

import numpy as np


def crear_elemento_estructural(forma: str = 'disco', tamano: int = 5) -> np.ndarray:
    """
    Genera un elemento estructural binario cuadrado NxN (N impar).
    Formas soportadas:
        - 'cuadrado': Vecindad completa NxN.
        - 'disco': Bola euclidiana (x^2 + y^2 <= r^2).
        - 'rombo': Bola Manhattan L1 (|x| + |y| <= r).
        - 'cruz': Ejes cardinales (x == 0 o y == 0).
        - 'linea_horizontal': Segmento horizontal central.
        - 'linea_vertical': Segmento vertical central.
    """
    if tamano % 2 == 0 or tamano < 1:
        raise ValueError("El tamaño del elemento estructural debe ser un entero impar positivo.")

    radio = tamano // 2
    y, x = np.mgrid[-radio:radio + 1, -radio:radio + 1]
    forma_norm = forma.lower().strip()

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
    """
    A = (imagen_binaria.copy() > 0)
    B = (elemento_estructural > 0)
    H, W = A.shape
    Kh, Kw = B.shape
    if Kh % 2 == 0 or Kw % 2 == 0:
        raise ValueError("El elemento estructural debe tener dimensiones impares.")

    ph, pw = Kh // 2, Kw // 2
    pad = np.zeros((H + 2 * ph, W + 2 * pw), dtype=bool)
    pad[ph:ph + H, pw:pw + W] = A

    resultado = np.ones((H, W), dtype=bool)
    ys, xs = np.where(B)
    for dy, dx in zip(ys, xs):
        resultado &= pad[dy:dy + H, dx:dx + W]

    return resultado.astype(np.uint8)


def dilatacion_binaria(imagen_binaria: np.ndarray, elemento_estructural: np.ndarray) -> np.ndarray:
    """
    Dilatación morfológica binaria A (+) B por unión conjuntista de traslaciones
    del elemento estructural reflejado B_hat.
    """
    A = (imagen_binaria.copy() > 0)
    B_ref = np.flipud(np.fliplr(elemento_estructural > 0))
    H, W = A.shape
    Kh, Kw = B_ref.shape
    if Kh % 2 == 0 or Kw % 2 == 0:
        raise ValueError("El elemento estructural debe tener dimensiones impares.")

    ph, pw = Kh // 2, Kw // 2
    pad = np.zeros((H + 2 * ph, W + 2 * pw), dtype=bool)
    pad[ph:ph + H, pw:pw + W] = A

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
