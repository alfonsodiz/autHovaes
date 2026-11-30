# SESSION-009 — Baseline riguroso con 16 PDFs

## Fecha
2026-11-27

## Objetivo
Ejecutar el pipeline OCR sobre los 16 PDFs de prueba (7 mecanografiados + 9 manuscritos) y comparar cada JSON resultante con su correspondiente `_esperado.json`, generando un informe de baseline riguroso.

## Ficheros generados (JSON de salida, UTF-8 sin BOM, tamaño > 0)

Mecanografiados (7):
- `recursos/salida/mecanografiado-001_matching.json` (9857 bytes)
- `recursos/salida/mecanografiado-002_matching.json` (9855 bytes)
- `recursos/salida/mecanografiado-003_matching.json` (9099 bytes)
- `recursos/salida/mecanografiado-004_matching.json` (9332 bytes)
- `recursos/salida/mecanografiado-005_matching.json` (9430 bytes)
- `recursos/salida/mecanografiado-006_matching.json` (8553 bytes)
- `recursos/salida/mecanografiado-007_matching.json` (8144 bytes)

Manuscritos (9):
- `recursos/salida/manuscrito-001_matching.json` (4212 bytes)
- `recursos/salida/manuscrito-002_matching.json` (3818 bytes)
- `recursos/salida/manuscrito-003_matching.json` (5550 bytes)
- `recursos/salida/manuscrito-004_matching.json` (5764 bytes)
- `recursos/salida/manuscrito-005_matching.json` (7347 bytes)
- `recursos/salida/manuscrito-006_matching.json` (5566 bytes)
- `recursos/salida/manuscrito-007_matching.json` (6013 bytes)
- `recursos/salida/manuscrito-008_matching.json` (6907 bytes)
- `recursos/salida/manuscrito-009_matching.json` (6470 bytes)

## Resultados del baseline

| Métrica | Valor |
|---------|-------|
| Total PDFs | 16 (7 mec., 9 man.) |
| Total campos comparados | 416 |
| Campos correctos | 116 (27.9%) |
| Campos correctos + variación | 29 (7.0%) |
| Campos incorrectos | 86 |
| Campos vacíos | 181 |
| Falsos positivos | 4 |
| Precisión global (exacto) | 27.9% |
| Precisión global (con variación) | 34.9% |

Por tipo:
- Mecanografiados: 54.4% correcto (63.2% con variación)
- Manuscritos: 7.3% correcto (12.8% con variación)

Campos que fallan sistemáticamente (>50%): tipoVia, bloque, andar, porta, parroquia, examesOficiais (100%), dni (87.5%), cp (75%), correo (68.8%), nomeVia (62.5%), paisTitulo (62.5%), lugar (56.2%), concello (56.2%), dataNacemento (56.2%), tituloEstranxeiro (56.2%), nomeCentro (56.2%), anoAcademico (56.2%).

Matching territorial: solo 7 de 16 PDFs tienen provincia/concello/localidade correctos (aquellos cuyo OCR leyó bien el territorio); el resto queda vacío, sin introducir ruido.

## Informe de análisis
`docs/validation/BASELINE_16PDFS.md`.

## Ficheros modificados

- Ningún fichero de código (`scripts/ocr.py` sin cambios en esta sesión).
- Solo documentación y JSONs de salida.

## Ficheros de documentación actualizados

- `docs/HANDOVER.md`: notas de sesión 009 añadidas.
- `docs/PROJECT_STATUS.md`: baseline de 16 PDFs marcado como completado.
- `docs/NEXT_SESSION.md`: baseline marcado como completado; siguiente tarea: analizar resultados.
- `docs/CHANGELOG.md`: entrada 2026-11-27 (sesión 009) añadida.

## Verificación final

- Los 16 JSONs se generaron correctamente (tamaño > 0, JSON válido).
- El informe `BASELINE_16PDFS.md` existe con las tablas solicitadas (por PDF, por tipo, por campo, fallos sistemáticos, matching, conclusión).
- Los 6 ficheros de documentación existen y son válidos.
- Ninguna otra parte del código fue modificada.