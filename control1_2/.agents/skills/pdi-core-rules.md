---
name: pdi-core-rules
description: Reglas estrictas de programación desde cero (from scratch), manejo de memoria y prohibición de librerías de alto nivel para Procesamiento Digital de Imágenes (Control 1 y Control 2).
---

# Reglas de Implementación PDI (From Scratch)

Al generar código en Python para este proyecto (`src/` y `notebooks/`), debes cumplir sin excepción las siguientes reglas:

1. **Restricción Absoluta de Librerías Caja Negra:**
   - PROHIBIDO importar o usar `cv2` (OpenCV), `skimage` (scikit-image), `scipy.ndimage` o `scipy.stats`.
   - Todo algoritmo debe implementarse explícitamente usando ciclos `for`, colas/heaps estándar (`collections.deque`, `heapq`) o álgebra de matrices base con `numpy`.

2. **Protección de Datos de Entrada (Paso por Valor):**
   - En Python/NumPy, la asignación `img_nueva = img_original` hace paso por referencia y destruye los datos de entrada.
   - SIEMPRE debes clonar la matriz antes de operarla usando `img_nueva = img_original.copy()` (y `copy.deepcopy()` para datasets DICOM).

3. **Motor de Convolución Manual (`convolucion`):**
   - Recibe `(imagen, kernel, recuperar_bordes=True)` con kernel cuadrado impar $N \times N$.
   - Aplica *padding* espejo de grosor $\lfloor N/2 \rfloor$ si `recuperar_bordes=True`, invierte el kernel espacialmente (`np.flipud(np.fliplr(kernel))`), ejecuta 4 ciclos `for` anidados explícitos y trunca con `np.floor()`.

4. **Fórmulas Exactas de Espacios de Color (Solo Imágenes Planas):**
   - **Gris:** `0.299*R + 0.5876*G + 0.114*B`.
   - **YUV:** `Y = 0.299*R + 0.5876*G + 0.114*B`, `U = -0.147*R - 0.289*G + 0.436*B`, `V = 0.615*R - 0.515*G - 0.100*B`.
   - **HSV:** Función a trozos por píxel con `H` en `[0°, 360°]`, `S` en `[0, 1]` y `V = max(r, g, b)`.

5. **Algoritmos del Control 2 (Módulos 8 a 12 — From Scratch):**
   - **Canny (`modulo8_canny.py`):** Cuantización en `{0°, 45°, 90°, 135°}`, supresión de no-máximos (NMS) y seguimiento por histéresis en vecindad-8 mediante `collections.deque` (BFS).
   - **Otsu (`modulo9_otsu.py`):** Búsqueda sobre el histograma en rango físico real maximizando $\sigma_B^2(t)$, soportando `mascara_valida` para excluir fondo aéreo e `invertir` para objetos oscuros sobre fondo claro.
   - **Morfología Binaria (`modulo10_morphology.py`):** Erosión, dilatación, apertura y cierre definidos por traslaciones conjuntistas sobre elementos estructurales (`cuadrado`, `disco`, `rombo`, `cruz`, `linea_horizontal`, `linea_vertical`).
   - **Watershed (`modulo11_watershed.py`):** Etiquetado de componentes conectados en vecindad-8 por BFS manual e inundación por prioridad (`heapq`) sobre el gradiente de Sobel, trazando diques (`-1`) entre cuencas distintas.
   - **MPEG-7 EHD (`modulo12_edge_histogram.py`):** Partición espacial `4x4` (16 bloques), evaluación de los 5 filtros `2x2` sobre sub-bloques disjuntos generando un descriptor de `16 x 5 = 80` características.

6. **Continuidad y Tono Académico en Notebooks:**
   - No sobrescribir `notebooks/Control_1_PDI.ipynb` con `generate_notebook.py`. Mantener el pipeline integrado en `notebooks/Control_2_PDI.ipynb`.
   - Redactar las celdas Markdown de los notebooks con tono técnico-científico universitario, sin meta-referencias a prompts ni instrucciones internas.
