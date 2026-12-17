# SESSION-020 — Registro de sesión

## Fecha

2026-12-16

## Objetivo

Probar Indra OCR con `words=True` sobre TODOS los 16 PDFs del baseline (7 mecanografiados + 9 manuscritos)
para tener un baseline completo antes de integrar Indra OCR en el pipeline.

## Acciones realizadas

1. **Leído todos los ficheros de contexto obligatorios**:
   - `docs/AGENTS.md`, `docs/architecture/DEVELOPMENT_ENVIRONMENT.md`, `docs/architecture/DATA_MODEL.md`,
   - `docs/architecture/OCR_PIPELINE.md`, `scripts/ocr.py`,
   - `docs/validation/INDRA_OCR_MECANOGRAFIADOS_ANALYSIS.md`,
   - `docs/validation/INDRA_OCR_MANUSCRITOS_ANALYSIS.md`,
   - `docs/validation/INDRA_OCR_WORDS_ANALYSIS.md`,
   - `scripts/probar_indra_words.py`,
   - Los 16 `_esperado.json` (7 mecanografiados + 9 manuscritos).

2. **Creado `scripts/probar_indra_words_todos.py`**:
   - Ejecuta Indra OCR con `words=True` sobre cada uno de los 16 PDFs.
   - Extrae texto y bboxes por palabra.
   - Compara con el `_esperado.json` correspondiente (búsqueda de subcadena tras normalización).
   - Calcula precisión por campo (correctos / campos con valor esperado).
   - Guarda resultados en `recursos/salida/indra_words_todos_resultados.json`.

3. **Ejecutado el script** con `C:\autHovaes\python312-temp\python.exe scripts/probar_indra_words_todos.py`.

4. **Generado `docs/validation/INDRA_OCR_WORDS_TODOS_ANALYSIS.md`** con:
   - Tabla por PDF: campos correctos, incorrectos, vacíos, precisión.
   - Precisión global (mecanografiados y manuscritos).
   - Comparación con precisión sin `words=True` (89.44% y 35.27%).
   - Comparación con PaddleOCR-json (54.4% y 7.3%).
   - Conclusión: `words=True` mantiene la precisión y habilita matching posicional para todos los PDFs.

## Resultados clave

| Metrica | Valor |
|---------|-------|
| PDFs procesados | 16 (7 mecanografiados + 9 manuscritos) |
| Total campos con valor esperado | 368 |
| Correctos | 217 |
| Incorrectos | 151 |
| Null correctamente no detectados | 48 |
| **Precisión global** | **58.97%** |
| Precisión mecanografiados | 89.44% (144/161) |
| Precisión manuscritos | 35.27% (73/207) |

### Comparación con `words=False`

| Documento | Sin words | Con words | Diferencia |
|-----------|-----------|-----------|------------|
| Mecanografiados | 89.44% | 89.44% | 0 pp |
| Manuscritos | 35.27% | 35.27% | 0 pp |

### Comparación con PaddleOCR-json

| Documento | PaddleOCR-json | Indra OCR (words=True) | Mejora |
|-----------|---------------|------------------------|--------|
| Mecanografiados | 54.4% | 89.44% | +35.04 pp |
| Manuscritos | 7.3% | 35.27% | +27.97 pp |

## Conclusiones

- `words=True` **mantiene la precisión** idéntica a `words=False` porque el texto extraído es el mismo.
- `words=True` **habilita matching posicional por bboxes** en todos los 16 PDFs (344 palabras en mecanografiados, 335 en manuscritos).
- `words=True` **no corrige errores de reconocimiento** (DNI Z→7, andar mezclado en tabla, concello no detectado, etc.).
- Indra OCR con `words=True` supera claramente a PaddleOCR-json en ambos tipos de documento.

## Ficheros generados/modificados

### Creados
- `scripts/probar_indra_words_todos.py`
- `recursos/salida/indra_words_todos_resultados.json`
- `docs/validation/INDRA_OCR_WORDS_TODOS_ANALYSIS.md`
- `docs/sessions/SESSION-020.md` (este fichero)

### Modificados
- `docs/HANDOVER.md`: añadidas notas de la sesión 020.
- `docs/PROJECT_STATUS.md`: marcada prueba de `words=True` sobre 16 PDFs como completada.
- `docs/NEXT_SESSION.md`: marcada prueba de `words=True` sobre 16 PDFs como completada.
- `docs/CHANGELOG.md`: entrada de sesión 020.

## No modificado

- `scripts/ocr.py` no se ha modificado en esta sesión (solo prueba y análisis).

## Próximos pasos sugeridos

1. Implementar matching por etiquetas con bboxes en `scripts/ocr.py` (sesión futura).
2. Integrar Indra OCR en `scripts/ocr.py` como motor alternativo/principal (sesión futura).
3. Generar `_esperado.json` reales por cada PDF (no plantillas idénticas) para mediciones de precisión absoluta fiables.