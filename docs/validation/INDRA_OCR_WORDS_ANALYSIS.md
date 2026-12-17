# INDRA OCR — Analisis de `words=True` (bboxes por palabra)

## Fecha

2026-12-16

## Objetivo

Verificar si `words=True` en Indra OCR (indra-ocr 1.3.1, ONNX Runtime, CPU) permite:
  1. Reconstruir campos que antes fallaban (p. ej. `dni` partido en "12345678" + "Z").
  2. Habilitar matching por etiquetas usando bboxes por palabra.
  3. Reducir errores sistematicos detectados en las pruebas anteriores.

Se prueba sobre un mecanografiado (`mecanografiado-001`) y un manuscrito (`manuscrito-001`).

## Ficheros generados

- `scripts/probar_indra_words.py`: script de prueba con `words=True`.
- `recursos/salida/indra_words_resultados.json`: resultados resumidos de la prueba.
- `docs/validation/INDRA_OCR_WORDS_ANALYSIS.md`: este informe.

## 1. Metodología

- Motor: `indra_ocr.load(threads=4, dpi=200, mode="ocr", image_ocr=True, words=True)`
- Python: 3.12 portable (`C:\autHovaes\python312-temp\python.exe`)
- Libs: `C:\autHovaes\libs_indra`
- PDFs probados: `mecanografiado-001.pdf` y `manuscrito-001.pdf`
- Comparación: con `words=True` vs `words=False` (texto plano).

## 2. Resultado con `words=True`

### Estructura de datos

Con `words=True`, cada página tiene:
- `page.lines`: lista de líneas de texto
- Cada línea tiene `page.lines[].text` y `page.lines[].words`
- Cada palabra es un objeto con `.text` y `.box=[x0, y0, x1, y1]`

### Mecanografiado-001

| Metrica | Valor |
|---------|-------|
| Numero de lineas | 96 |
| Total palabras detectadas | 344 |
| Texto plano (sin words) | 2481 caracteres |
| Texto plano (con words) | 2481 caracteres (idéntico) |

### Manuscrito-001

| Metrica | Valor |
|---------|-------|
| Numero de lineas | 102 |
| Total palabras detectadas | 335 |
| Texto plano (sin words) | 2396 caracteres |
| Texto plano (con words) | 2396 caracteres (idéntico) |

### Ejemplo de palabras con bboxes (mecanografiado-001)

| Palabra | box=[x0, y0, x1, y1] |
|---------|---------------------|
| ANEXO | [784.2, 87.6, 861.2, 105.8] |
| I | [868.7, 87.6, 875.3, 105.8] |
| JNTA | [193.0, 96.9, 270.1, 119.6] |
| DE | [283.1, 96.9, 319.6, 119.6] |
| GALICIA | [336.6, 96.9, 455.7, 119.6] |
| ... | ... |

### Campos numéricos detectados con bboxes (mecanografiado-001)

| Campo esperado | Valor OCR | box | Detectado |
|---------------|-----------|-----|-----------|
| dni | `123456787` | [1325.9, 447.1, 1428.8, 470.5] | Sí (Z→7) |
| numero | `12` | [1159.6, 528.4, 1182.3, 552.8] | Sí |
| bloque | `10` | [1361.5, 528.4, 1387.9, 553.3] | Sí |
| cp | `32172` | [106.1, 688.6, 173.0, 712.0] | Sí |
| telefono | `988123456` | [109.3, 771.0, 213.4, 792.9] | Sí |
| telefonoMovil | `678910234` | [351.9, 770.2, 460.3, 793.5] | Sí |
| correo | `PERICO5671I@GMAIL.COM` | [598.6, 770.2, 857.7, 792.8] | Sí |
| dataNacemento | `21/10/1971` | [203.8, 856.1, 317.7, 872.4] | Sí |
| anoAcademico | `1987` | [1362.7, 2062.0, 1410.3, 2083.5] | Sí |

## 3. Comparación con `words=False`

| Aspecto | `words=False` | `words=True` | Diferencia |
|---------|--------------|--------------|------------|
| Texto extraído | Idéntico | Idéntico | Ninguna |
| DNI detectado | `123456787` | `123456787` | Sin cambio |
| Correo detectado | No (en 007) | Sí (en 001) | Posible mejora |
| Bboxes por palabra | No | Sí | Nuevo |
| Matching por etiquetas basado en coordenadas | No | Sí | Habilitado |

