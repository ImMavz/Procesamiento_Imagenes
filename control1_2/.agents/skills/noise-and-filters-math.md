---
name: noise-and-filters-math
description: Formulación matemática exacta para modelamiento de ruido, normalización gaussiana, detección de bordes (Sobel, Laplaciano, Varianza, Canny), Otsu, Morfología Binaria, Watershed y descriptor MPEG-7 EHD.
---

# Matemática de Ruido, Filtrado, Segmentación y Descriptores

1. **Modelamiento Estadístico del Ruido en ROI Homogénea (NumPy Puro):**
   - Extraer submatriz homogénea libre de bordes (`[0:50, 0:50]` en Plana/TAC; `[0:20, 0:20]` de aire en RM).
   - Calcular con NumPy puro (`np.mean`, `np.var(..., ddof=1)`, `np.std(..., ddof=1)`), asimetría $\gamma_1 = E[Z^3]$ y curtosis de Fisher $\gamma_2 = E[Z^4] - 3$.
   - Distribuciones teóricas por hardware: Cámara óptica $\to$ **Gaussiana**, RM en fondo de aire $\to$ **Rayleigh** ($M=\sqrt{I^2+Q^2}$), TAC $\to$ **Poisson / T.L.C.** (conteo cuántico de fotones).

2. **Filtros de Paso Bajo y Paso Alto (Módulos 5 a 7):**
   - **Gaussiano 2D:** $G(x,y) = \frac{1}{2\pi\sigma^2}\exp\left(-\frac{x^2+y^2}{2\sigma^2}\right)$, normalizado obligatoriamente por `np.sum(kernel)`.
   - **Sobel:** $M = \lfloor\sqrt{G_x^2 + G_y^2}\rfloor$, $\theta = \text{arctan2}(G_y, G_x) \bmod 360^\circ$.
   - **Laplaciano:** `4_vecinos` (centro `-4`), `8_vecinos` (centro `-8`) y paramétrico $\frac{1}{1+\alpha}$ ($\alpha \in [0, 1]$).
   - **Varianza Local:** Ventana $3\times 3$ sin convolución sobre imagen suavizada, con normalización min-max a `[0, 255]` en `Control_1_PDI.ipynb` / `Control_2_PDI.ipynb` (y sigmoidal $1 - \frac{1}{1+\sigma^2}$ en `src/modulo7_variance_operator.py`).

3. **Detector de Bordes de Canny (Módulo 8):**
   - Cuantización de $\theta \bmod 180^\circ$ en $\{0^\circ, 45^\circ, 90^\circ, 135^\circ\}$.
   - Supresión de No-Máximos (NMS) comparando con los dos vecinos colineales al gradiente.
   - Histéresis por doble umbral $(T_{\text{bajo}}, T_{\text{alto}})$ conectando bordes débiles en vecindad-8 a bordes fuertes mediante BFS.

4. **Umbralización Automática de Otsu (Módulo 9):**
   - Maximizar la varianza entre clases sobre candidatos $t$:
     $$\sigma_B^2(t) = w_0(t)\,w_1(t)\,\big(\mu_0(t) - \mu_1(t)\big)^2$$

5. **Morfología Matemática Binaria (Módulo 10):**
   - Erosión: $A \ominus B = \bigcap_{b \in B} (A)_{-b}$; Dilatación: $A \oplus B = \bigcup_{b \in \hat{B}} (A)_{b}$.
   - Apertura: $A \circ B = (A \ominus B) \oplus B$; Cierre: $A \bullet B = (A \oplus B) \ominus B$.
   - Elementos estructurales: `cuadrado`, `disco`, `rombo`, `cruz`, `linea_horizontal`, `linea_vertical`.

6. **Watershed Topográfico Basado en Marcadores (Módulo 11):**
   - Superficie de relieve: magnitud del gradiente de Sobel $|\nabla I|$.
   - Marcadores: fondo seguro (`etiqueta = 1`) + componentes conectados BFS en vecindad-8 de la erosión (`etiquetas >= 2`) + zona desconocida (`0`).
   - Inundación por cola de prioridad ascendente (`heapq`) generando diques (`-1`) donde confluyen cuencas distintas.

7. **Descriptor MPEG-7 Edge Histogram (Módulo 12):**
   - Cuadrícula $4 \times 4 = 16$ bloques, sub-bloques $2 \times 2$, 5 filtros direccionales (`Vertical 90°`, `Horizontal 0°`, `Diagonal 45°`, `Diagonal 135°`, `No Orientado`), umbral $T_{\text{edge}}$, produciendo un vector de $16 \times 5 = 80$ características.
