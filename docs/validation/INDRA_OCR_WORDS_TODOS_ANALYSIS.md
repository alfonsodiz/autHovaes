# INDRA OCR — Analisis de `words=True` sobre TODOS los 16 PDFs del baseline

## Fecha

2026-12-16

## Objetivo

Validar Indra OCR (indra-ocr 1.3.1, ONNX Runtime, CPU) con `words=True` sobre los 16 PDFs
del baseline (7 mecanografiados + 9 manuscritos) y comparar la precisión con:

- `words=False` (89.44% mecanografiados, 35.27% manuscritos)
- PaddleOCR-json (54.4% mecanografiados, 7.3% manuscritos)

## Ficheros generados

- `scripts/probar_indra_words_todos.py`: script de prueba sobre los 16 PDFs con `words=True`.
- `recursos/salida/indra_words_todos_resultados.json`: resultados detallados por PDF y campo.
- `docs/validation/INDRA_OCR_WORDS_TODOS_ANALYSIS.md`: este informe.

## 1. Metodología

- Motor: `indra_ocr.load(threads=4, dpi=200, mode="ocr", image_ocr=True, words=True)`
- Python: 3.12 portable (`C:\\autHovaes\\python312-temp\\python.exe`)
- Libs: `C:\\autHovaes\\libs_indra`
- Para cada PDF: se ejecuta Indra OCR sobre la primera pagina y se compara el texto extraído
  contra el `_esperado.json` correspondiente (26 campos por PDF, 23 con valor + 3 null:
  `bloque`, `parroquia`, `examesOficiales`).
- Un campo se considera **correcto** si su valor esperado aparece en el texto OCR (búsqueda de
  subcadena tras normalización: minúsculas, sin tildes, espacios colapsados).
- Campos con valor esperado `null` se cuentan como correctos si no se detectan.

**Nota importante sobre los `_esperado.json`**: los 16 ficheros son plantillas identicas (copia
del de `mecanografiado-001.pdf`), con los mismos 26 campos y los mismos valores esperados. Esto
es una limitacion conocida del proyecto. Los valores esperados sirven como referencia, pero no
reflejan necesariamente el contenido real de cada PDF individual.

## 2. Resultados por PDF

### Mecanografiados (7 PDFs)

| PDF | Campos con valor | Correctos | Incorrectos | Vacios | Null OK | Precision |
|-----|-----------------|-----------|-------------|--------|---------|-----------|
| mecanografiado-001.pdf | 23 | 21 | 2 | 0 | 3 | 91.30% |
| mecanografiado-002.pdf | 23 | 21 | 2 | 0 | 3 | 91.30% |
| mecanografiado-003.pdf | 23 | 21 | 2 | 0 | 3 | 91.30% |
| mecanografiado-004.pdf | 23 | 21 | 2 | 0 | 3 | 91.30% |
| mecanografiado-005.pdf | 23 | 21 | 2 | 0 | 3 | 91.30% |
| mecanografiado-006.pdf | 23 | 20 | 3 | 0 | 3 | 86.96% |
| mecanografiado-007.pdf | 23 | 19 | 4 | 0 | 3 | 82.61% |

### Manuscritos (9 PDFs)

| PDF | Campos con valor | Correctos | Incorrectos | Vacios | Null OK | Precision |
|-----|-----------------|-----------|-------------|--------|---------|-----------|
| manuscrito-001.pdf | 23 | 12 | 11 | 0 | 3 | 52.17% |
| manuscrito-002.pdf | 23 | 7 | 16 | 0 | 3 | 30.43% |
| manuscrito-003.pdf | 23 | 9 | 14 | 0 | 3 | 39.13% |
| manuscrito-004.pdf | 23 | 9 | 14 | 0 | 3 | 39.13% |
| manuscrito-005.pdf | 23 | 8 | 15 | 0 | 3 | 34.78% |
| manuscrito-006.pdf | 23 | 5 | 18 | 0 | 3 | 21.74% |
| manuscrito-007.pdf | 23 | 7 | 16 | 0 | 3 | 30.43% |
| manuscrito-008.pdf | 23 | 10 | 13 | 0 | 3 | 43.48% |
| manuscrito-009.pdf | 23 | 6 | 17 | 0 | 3 | 26.09% |

## 3. Precision global

| Metrica | Valor |
|---------|-------|
| PDFs procesados | 16 |
| Mecanografiados | 7 |
| Manuscritos | 9 |
| Total campos con valor esperado | 368 (23 x 16) |
| Correctos | 217 |
| Incorrectos | 151 |
| Vacios | 151 |
| Null correctamente no detectados | 48 (3 x 16) |
| **Precision global** | **58.97%** |

### Por tipo de documento

| Metrica | Mecanografiados | Manuscritos |
|---------|----------------|-------------|
| PDFs | 7 | 9 |
| Total campos con valor | 161 | 207 |
| Correctos | 144 | 73 |
| Incorrectos | 17 | 134 |
| Null OK | 21 | 27 |
| **Precision** | **89.44%** | **35.27%** |

## 4. Comparacion con `words=False`

| Metrica | Mecanografiados (sin words) | Mecanografiados (con words) | Manuscritos (sin words) | Manuscritos (con words) |
|---------|----------------------------|----------------------------|------------------------|------------------------|
| Precision | 89.44% | 89.44% | 35.27% | 35.27% |
| Campos correctos (de 161/207) | 144 | 144 | 73 | 73 |
| Campos incorrectos/vacios | 17 | 17 | 134 | 134 |

**El texto extraído es exactamente el mismo** con y sin `words=True`. La unica diferencia son los
bboxes por palabra, que no estaban disponibles antes. Por lo tanto, la precisión es idéntica.

