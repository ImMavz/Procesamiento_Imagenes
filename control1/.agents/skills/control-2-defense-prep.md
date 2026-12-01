---
name: control-2-defense-prep
description: Estándares de sustentación oral, calibración de parámetros y justificación matemática para el Control 2 (Canny, Otsu, Morfología, Watershed y MPEG-7 EHD).
---

# Estándares de Sustentación y Experimentación (Control 2)

El Control 2 extiende el pipeline del Control 1 hacia segmentación y descriptores estructurales (sustentación: **jueves 3 de diciembre de 2026**). En las presentaciones y notebooks:

1. **Tono Académico Estricto en Notebooks:**
   - Redactar todas las celdas Markdown como informe técnico universitario formal, sin referencias a meta-reglas internas ni restricciones de prompts.

2. **Justificación por Modalidad de los Parámetros del Control 2:**
   - **Canny:** Explicar por qué los umbrales $(T_{\text{bajo}}, T_{\text{alto}})$ difieren entre Plana (`35/85`), RM (`120/320`) y TAC (`200/650` HU) debido a la escala física nativa de sus gradientes, y cómo NMS adelgaza los contornos a 1 píxel mientras la histéresis evita bordes rotos.
   - **Otsu:** Explicar la inversión de polaridad en la imagen plana nocturna (terreno oscuro `< t*` vs. cielo estrellado `>= t*`) y el impacto crítico de excluir el fondo de aire en RM (`> 15`) y TAC (`> -500 HU`) para separar tejidos cerebrales e intraóseos en lugar de solo el contorno craneal.
   - **Morfología:** Justificar el uso del elemento estructural `disco` sobre anatomía curva y mostrar la comparativa entre geometrías (`cuadrado`, `disco`, `rombo`, `cruz`, `linea_horizontal`, `linea_vertical`) y escalas (`3x3` a `9x9`).
   - **Watershed:** Explicar por qué Watershed requiere marcadores (para evitar sobresegmentación por mínimos espurios), cómo el gradiente actúa como relieve topográfico, por qué en RM se usa el contorno craneal externo como base del fondo seguro y qué representan los diques (`-1`).
   - **MPEG-7 EHD:** Interpretar el vector de $16 \times 5 = 80$ características comparando bloques homogéneos de fondo (p. ej. esquinas de aire en RM/TAC o cielo inferior) frente a bloques de alta densidad de bordes anatómicos u objetos.
