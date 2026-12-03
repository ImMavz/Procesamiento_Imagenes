---
name: medical-imaging-domain
description: Manejo técnico y físico de imágenes médicas (RM y TAC), unidades Hounsfield, profundidad de 16 bits, resolución espacial, anonimización DICOM y segmentación anatómica (Control 1 y Control 2).
---

# Dominio de Imágenes Médicas (RM y TAC)

1. **Diferenciación Física y Numérica:**
   - **Imagen Plana (`imagenes/ImagenPlana/imagen.jpg`):** Escena nocturna RGB de 8 bits (`0` a `255`), `(600, 900, 3)`. El relieve montañoso/vegetación es oscuro frente al cielo estrellado luminoso.
   - **Resonancia Magnética (`imagenes/RMI/P08_S13.0_t1_mprage_sag_p2_iso.nii`):** Volumen 3D T1 MPRAGE `(120, 256, 256)` `int16`, corte sagital `#60` rotado `(256, 256)`, rango nativo `[0.0, 657.0]` (16 bits sin valores negativos). Ideal para tejidos blandos cerebrales (cuerpo calloso, tálamo, hipocampo, cerebelo, tronco encefálico). *(Nota: el archivo DICOM `1.3.12...` dentro de `RMI/` corresponde internamente a `Modality: CT` de Siemens y no se utiliza en el pipeline).*
   - **Tomografía Computarizada (`imagenes/tomografia/1.3.6.1.4.1.5962...dcm`):** Corte axial craneal `(512, 512)` calibrado en **Unidades Hounsfield (HU)** con signo (`[-1024.0, +1774.0] HU`):
     - Aire: `-1000 HU` (fondo exterior $\approx -1024$ a $-980\text{ HU}$)
     - Grasa: `-120` a `-30 HU`
     - Agua / LCR: `0 HU`
     - Sustancia blanca / gris cerebral: `+30` a `+45 HU`
     - Hueso cortical denso: `+400` a `+2000 HU`

2. **Preservación de Profundidad Dinámica:**
   - Nunca comprimir ni truncar RM (`16-bit`) ni TAC (`HU` con signo) a `0-255` durante el filtrado, Canny, Otsu o MPEG-7. Operar siempre sobre `float64` nativo y dejar el mapeo visual únicamente a `plt.imshow()`.
   - Calibrar los umbrales de Canny ($T_{\text{bajo}}, T_{\text{alto}}$) y de actividad de borde MPEG-7 ($T_{\text{edge}}$) en las unidades físicas reales de cada modalidad.

3. **Manejo del Fondo Aéreo en Otsu, Morfología y Watershed (Control 2):**
   - **Otsu en RM y TAC:** El pico masivo de aire externo desplaza el umbral global hacia la frontera aire-piel. Excluir el fondo aéreo (`rmi_gauss > 15` y `tac_gauss > -500 HU`) permite aislar estructuras cerebrales internas en RM ($t^* \approx 159.2$) y hueso cortical denso en TAC ($t^* \approx +410.7\text{ HU}$).
   - **Morfología:** Utilizar elementos estructurales `disco` (`3x3` en RM y TAC) para limpiar microartefactos sin introducir esquinas ortogonales ni fusionar estructuras subcorticales finas.
   - **Watershed en RM:** Combinar semillas internas cerebrales (erosión de tejidos) con el fondo seguro externo a la cabeza completa (`mask_rmi_cabeza`) para evitar que el aire exterior invada la corteza cerebral.

4. **Resolución Espacial y Anonimización Clínica (HIPAA / DICOM PS 3.15):**
   - Extraer `PixelSpacing`/`SliceThickness` (TAC: `0.3965 mm`, corte `2.441 mm`) y `pixdim` (RM: `1.5 x 0.9766 x 0.9766 mm`).
   - Al anonimizar DICOM, vaciar (`""`) identificadores personales directos (`PatientName`, `PatientID`, `PatientBirthDate`, `PatientAddress`, `PatientTelephoneNumbers`, etc.), conservando `PatientAge`, `InstitutionName` y `Manufacturer`.