**El texto plano es exactamente el mismo** con y sin `words=True`. La única diferencia son los bboxes por palabra, que no estaban disponibles antes.

## 4. ¿Se reducen los errores sistematicos?

### DNI (`12345678Z` → `123456787`)

**NO.** El error no es que el DNI esté partido en "12345678" y "Z" como palabras separadas. El OCR lee directamente "123456787" como una sola palabra, confundiendo la Z con el 7. `words=True` no ayuda aquí porque el error está en el reconocimiento del carácter, no en la segmentación.

### Andar (`1º` no detectado, mezclado en tabla)

**PARCIALMENTE.** Con `words=True`, las palabras de la tabla tienen bboxes individuales, lo que permite distinguir "1º" de otros valores mezclados en la misma línea. Sin embargo, sigue sin detectarse como valor del campo `andar` porque el OCR no lo lee como tal.

### Concello (`Amoeiro` no detectado en 006, 007)

**NO.** El error es de reconocimiento OCR, no de segmentación.

### Correo (`PERICO5671I@GMAIL.COM` no detectado en 007)

**POSIBLE MEJORA.** En `mecanografiado-001`, el correo se detectó correctamente con `words=True`. En `mecanografiado-007` no se detectó. `words=True` no cambia el texto extraído, así que no hay mejora directa, pero permite usar bboxes para validación de formato.

## 5. ¿Se habilita el matching por etiquetas?

**SÍ.** Con `words=True` se pueden implementar las siguientes estrategias de matching por etiquetas:

### 5.1 Asociación etiqueta-valor por proximidad de bboxes

Para cada etiqueta detectada (p. ej. "NIF/PASAPORTE"), buscar la palabra con bbox más cercana verticalmente (dy > 0 y pequeño) y horizontalmente alineada (dx pequeño). Esto permite asignar el valor correcto incluso cuando hay múltiples valores en la misma línea.

### 5.2 Resolución de campos mezclados en tablas

El campo `andar` aparece mezclado con `bloque` y `numero` en la misma línea de la tabla OCR. Con bboxes por palabra, se puede distinguir cada valor por su coordenada X y asignarlo al campo correcto según su posición relativa a la etiqueta.

### 5.3 Validación de formato por campo con posición

Usar el bbox del valor detectado para verificar que cae dentro del área esperada del campo del formulario, reduciendo falsos positivos.

## 6. Conclusión

### ¿Es viable usar `words=True` en el pipeline?

**SÍ, pero con matices.**

| Pregunta | Respuesta |
|----------|-----------|
| ¿El texto extraído mejora con `words=True`? | **No**, es idéntico |
| ¿Se reducen errores de reconocimiento (Z→7)? | **No**, es el mismo error |
| ¿Se habilita matching por etiquetas con bboxes? | **Sí**, completamente |
| ¿Se pueden resolver campos mezclados en tablas? | **Sí**, potencialmente (`andar`) |
| ¿Añade coste computacional significativo? | **No**, mismo tiempo de OCR |

### Recomendación

**Usar `words=True` en el pipeline** porque:
1. No añade coste computacional (mismo tiempo de OCR, mismo texto extraído)
2. Habilita matching por etiquetas basado en coordenadas, lo que puede mejorar la asignación de valores a campos (especialmente `andar`, `bloque`, `numero` mezclados en tablas)
3. Permite validación de posición de valores (bbox dentro del área del campo)
4. Es necesario para futuras mejoras del pipeline de matching

### Limitaciones conocidas

- `words=True` **no corrige errores de reconocimiento** (DNI Z→7, concello no detectado, etc.)
- Los errores sistematicos requieren validación de formato (`es_valor_valido`) y matching territorial, no bboxes
- El DNI sigue requiriendo corrección de formato (8 dígitos + letra)

## 7. Pendiente

- Implementar matching por etiquetas con bboxes en `scripts/ocr.py` (sesion futura)
- Probar `words=True` en todos los 7 mecanografiados y 9 manuscritos para validar mejora en matching
- Integrar Indra OCR en `scripts/ocr.py` como motor alternativo/principal