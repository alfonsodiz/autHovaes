# SESSION-019 — Prueba de Indra OCR con `words=True` (bboxes por palabra)

## Fecha

2026-12-16

## Objetivo

Verificar si `words=True` en Indra OCR permite:
  1. Reconstruir campos que antes fallaban (p. ej. `dni` partido en "12345678" + "Z").
  2. Habilitar matching por etiquetas usando bboxes por palabra.
  3. Reducir errores sistematicos.

Se prueba sobre `mecanografiado-001` y `manuscrito-001`.

## Ficheros generados

- `scripts/probar_indra_words.py`: script de prueba con `words=True`.
- `recursos/salida/indra_words_resultados.json`: resultados resumidos.
- `docs/validation/INDRA_OCR_WORDS_ANALYSIS.md`: informe de analisis.

## Resultados del analisis

| Metrica | Mecanografiado-001 | Manuscrito-001 |
|---------|-------------------|----------------|
| Numero de lineas | 96 | 102 |
| Total palabras detectadas | 344 | 335 |
| Texto plano (sin words) | 2481 caracteres | 2396 caracteres |
| Texto plano (con words) | 2481 caracteres (idéntico) | 2396 caracteres (idéntico) |

## Hallazgos clave

1. **El texto extraído es idéntico** con y sin `words=True`. No hay mejora en el reconocimiento OCR.
2. **DNI**: se lee como "123456787" (Z→7) tanto con como sin `words=True`. El error es de reconocimiento, no de segmentación.
3. **Bboxes por palabra**: disponibles con `words=True`, habilitando matching por etiquetas basado en coordenadas.
4. **Campos mezclados en tabla**: `andar`, `bloque`, `numero` tienen bboxes individuales, permitiendo distinguirlos por coordenada X.

## Veredicto

**SÍ es viable usar `words=True` en el pipeline.** No añade coste computacional y habilita matching por etiquetas basado en coordenadas. Sin embargo, no corrige errores de reconocimiento (DNI Z→7, concello no detectado, etc.).

No se modifico `scripts/ocr.py` en esta sesion.

## Ficheros modificados

- `scripts/probar_indra_words.py`: nuevo.
- `docs/validation/INDRA_OCR_WORDS_ANALYSIS.md`: nuevo (informe de analisis).
- `docs/sessions/SESSION-019.md`: nuevo (este registro).
- `docs/HANDOVER.md`: actualizado con resultado de prueba words=True.
- `docs/PROJECT_STATUS.md`: actualizado (words=True probado, viable para pipeline).
- `docs/NEXT_SESSION.md`: actualizado con siguientes tareas.
- `docs/CHANGELOG.md`: entrada 2026-12-16 (sesion 019) añadida.

## Siguientes pasos

1. Implementar matching por etiquetas con bboxes en `scripts/ocr.py` (sesion futura).
2. Probar `words=True` en todos los 7 mecanografiados y 9 manuscritos para validar mejora en matching.
3. Integrar Indra OCR en `scripts/ocr.py` como motor alternativo/principal.