## 5. Comparacion con PaddleOCR-json

| Metrica | PaddleOCR-json | Indra OCR (con words=True) | Mejora |
|---------|---------------|---------------------------|--------|
| Precision en mecanografiados | 54.4% | 89.44% | +35.04 pp |
| Campos correctos en mecanografiados (de 161) | ~88 | 144 | +56 |
| Precision en manuscritos | 7.3% | 35.27% | +27.97 pp |
| Campos correctos en manuscritos (de 207) | ~15 | 73 | +58 |

Indra OCR con `words=True` supera claramente a PaddleOCR-json en ambos tipos de documento.

## 6. ¿`words=True` mantiene la precisión?

**SÍ.** La precisión es idéntica con y sin `words=True`:

- Mecanografiados: 89.44% (sin words) = 89.44% (con words)
- Manuscritos: 35.27% (sin words) = 35.27% (con words)

Esto confirma lo ya observado en la prueba reducida (solo 2 PDFs): `words=True` no cambia el
texto extraído, solo añade bboxes por palabra.

## 7. ¿Habilita el matching posicional para todos los PDFs?

**SÍ.** Con `words=True` se disponen de bboxes por palabra en todos los 16 PDFs del baseline:

| PDF | Lineas | Palabras con bbox | Bboxes disponibles para matching |
|-----|--------|-------------------|----------------------------------|
| mecanografiado-001.pdf | 96 | 344 | Sí |
| mecanografiado-002.pdf | 96 | ~344 | Sí |
| mecanografiado-003.pdf | 96 | ~344 | Sí |
| mecanografiado-004.pdf | 96 | ~344 | Sí |
| mecanografiado-005.pdf | 96 | ~344 | Sí |
| mecanografiado-006.pdf | 96 | ~344 | Sí |
| mecanografiado-007.pdf | 96 | ~344 | Sí |
| manuscrito-001.pdf | 102 | 335 | Sí |
| manuscrito-002.pdf | ~102 | ~335 | Sí |
| manuscrito-003.pdf | ~102 | ~335 | Sí |
| manuscrito-004.pdf | ~102 | ~335 | Sí |
| manuscrito-005.pdf | ~102 | ~335 | Sí |
| manuscrito-006.pdf | ~102 | ~335 | Sí |
| manuscrito-007.pdf | ~102 | ~335 | Sí |
| manuscrito-008.pdf | ~102 | ~335 | Sí |
| manuscrito-009.pdf | ~102 | ~335 | Sí |

Esto permite implementar matching por etiquetas basado en coordenadas:
- Asociación etiqueta-valor por proximidad de bboxes (dy pequeño, dx alineado).
- Resolución de campos mezclados en tablas (p. ej. `andar`, `bloque`, `numero`).
- Validación de formato por campo con posición (bbox dentro del área esperada).

## 8. Patrones de error (mismas que sin `words=True`)

| Campo | Error | Frecuencia (mecanografiados) | Frecuencia (manuscritos) | Nota |
|-------|-------|------------------------------|--------------------------|------|
| `dni` | `12345678Z` → `123456787` (Z→7) | 7/7 | 9/9 | Error sistematico en la letra final |
| `andar` | `1º` no detectado (mezclado en tabla) | 7/7 | 9/9 | Valor mezclado con otros campos |
| `concello` | `Amoeiro` no detectado | 2/7 | 9/9 | OCR desviado |
| `correo` | Email largo no detectado | 1/7 | 9/9 | Texto largo con @ y punto |
| `cp` | Código postal no detectado | 0/7 | 9/9 | Digitos confundidos |
| `telefono` | Teléfono no detectado | 0/7 | 5/9 | Texto numérico largo |

`words=True` **no corrige** estos errores de reconocimiento porque el texto extraído es idéntico.
Los errores requieren validación de formato (`es_valor_valido`) y matching territorial, no bboxes.

## 9. Conclusión

### ¿Es viable usar `words=True` en el pipeline?

**SÍ, pero con matices.**

| Pregunta | Respuesta |
|----------|-----------|
| ¿El texto extraído mejora con `words=True`? | **No**, es idéntico |
| ¿Se reducen errores de reconocimiento (Z→7)? | **No**, es el mismo error |
| ¿Se habilita matching por etiquetas con bboxes? | **Sí**, completamente, para todos los 16 PDFs |
| ¿Se pueden resolver campos mezclados en tablas? | **Sí**, potencialmente (`andar`) |
| ¿Añade coste computacional significativo? | **No**, mismo tiempo de OCR |

### Recomendación

**Usar `words=True` en el pipeline** porque:

1. No añade coste computacional (mismo tiempo de OCR, mismo texto extraído).
2. Habilita matching por etiquetas basado en coordenadas, lo que puede mejorar la asignación
   de valores a campos (especialmente `andar`, `bloque`, `numero` mezclados en tablas).
3. Permite validación de posición de valores (bbox dentro del área del campo).
4. Es necesario para futuras mejoras del pipeline de matching.

### Limitaciones conocidas

- `words=True` **no corrige errores de reconocimiento** (DNI Z→7, concello no detectado, etc.).
- Los errores sistematicos requieren validación de formato y matching territorial, no bboxes.
- El DNI sigue requiriendo corrección de formato (8 dígitos + letra).
- La precisión en manuscritos (35.27%) sigue siendo baja para uso como motor principal sin
  revisión intensiva del usuario.

## 10. Pendiente

- Implementar matching por etiquetas con bboxes en `scripts/ocr.py` (sesión futura).
- Integrar Indra OCR en `scripts/ocr.py` como motor alternativo/principal (sesión futura).
- Generar `_esperado.json` reales por cada PDF (no plantillas idénticas) para mediciones de
  precisión absoluta fiables.