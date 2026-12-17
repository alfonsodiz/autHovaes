# SESSION-018 — Validación de Indra OCR sobre los 9 PDFs manuscritos

## Fecha

2026-12-16

## Objetivo

Validar Indra OCR (indra-ocr 1.3.1, ONNX Runtime, CPU) sobre los 9 PDFs
manuscritos del baseline (`manuscrito-001` a `manuscrito-009`) y comparar
la precisión global con PaddleOCR-json (7.3% en manuscritos) y TrOCR
handwritten (2.96%).

## Ficheros generados

- `scripts/probar_indra_todos_manuscritos.py`: script de prueba sobre los 9 PDFs.
- `recursos/salida/indra_manuscritos_resultados.json`: resultados detallados por PDF y campo.
- `docs/validation/INDRA_OCR_MANUSCRITOS_ANALYSIS.md`: informe de analisis.

## Resultados del analisis

| Metrica | Valor |
|---------|-------|
| Version indra-ocr | 1.3.1 |
| Python | 3.12 portable (C:\autHovaes\python312-temp\python.exe) |
| Libs destino | C:\autHovaes\libs_indra |
| PDFs procesados | 9 |
| Total campos con valor esperado | 207 (23 x 9) |
| Correctos | 73 |
| Incorrectos | 134 |
| Null correctamente no detectados | 27 |
| Precision global | 35.27% |
| PaddleOCR-json precision (baseline) | 7.3% en manuscritos |
| TrOCR handwritten precision | 2.96% |
| Mejora absoluta vs PaddleOCR-json | +27.97 pp |
| Mejora absoluta vs TrOCR handwritten | +32.31 pp |

### Precision por PDF

| PDF | Precision |
|-----|-----------|
| manuscrito-001.pdf | 52.17% |
| manuscrito-002.pdf | 30.43% |
| manuscrito-003.pdf | 39.13% |
| manuscrito-004.pdf | 39.13% |
| manuscrito-005.pdf | 34.78% |
| manuscrito-006.pdf | 21.74% |
| manuscrito-007.pdf | 30.43% |
| manuscrito-008.pdf | 43.48% |
| manuscrito-009.pdf | 26.09% |

### Campos con tasa de acierto 0% (9/9 incorrectos)

`dni`, `correo`, `concello`, `cp`, `andar`, `nomeCentro`, `tituloEstranxeiro`

### Campos con tasa de acierto 100% (9/9 correctos)

`tipoVia`, `porta`, `sexo`

## Veredicto

**SI, Indra OCR mejora claramente en manuscritos respecto a PaddleOCR-json y TrOCR handwritten** (35.27% vs 7.3% vs 2.96%), pero la precision sigue siendo baja para usarse como motor principal sin revisión intensiva del usuario.

Recomendado como motor de fallback específico para manuscritos, no como sustituto de PaddleOCR-json (que sigue siendo mejor en mecanografiados: 89.44%).

No se modifico `scripts/ocr.py` en esta sesion.

## Ficheros modificados

- `scripts/probar_indra_todos_manuscritos.py`: nuevo.
- `docs/validation/INDRA_OCR_MANUSCRITOS_ANALYSIS.md`: nuevo (informe de analisis).
- `docs/sessions/SESSION-018.md`: nuevo (este registro).
- `docs/HANDOVER.md`: actualizado con resultado de Indra OCR sobre manuscritos.
- `docs/PROJECT_STATUS.md`: actualizado (Indra OCR validado en manuscritos, 35.27% precision).
- `docs/NEXT_SESSION.md`: actualizado con siguientes tareas.
- `docs/CHANGELOG.md`: entrada 2026-12-16 (sesion 018) añadida.

## Siguientes pasos

1. Integrar Indra OCR en `scripts/ocr.py` como motor alternativo para manuscritos y principal para mecanografiados (sesion futura).
2. Probar `words=True` para obtener bboxes por palabra y habilitar matching por etiquetas con Indra OCR.
3. Generar `_esperado.json` reales por cada PDF (no plantillas idénticas).
