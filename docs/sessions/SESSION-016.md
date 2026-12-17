# SESSION-016 — Prueba de Indra OCR sobre mecanografiado-001

## Fecha

2026-12-16

## Objetivo

Probar Indra OCR (indra-ocr 1.3.1, ONNX Runtime, CPU) sobre el PDF
mecanografiado-001 y comparar el resultado con el _esperado.json y con
PaddleOCR-json (precision actual en mecanografiados: 54.4%).

## Ficheros generados

- `scripts/probar_indra.py`: script de prueba de Indra OCR sobre el PDF.
- `docs/validation/INDRA_OCR_ANALYSIS.md`: informe de analisis.

## Resultados del analisis

| Metrica | Valor |
|---------|-------|
| Version indra-ocr | 1.3.1 |
| Python | 3.12 portable (C:\autHovaes\python312-temp\python.exe) |
| Libs destino | C:\autHovaes\libs_indra |
| Instalacion pip | OK (indra-ocr + onnxruntime + huggingface_hub + pypdfium2 + opencv + numpy) |
| Import OK | Si |
| Precision en mecanografiado-001 | 21/23 campos con valor = 91.3% |
| Errores reales | dni (Z->7), andar (mezclado en tabla) |
| PaddleOCR-json precision (baseline) | 54.4% en mecanografiados |
| Conclusión | Indra OCR mejora claramente en mecanografiados |

## Ficheros modificados

- `scripts/probar_indra.py`: reescrito (antes probaba manuscrito-001_p1.png con PaddleOCR-json, ahora prueba mecanografiado-001.pdf con Indra OCR).
- `docs/validation/INDRA_OCR_ANALYSIS.md`: nuevo (informe de analisis).
- `docs/HANDOVER.md`: actualizado con resultado de Indra OCR.
- `docs/PROJECT_STATUS.md`: actualizado (Indra OCR probado, mejora en mecanografiados).
- `docs/NEXT_SESSION.md`: actualizado con siguientes tareas.
- `docs/CHANGELOG.md`: entrada 2026-12-16 (sesion 016) añadida.

## Veredicto

Indra OCR lee correctamente 21 de 23 campos con valor (~91%) en
mecanografiado-001, muy por encima del 54.4% de PaddleOCR-json.
Recomendado para integracion como motor principal en mecanografiados.

No se modifico `scripts/ocr.py` en esta sesion.

## Siguientes pasos

1. Ejecutar Indra OCR sobre todos los 7 mecanografiados del baseline para precision estadistica.
2. Probar `words=True` para obtener bboxes por palabra y habilitar matching por etiquetas.
3. Evaluar Indra OCR en manuscritos (baseline actual: 7.3% con PaddleOCR-json).
4. Considerar integrar Indra OCR en `scripts/ocr.py` como motor alternativo/principal.
