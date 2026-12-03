# GUÍA MAESTRA DEL PROYECTO: PROCESAMIENTO DIGITAL DE IMÁGENES (PDI) — CONTROL 1 Y CONTROL 2
**Especialidad:** Visión por Computador, Procesamiento Matricial e Imágenes Médicas (DICOM / NIfTI)  
**Autores:** Juan D. Cuéllar López | Samuel Escobar Rivera | Joseph Herrera Libreros | Kevin A. Lorza Ramírez  
**Notebooks Principales:** [Control_1_PDI.ipynb](notebooks/Control_1_PDI.ipynb) (Control 1) y [Control_2_PDI.ipynb](notebooks/Control_2_PDI.ipynb) (Pipeline Integrado Control 1 + Control 2, sustentación: **jueves 3 de diciembre de 2026**)

---

# TABLA DE CONTENIDOS
1. [Introducción: Visión del Pipeline Integrado y Principios de Diseño](#1-introducción-visión-del-pipeline-integrado-y-principios-de-diseño)
2. [Las Tres Modalidades de Trabajo: Física, Rangos y Metadatos](#2-las-tres-modalidades-de-trabajo-física-rangos-y-metadatos)
3. [Módulo 1: Carga, Exploración de Headers Físicos y Anonimización Clínica](#3-módulo-1-carga-exploración-de-headers-físicos-y-anonimización-clínica)
4. [Módulo 2: Descomposición Espectral y Espacios de Color (Exclusivo Imagen Plana)](#4-módulo-2-descomposición-espectral-y-espacios-de-color-exclusivo-imagen-plana)
5. [Módulo 3: Histograma, Curva CDF y Ecualización de Contraste](#5-módulo-3-histograma-curva-cdf-y-ecualización-de-contraste)
6. [Módulo 4: Modelamiento Estocástico del Ruido por ROI (NumPy Puro)](#6-módulo-4-modelamiento-estocástico-del-ruido-por-roi-numpy-puro)
7. [Módulo 5: Motor de Convolución 2D y Filtros de Paso Bajo (Suavizado)](#7-módulo-5-motor-de-convolución-2d-y-filtros-de-paso-bajo-suavizado)
8. [Módulo 6: Filtros Diferenciales de Paso Alto (Sobel y Laplaciano)](#8-módulo-6-filtros-diferenciales-de-paso-alto-sobel-y-laplaciano)
9. [Módulo 7: Operador Estadístico Basado en la Varianza Local](#9-módulo-7-operador-estadístico-basado-en-la-varianza-local)
10. [Módulo 8 (Control 2): Detector de Bordes de Canny Completo](#10-módulo-8-control-2-detector-de-bordes-de-canny-completo)
11. [Módulo 9 (Control 2): Umbralización Automática de Otsu](#11-módulo-9-control-2-umbralización-automática-de-otsu)
12. [Módulo 10 (Control 2): Operaciones Morfológicas Binarias y Elementos Estructurales](#12-módulo-10-control-2-operaciones-morfológicas-binarias-y-elementos-estructurales)
13. [Módulo 11 (Control 2): Segmentación Topográfica por Watershed Basado en Marcadores](#13-módulo-11-control-2-segmentación-topográfica-por-watershed-basado-en-marcadores)
14. [Módulo 12 (Control 2): Descriptor de Histograma de Bordes — Estándar MPEG-7](#14-módulo-12-control-2-descriptor-de-histograma-de-bordes--estándar-mpeg-7)
15. [Banco de Preguntas y Respuestas para Sustentación Oral (Control 1 y Control 2)](#15-banco-de-preguntas-y-respuestas-para-sustentación-oral-control-1-y-control-2)
16. [Estructura de Archivos y Guía de Ejecución](#16-estructura-de-archivos-y-guía-de-ejecución)

---

# 1. Introducción: Visión del Pipeline Integrado y Principios de Diseño

El proyecto implementa de extremo a extremo un pipeline de Procesamiento Digital de Imágenes (**Módulos 1 al 12**) cuyo propósito final es la extracción robusta de contornos, limpieza geométrica, segmentación anatómica/estructural y descripción direccional de bordes sobre **datos crudos (*raw data*)**.

### Principios Fundamentales de Implementación
1. **Programación algorítmica desde cero (*from scratch*):** Todo procesamiento (espacios de color, histogramas, CDF, momentos, convolución 2D, filtros, Canny, Otsu, morfología binaria, Watershed y MPEG-7 EHD) está construido explícitamente con `numpy`, ciclos `for`, `collections.deque` y `heapq`, sin librerías caja negra (`cv2`, `skimage`, `scipy.ndimage`, `scipy.stats`).
2. **Inmutabilidad (Paso por valor):** Las matrices de entrada se protegen clonándolas con `.copy()` (y `copy.deepcopy()` para datasets DICOM).
3. **Preservación del rango dinámico físico:** Los cálculos en Resonancia Magnética (`16-bit`) y Tomografía Computarizada (`Unidades Hounsfield`) se realizan íntegramente en `float64` nativo, dejando el escalado visual únicamente a `plt.imshow()`.
4. **Secuencialidad estricta de filtrado:** Toda extracción de bordes (Sobel, Laplaciano, Varianza, Canny) y umbralización/segmentación (Otsu, Morfología, Watershed) opera sobre las imágenes previamente suavizadas (`plana_gauss`, `rmi_gauss`, `tac_gauss`).

---

# 2. Las Tres Modalidades de Trabajo: Física, Rangos y Metadatos

| Propiedad | 1. Imagen Plana (`imagenes/ImagenPlana/imagen.jpg`) | 2. Resonancia Magnética (`P08_S13.0_t1_mprage_sag_p2_iso.nii`) | 3. Tomografía Computarizada (`1.3.6.1.4.1.5962...dcm`) |
| :--- | :--- | :--- | :--- |
| **Principio Físico** | Fotones de luz visible reflejados (escena nocturna terreno vs. cielo estrellado). | Relajación longitudinal de espines nucleares $^1\text{H}$ ($T_1$ MPRAGE) bajo campo magnético y RF. | Coeficiente lineal de atenuación de Rayos X reconstruido por retroproyección filtrada. |
| **Sensor de Adquisición** | Sensor CMOS/CCD con filtro Bayer (R, G, B). | Antenas / Bobinas de RF en cuadratura ($I$ y $Q$). | Tubo de Rayos X giratorio y detectores cuánticos (`GE MEDICAL SYSTEMS`). |
| **Dimensiones en Pipeline** | `(600, 900, 3)` RGB $\to$ `(600, 900)` Canal `Y`. | Volumen `(120, 256, 256)` `int16`; corte sagital `#60` rotado $\to$ `(256, 256)`. | Corte axial craneal `(512, 512)` `16-bit` calibrado a HU. |
| **Tipo y Rango Crudo** | Enteros 8-bit `[0, 255]` (`Y`: `[1.12, 252.21]`). | 16-bit sin signo `[0.0, 657.0]` (sin unidades universales). | **Unidades Hounsfield (HU)**: `[-1024.0, +1774.0] HU`. |
| **Espaciamiento Físico** | Dominio discreto en píxeles. | `pixdim = (1.5, 0.9766, 0.9766)` mm. | `PixelSpacing = (0.3965, 0.3965)` mm; `SliceThickness = 2.441` mm. |
| **Ruido en ROI Homogénea** | **Gaussiano (Normal)** (térmico Johnson-Nyquist). | **Rayleigh** (magnitud en cuadratura $M=\sqrt{I^2+Q^2}$). | **Poisson / T.L.C.** (conteo cuántico de fotones). |

*(Nota de inventario de datos: la carpeta `imagenes/ImagenPlana/` conserva `luna.jpg` como archivo auxiliar no usado por el código actual, y `imagenes/RMI/` contiene un DICOM etiquetado internamente como `CT` de Siemens Healthineers que fue reemplazado por el volumen NIfTI real T1 MPRAGE).*

---

# 3. Módulo 1: Carga, Exploración de Headers Físicos y Anonimización Clínica
1. **Carga Plana (`PIL.Image`):** Descarta el canal alfa si la entrada es RGBA para garantizar una matriz RGB `(H, W, 3)`.
2. **Resonancia Magnética (`nibabel`):** Carga el volumen NIfTI en `float64`, extrae el corte sagital `#60` con `np.rot90`, documenta `pixdim` y verifica ausencia de valores negativos.
3. **Tomografía Computarizada (`pydicom`):** Lee `PixelSpacing`, `SliceThickness`, `RescaleSlope` (`1.0`) y `RescaleIntercept` (`-1024.0`), calibrando mediante:
   $$\text{HU} = \text{pixel\_array} \times \text{RescaleSlope} + \text{RescaleIntercept}$$
4. **Anonimización Clínica (HIPAA / DICOM PS 3.15):** Limpia con `""` los identificadores personales directos (`PatientName`, `PatientID`, `PatientBirthDate`, `PatientAddress`, `PatientTelephoneNumbers`, etc.), mientras **conserva** `PatientAge`, `InstitutionName` y `Manufacturer` por trazabilidad institucional, epidemiológica y radiométrica.

---

# 4. Módulo 2: Descomposición Espectral y Espacios de Color (Exclusivo Imagen Plana)
Se aplica **exclusivamente** a la imagen plana RGB (RM y TAC son matrices escalares univariadas sin cromaticidad):
1. **Canales RGB** desacoplados (`R`, `G`, `B`).
2. **Espacio YUV:**
   $$Y = 0.299R + 0.5876G + 0.114B, \quad U = -0.147R - 0.289G + 0.436B, \quad V = 0.615R - 0.515G - 0.100B$$
3. **Espacio HSV manual:** Evaluación a trozos con $H \in [0^\circ, 360^\circ]$, $S \in [0, 1]$ y $V = \max(r, g, b)$.
- **Canal seleccionado:** **Canal $Y$ (Luminancia)** (`[1.12, 252.21]`), por maximizar la energía estructural monocromática y la relación señal-ruido frente a las bandas cromáticas.

---

# 5. Módulo 3: Histograma, Curva CDF y Ecualización de Contraste
- **Histograma manual:** Discretización explícita con `np.floor` y conteo `np.add.at` sobre el rango nativo (`bins=128` en gráficas de análisis).
- **Curva CDF normalizada a $[0.0, 1.0]$ en notebooks** (y opción $[0\%, 100\%]$ + CLAHE manual $8\times 8$ en [src/modulo3_histogram_cdf.py](src/modulo3_histogram_cdf.py)):
  - **Percentil 80% ($P_{80}$) observado:** Plana $Y \le 111.51$, RM $\le 170.84$, TAC $\le 48.61\text{ HU}$.
- **Ecualización Global:** Demuestra el estiramiento de la CDF conservando el rango original y evidencia por qué el pico masivo de aire negro en RM y TAC satura los tejidos si no se trata localmente.

---

# 6. Módulo 4: Modelamiento Estocástico del Ruido por ROI (NumPy Puro)
Se extraen ROIs estrictamente homogéneas libres de bordes y se calculan los 4 momentos estadísticos usando exclusivamente NumPy (`np.mean`, `np.var(..., ddof=1)`, `np.std(..., ddof=1)`, asimetría y curtosis de Fisher):

| Modalidad | ROI (`Control_1_PDI.ipynb`) | Media ($\mu$) | Varianza ($\sigma^2$) | Std ($\sigma$) | Asimetría | Curtosis | Modelo Teórico Superpuesto |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **Plana (Y)** | `[0:50, 0:50]` ($N=2500$) | `90.722` | `38.409` | `6.197` | `3.523` | `27.878` | `pdf_gaussiana` |
| **RM (Aire)** | `[0:20, 0:20]` ($N=400$) | `0.410` | `0.243` | `0.492` | `0.365` | `-1.872` | `pdf_rayleigh` |
| **TAC (Aire HU)** | `[0:50, 0:50]` ($N=2500$) | `-1015.666` | `76.738` | `8.760` | `0.289` | `-1.511` | `pdf_poisson_continua` (T.L.C.) |

---

# 7. Módulo 5: Motor de Convolución 2D y Filtros de Paso Bajo (Suavizado)
- **`convolucion(imagen, kernel, recuperar_bordes=True)`:** Implementada con **4 ciclos `for` anidados**, rotación del kernel $180^\circ$ (`np.flipud(np.fliplr(kernel))`), padding espejo y truncamiento `np.floor()`.
  - Demostración en RM `(256, 256)` con kernel `5x5`: `recuperar_bordes=True` $\to$ `(256, 256)`; `recuperar_bordes=False` $\to$ `(252, 252)`.
- **Normalización Gaussiana:** División obligatoria por `np.sum(kernel)` para mantener ganancia unitaria ($1.0$) sin alterar calibraciones físicas.
- **Barrido de hiperparámetros:** Rejilla `3x3, 5x5, 7x7` $\times$ $\sigma \in \{0.5, 1.0, 2.0\}$ sobre `raw_rmi`.
- **Suavizado seleccionado para etapas posteriores:** **Gaussiano $5\times 5$, $\sigma=1.0$** (`plana_gauss`, `rmi_gauss`, `tac_gauss`), comparado en grilla `3x4` contra Promedio `3x3` y Mediana `3x3`.

---

# 8. Módulo 6: Filtros Diferenciales de Paso Alto (Sobel y Laplaciano)
Aplicados estrictamente sobre las imágenes suavizadas:
- **Sobel:** Kernels $K_h$ y $K_v$ $3\times 3$, calculando $G_x$, $G_y$, **Magnitud** $\lfloor\sqrt{G_x^2 + G_y^2}\rfloor$ y **Dirección** $\theta \in [0^\circ, 360^\circ)$.
- **Laplaciano:** Variantes `'4_vecinos'` (centro `-4`), `'8_vecinos'` (centro `-8`) y `'parametrico'` ($\alpha=0.5$).

---

# 9. Módulo 7: Operador Estadístico Basado en la Varianza Local
Implementado sin convolución sobre ventanas deslizantes $3\times 3$ en las imágenes suavizadas:
- En `Control_1_PDI.ipynb` / `Control_2_PDI.ipynb` normaliza linealmente la varianza local $\sigma^2$ al rango visual `[0, 255]` (`uint8`), evitando la saturación extrema de la función sigmoidal $R = 1 - \frac{1}{1+\sigma^2}$ (conservada en [src/modulo7_variance_operator.py](src/modulo7_variance_operator.py)).

---

# 10. Módulo 8 (Control 2): Detector de Bordes de Canny Completo
Implementado en [src/modulo8_canny.py](src/modulo8_canny.py) a partir de la magnitud y ángulo de Sobel del Módulo 6:
1. **Cuantización direccional (`cuantizar_direccion_gradiente`):** Discretiza $\theta \bmod 180^\circ$ en $\{0^\circ, 45^\circ, 90^\circ, 135^\circ\}$.
2. **Supresión de No-Máximos (`supresion_no_maximos`):** Conserva únicamente máximos locales a lo largo de la normal al borde, adelgazando las crestas a **1 píxel**.
3. **Umbralización con Histéresis (`umbralizacion_histeresis`):** Clasifica bordes fuertes ($\ge T_{\text{alto}}$) y débiles ($T_{\text{bajo}} \le M < T_{\text{alto}}$), conectando los débiles en vecindad-8 a bordes fuertes mediante cola **BFS** (`collections.deque`).

| Modalidad | Umbrales $(T_{\text{bajo}}, T_{\text{alto}})$ | Sobel $> 0$ (px) | NMS $> 0$ (px) | Fuertes (px) | Canny Final (px) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Plana (`Y`)** | `35.0 / 85.0` | `534,899` | `207,150` | `7,176` | `10,795` |
| **RM (16-bit)** | `120.0 / 320.0` | `54,439` | `18,643` | `3,928` | `6,715` |
| **TAC (HU)** | `200.0 / 650.0` | `248,479` | `63,062` | `9,711` | `11,604` |

---

# 11. Módulo 9 (Control 2): Umbralización Automática de Otsu
Implementado en [src/modulo9_otsu.py](src/modulo9_otsu.py) maximizando la varianza entre clases:
$$\sigma_B^2(t) = w_0(t)\,w_1(t)\,\big(\mu_0(t) - \mu_1(t)\big)^2$$

| Modalidad / Régimen | Bins | Umbral Óptimo $t^*$ | $\sigma_{B,\max}^2$ | % Píxeles Activos | Interpretación |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Plana (`invertir=True`)** | `256` | `66.63` | `1,680.42` | `46.16%` | Aísla silueta oscura de montaña/vegetación frente al cielo estrellado. |
| **RM Global** | `512` | `103.36` | `6,353.33` | `38.31%` | Separa la cabeza completa del aire externo. |
| **RM Sin Aire (`> 15`)** | `512` | `159.16` | `3,808.21` | `22.60%` | Resuelve estructuras cerebrales internas (cuerpo calloso, sustancia blanca, tronco, cerebelo). |
| **TAC Global** | `512` | `-387.36 HU` | `320,856.32` | `48.94%` | Separa el cráneo completo del aire exterior ($\approx -1000\text{ HU}$). |
| **TAC Sin Aire (`> -500 HU`)** | `512` | `410.70 HU` | `97,695.99` | `9.54%` | Aísla hueso cortical denso frente al parénquima cerebral blando. |

---

# 12. Módulo 10 (Control 2): Operaciones Morfológicas Binarias y Elementos Estructurales
Implementado en [src/modulo10_morphology.py](src/modulo10_morphology.py) mediante traslaciones conjuntistas explícitas:
- **Operadores:** `erosion_binaria` ($A \ominus B$), `dilatacion_binaria` ($A \oplus B$), `apertura_binaria` ($A \circ B$) y `cierre_binario` ($A \bullet B$).
- **Geometrías de elementos estructurales (`crear_elemento_estructural`):** `'cuadrado'`, `'disco'`, `'rombo'`, `'cruz'`, `'linea_horizontal'`, `'linea_vertical'`.
- **Secuencias óptimas seleccionadas:**
  - **Plana:** `Cierre (disco 5x5)` $\to$ `Apertura (disco 5x5)` (`249,291` $\to$ `245,381` px).
  - **RM (Tejidos):** `Apertura (disco 3x3)` $\to$ `Cierre (disco 3x3)` (`14,808` $\to$ `14,146` px).
  - **TAC (Óseo):** `Apertura (disco 3x3)` $\to$ `Cierre (disco 3x3)` (`25,011` $\to$ `24,961` px).

---

# 13. Módulo 11 (Control 2): Segmentación Topográfica por Watershed Basado en Marcadores
Implementado en [src/modulo11_watershed.py](src/modulo11_watershed.py):
1. **Superficie topográfica:** Magnitud del gradiente de Sobel (`sobel_*['Magnitud']`).
2. **Etiquetado manual BFS (`etiquetar_componentes_conectados`):** Conectividad-8 con filtrado por área mínima.
3. **Marcadores (`construir_marcadores_watershed`):** Fondo seguro (`1`), semillas internas (`>= 2`) y zona de transición (`0`). En RM se usa la envolvente craneal limpia (`mask_rmi_cabeza`) para definir el fondo exterior sin invadir la corteza.
4. **Inundación (`watershed_por_marcadores`):** Cola de prioridad (`heapq`) en orden ascendente de gradiente dibujando diques divisorios (`-1`) en las confluencias.

| Modalidad | Parámetros de Marcadores | Semillas FG / Cuencas | Zona Desconocida | Diques (`-1`) |
| :--- | :--- | :---: | :---: | :---: |
| **Plana** | Erosión `disco 5x5`, Dilatación `disco 9x9`, área mín `120` | `1` / `1` | `15,796 px` | `1,770 px` |
| **RM (Sagital #60)** | Erosión `disco 5x5`, Dilatación `disco 5x5` sobre cabeza, área mín `60` | `8` / `8` | `25,512 px` | `2,883 px` |
| **TAC (Axial HU)** | Erosión `disco 3x3`, Dilatación `disco 5x5`, área mín `80` | `17` / `17` | `12,115 px` | `5,320 px` |

---

# 14. Módulo 12 (Control 2): Descriptor de Histograma de Bordes — Estándar MPEG-7
Implementado en [src/modulo12_edge_histogram.py](src/modulo12_edge_histogram.py):
- Divide la imagen en una cuadrícula de **$4 \times 4 = 16$ bloques** y evalúa en sub-bloques disjuntos de $2 \times 2$ los **5 filtros direccionales estándar**: Vertical ($90^\circ$), Horizontal ($0^\circ$), Diagonal $45^\circ$, Diagonal $135^\circ$ y No Orientado (isotrópico), conformando un vector de **$16 \times 5 = 80$ características**.

| Modalidad | $T_{\text{edge}}$ Nativo | Dimensión | Bloque Máx. Actividad | Bloque Mín. Actividad | Totales `[V \| H \| D45 \| D135 \| Iso]` |
| :--- | :---: | :---: | :--- | :--- | :--- |
| **Plana (`Y`)** | `18.0` | `80` | `B5` (`2,421` bordes, tallos sobre cielo) | `B12` (`0` bordes, sombra uniforme) | `1603 \| 1439 \| 1031 \| 1003 \| 169` |
| **RM (16-bit)** | `45.0` | `80` | `B10` (`474` bordes, macizo/base cráneo) | `B3` (`1` borde, aire exterior) | `1471 \| 958 \| 813 \| 826 \| 188` |
| **TAC (HU)** | `120.0 HU` | `80` | `B10` (`1,450` bordes, peñasco/mastoideas) | `B12` (`75` bordes, aire exterior) | `3624 \| 2401 \| 2922 \| 2936 \| 56` |

---

# 15. Banco de Preguntas y Respuestas para Sustentación Oral (Control 1 y Control 2)

#### 1. ¿Por qué no convertimos RM o TAC a 8 bits durante el procesamiento ni para Canny, Otsu o MPEG-7?
Porque la compresión a 256 niveles colapsaría decenas de densidades tisulares (p. ej. sustancia gris $+35\text{ HU}$ vs. blanca $+45\text{ HU}$ frente a hueso $>+400\text{ HU}$), alterando gradientes de Sobel/Canny, desplazando los umbrales de Otsu y destruyendo la calibración física en Unidades Hounsfield.

#### 2. ¿Qué aporta Canny respecto al operador de Sobel del Control 1?
Sobel produce bordes anchos y dependientes de un único corte; Canny añade cuantización angular en $\{0^\circ, 45^\circ, 90^\circ, 135^\circ\}$, supresión de no-máximos (reduciendo los contornos a **1 píxel**) e histéresis con doble umbral en vecindad-8 para preservar contornos débiles conectados sin amplificar ruido aislado.

#### 3. ¿Por qué en RM y TAC evaluamos Otsu excluyendo el fondo aéreo?
Porque el pico masivo de aire externo domina la varianza entre clases global, fijando el umbral en la frontera aire-piel ($-387.4\text{ HU}$ en TAC, $103.4$ en RM). Al filtrar el aire (`> 15` en RM, `> -500 HU` en TAC), Otsu discrimina directamente tejidos cerebrales internos ($t^*=159.2$) y hueso cortical ($t^*=+410.7\text{ HU}$).

#### 4. ¿Por qué en morfología binaria preferimos el elemento estructural `disco` sobre `cuadrado` o líneas?
El `disco` es isotrópico y no impone esquinas artificiales de $90^\circ$ sobre estructuras anatómicas curvas (cuerpo calloso, cerebelo, hueso occipital), mientras que los elementos lineales introducen distorsiones direccionales.

#### 5. ¿Por qué Watershed se aplica con marcadores sobre el gradiente de Sobel y qué significa `-1`?
Aplicar Watershed directo sobre todos los mínimos locales produciría sobresegmentación severa por microvariaciones de textura. Usar marcadores de fondo seguro (`1`) y semillas internas erosionadas (`>= 2`) garantiza una cuenca por estructura relevante; el valor `-1` marca los diques divisorios exactamente sobre las crestas de mayor gradiente.

#### 6. ¿Cómo se interpreta el vector de 80 características de MPEG-7 EHD?
Cada grupo de 5 valores cuantifica las orientaciones `V, H, D45, D135, Iso` en uno de los 16 bloques espaciales $4\times 4$. Permite distinguir inmediatamente bloques de fondo homogéneo (actividad cercana a cero, como `B3` en RM o `B12` en Plana/TAC) de regiones con alta complejidad estructural o anatómica.

---

# 16. Estructura de Archivos y Guía de Ejecución

```text
control1_2/
├── .agents/skills/          # Especificaciones técnicas de dominio, matemáticas y sustentación
├── docs/CONTEXTO_PROYECTO.md# Documentación detallada de arquitectura del Control 1
├── imagenes/                # Modalidades crudas (ImagenPlana, RMI .nii, tomografia .dcm)
├── notebooks/
│   ├── Control_1_PDI.ipynb  # Entrega intacta del Control 1 (26 celdas)
│   ├── Control_2_PDI.ipynb  # Pipeline completo integrado Control 1 + Control 2 (40 celdas)
│   └── prueba1.ipynb        # Notebook auxiliar generado por script
├── src/
│   ├── modulo1_io_headers.py ... modulo7_variance_operator.py   # Módulos base Control 1
│   └── modulo8_canny.py ... modulo12_edge_histogram.py          # Módulos nuevos Control 2
└── README.md
```

### Ejecución en VS Code / Jupyter
1. Abrir la carpeta `control1_2/` en VS Code y seleccionar [notebooks/Control_2_PDI.ipynb](notebooks/Control_2_PDI.ipynb) (o [notebooks/Control_1_PDI.ipynb](notebooks/Control_1_PDI.ipynb)).
2. Seleccionar el intérprete Python que disponga de `numpy`, `matplotlib`, `Pillow`, `pydicom` y `nibabel`.
3. Ejecutar **"Run All"** para reproducir de principio a fin todas las tablas, métricas y visualizaciones del pipeline integrado.
