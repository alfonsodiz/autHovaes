# SESSION-021 — Registro de sesión

## Fecha

2026-12-16

## Objetivo

Integrar Indra OCR (con `words=True`) en `scripts/ocr.py` sustituyendo a PaddleOCR-json como motor OCR del pipeline, y evaluar la precisión del pipeline integrado sobre los 16 PDFs del baseline.

## Acciones realizadas

1. **Leído todos los ficheros de contexto obligatorios**:
   - `docs/AGENTS.md`, `docs/architecture/DEVELOPMENT_ENVIRONMENT.md`, `docs/architecture/DATA_MODEL.md`,
   - `docs/architecture/OCR_PIPELINE.md`, `scripts/ocr.py`,
   - `docs/validation/INDRA_OCR_WORDS_TODOS_ANALYSIS.md`,
   - `scripts/probar_indra_words_todos.py`,
   - Los 16 `_esperado.json` (7 mecanografiados + 9 manuscritos).

2. **Modificado `scripts/ocr.py`**:
   - Eliminado: import de `subprocess`, import de `pypdfium2 as pdfium`, constante `_PADDLE_OCR_JSON`, función `ejecutar_paddleocr_json()`, función `extraer_primera_pagina_como_imagen()`.
   - Añadido: ruta `libs_indra` a `sys.path`, import de `indra_ocr`, función `ejecutar_indra_ocr(pdf_path, dpi=200)` que ejecuta Indra OCR con `words=True` directamente sobre el PDF, adaptación de `centro_bbox()` para formato de bbox de Indra `[x0,y0,x1,y1]`.
   - Modificado: `main()` usa `ejecutar_indra_ocr()` directamente sobre el PDF en vez de extraer imagen + `ejecutar_paddleocr_json()`.
   - No modificado: `asignar_etiquetas_a_campos()`, `aplicar_matching_territorial()`, `es_valor_valido()`, contrato JSON de salida.

3. **Ejecutado el pipeline integrado** sobre los 16 PDFs con `probar_pipeline_indra_todos.py`.

4. **Generado `docs/validation/INDRA_OCR_INTEGRATION_ANALYSIS.md`** con:
   - Cambios realizados en `scripts/ocr.py`.
   - Resultados del pipeline integrado (tabla por PDF, precisión global).
   - Comparación con baseline PaddleOCR-json.
   - Comparación con Indra OCR sin integrar.
   - Patrones de error.
   - Conclusión y recomendación.

## Resultados clave

| Metrica | Valor |
|---------|-------|
| PDFs procesados | 16 (7 mecanografiados + 9 manuscritos) |
| Total campos con valor esperado | 368 |
| Correctos | 225 |
| Incorrectos | 143 |
| Null correctamente no detectados | 48 |
| **Precisión global** | **61.14%** |
| Precisión mecanografiados | 90.68% (146/161) |
| Precisión manuscritos | 38.16% (79/207) |

### Comparación con baseline PaddleOCR-json

| Documento | PaddleOCR-json | Indra OCR integrado | Mejora |
|-----------|---------------|---------------------|--------|
| Mecanografiados | 54.4% | 90.68% | +36.28 pp |
| Manuscritos | 7.3% | 38.16% | +30.86 pp |

### Comparación con Indra OCR sin integrar (prueba aislada)

| Documento | Sin integrar | Integrado (pipeline) | Diferencia |
|-----------|-------------|---------------------|------------|
| Mecanografiados | 89.44% | 90.68% | +1.24 pp |
| Manuscritos | 35.27% | 38.16% | +2.89 pp |

## Conclusiones

- La integración de Indra OCR (con `words=True`) en `scripts/ocr.py` funciona correctamente sobre todos los 16 PDFs.
- El pipeline produce JSON válido según el contrato de `DATA_MODEL.md`.
- El matching territorial funciona correctamente (concello `Amoeiro` → código `32002`, provincia `Ourense` → código `32`).
- Indra OCR supera claramente a PaddleOCR-json en ambos tipos de documento.
- Para mecanografiados: viable como motor principal (90.68% precisión).
- Para manuscritos: viable como motor de fallback (38.16% vs 7.3% de PaddleOCR-json).
- El pipeline integrado mejora ligeramente (+1-3 pp) respecto a la prueba aislada gracias al matching por etiquetas con bboxes y al matching territorial.

## Ficheros generados/modificados

### Creados
- `scripts/probar_pipeline_indra_todos.py`
- `recursos/salida/indra_integrado_todos_resultados.json`
- `docs/validation/INDRA_OCR_INTEGRATION_ANALYSIS.md`
- `docs/sessions/SESSION-021.md` (este fichero)

### Modificados
- `scripts/ocr.py`: Indra OCR sustituye a PaddleOCR-json.
- `docs/HANDOVER.md`: añadidas notas de la sesión 021.
- `docs/PROJECT_STATUS.md`: marcada integración de Indra OCR como completada.
- `docs/NEXT_SESSION.md`: marcada integración de Indra OCR como completada.
- `docs/CHANGELOG.md`: entrada de sesión 021.

## No modificado

- Contrato JSON de salida (`DATA_MODEL.md`): se mantiene igual.
- `asignar_etiquetas_a_campos()`, `aplicar_matching_territorial()`, `es_valor_valido()`: sin cambios.

## Próximos pasos sugeridos

1. Implementar matching por etiquetas con bboxes más avanzado (resolver `andar` mezclado en tabla).
2. Corregir errores sistematicos con reglas de post-procesamiento (DNI Z→7, sexo M/F).
3. Generar `_esperado.json` reales por cada PDF (no plantillas idénticas) para mediciones de precisión absoluta fiables.
4. Integrar la extensión Chrome para precarga del JSON en el formulario ED434A.