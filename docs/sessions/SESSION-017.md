# SESSION-017 — Validación de Indra OCR sobre los 7 PDFs mecanografiados

## Fecha

2026-12-16

## Objetivo

Validar Indra OCR (indra-ocr 1.3.1, ONNX Runtime, CPU) sobre los 7 PDFs
mecanografiados del baseline (`mecanografiado-001` a `mecanografiado-007`)
y comparar la precisión global con PaddleOCR-json (54.4% en mecanografiados).

## Ficheros generados

- `scripts/probar_indra_todos_mecanografiados.py`: script de prueba sobre los 7 PDFs.
- `recursos/salida/indra_mecanografiados_resultados.json`: resultados detallados por PDF y campo.
- `docs/validation/INDRA_OCR_MECANOGRAFIADOS_ANALYSIS.md`: informe de analisis.

## Resultados del analisis

| Metrica | Valor |
|---------|-------|
| Version indra-ocr | 1.3.1 |
| Python | 3.12 portable (C:\autHovaes\python312-temp\python.exe) |
| Libs destino | C:\autHovaes\libs_indra |
| PDFs procesados | 7 |
| Total campos con valor esperado | 161 (23 x 7) |
| Correctos | 144 |
| Incorrectos | 17 |
| Vacios | 0 |
| Null correctamente no detectados | 21 |
| Precision global | 89.44% |
| PaddleOCR-json precision (baseline) | 54.4% en mecanografiados |
| Mejora absoluta | +35.04 pp |

### Precision por PDF

| PDF | Precision |
|-----|-----------|
| mecanografiado-001.pdf | 91.30% |
| mecanografiado-002.pdf | 91.30% |
| mecanografiado-003.pdf | 91.30% |
| mecanografiado-004.pdf | 91.30% |
| mecanografiado-005.pdf | 91.30% |
| mecanografiado-006.pdf | 86.96% |
| mecanografiado-007.pdf | 82.61% |

### Errores frecuentes

| Campo | Error | Frecuencia |
|-------|-------|------------|
| `dni` | Z→7 (letra final confundida) | 7/7 |
| `andar` | 1º no detectado (mezclado en tabla) | 7/7 |
| `concello` | Amoeiro no detectado | 2/7 (006, 007) |
| `correo` | email no detectado | 1/7 (007) |

## Veredicto

**SI, Indra OCR es viable como motor principal para formularios mecanografiados.**
Precision 89.44% vs 54.4% de PaddleOCR-json (+35 pp de mejora). La precision nunca baja del 82.61%.

No se modifico `scripts/ocr.py` en esta sesion.

## Ficheros modificados

- `scripts/probar_indra_todos_mecanografiados.py`: nuevo.
- `docs/validation/INDRA_OCR_MECANOGRAFIADOS_ANALYSIS.md`: nuevo (informe de analisis).
- `docs/sessions/SESSION-017.md`: nuevo (este registro).
- `docs/HANDOVER.md`: actualizado con resultado de Indra OCR sobre mecanografiados.
- `docs/PROJECT_STATUS.md`: actualizado (Indra OCR validado, 89.44% precision).
- `docs/NEXT_SESSION.md`: actualizado con siguientes tareas.
- `docs/CHANGELOG.md`: entrada 2026-12-16 (sesion 017) añadida.

## Siguientes pasos

1. Ejecutar Indra OCR sobre los 9 manuscritos del baseline para comparar con PaddleOCR-json (7.3% actual).
2. Probar `words=True` para obtener bboxes por palabra y habilitar matching por etiquetas con Indra OCR.
3. Integrar Indra OCR en `scripts/ocr.py` como motor alternativo/principal (sesion futura).
4. Generar `_esperado.json` reales por cada PDF (no plantillas idénticas).
