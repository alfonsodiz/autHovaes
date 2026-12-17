# SESSION-012 — Análisis de `indra-ocr` como fallback para manuscritos

## Fecha
2026-12-09

## Objetivo
Analizar el resultado de `indra-ocr` sobre la imagen completa de `manuscrito-001_p1.png`, compararlo con el `_esperado.json` de `manuscrito-001` y con el resultado del pipeline actual (PaddleOCR-json + matching), y generar un informe de viabilidad y propuesta de integración. No modificar `scripts/ocr.py` en esta sesión.

## Ficheros generados
- `recursos/salida/indra_manuscrito-001_raw.txt`: texto crudo devuelto por `indra-ocr.load(...).convert()` sobre `manuscrito-001_p1.png` (UTF-8 sin BOM).
- `docs/validation/INDRA_OCR_ANALYSIS.md`: informe de análisis con tabla comparativa, análisis de errores, evaluación de viabilidad y propuesta de integración.

## Resultados del análisis
| Métrica | indra-ocr | Pipeline actual (PaddleOCR) |
|---------|-----------|-----------------------------|
| Campos detectados (de 26) | ~18 | 4 |
| Correctos exactos | 4 | 0 |
| Parcial / casi | ~9 | 0 |
| Incorrectos | ~5 | 4 |
| Vacíos / no detectados | ~8 | 22 |

- `indra-ocr` detecta mucho más texto manuscrito que PaddleOCR-json (aprox. 4× más campos con valor), confirmando la prueba preliminar.
- Errores principales de `indra-ocr`: dígitos/letra confundidos (`dni`, `telefono`, `cp`, `dataNacemento`, `anoAcademico`), letras faltantes (`nome`, `concello`), sustitución de caracteres similares (`nomeVia`, `localidade`, `paisTitulo`), texto largo con espacios (`correo`), campos yuxtapuestos (`telefono`+`telefonoMovil`), falsos positivos (`bloque`, `examesOficiales`) y no detección (`tipoVia`, `andar`, `tituloEstranxeiro`, `nomeCentro`).
- Veredicto: viable como motor de fallback específico para manuscritos; no como sustituto de PaddleOCR-json en mecanografiados. Todo valor con `status: "review"`; requiere revisión del usuario.

## Informe de análisis
`docs/validation/INDRA_OCR_ANALYSIS.md`.

## Ficheros modificados
- Ningún fichero de código (`scripts/ocr.py` sin cambios en esta sesión).
- Solo documentación nueva y documentación de sesión.

## Documentación actualizada
- `docs/validation/INDRA_OCR_ANALYSIS.md`: nuevo (informe de análisis).
- `docs/sessions/SESSION-012.md`: nuevo (este registro).
- `docs/HANDOVER.md`: notas de sesión 012 añadidas.
- `docs/PROJECT_STATUS.md`: integración de `indra-ocr` como fallback añadida a pendiente.
- `docs/NEXT_SESSION.md`: tarea de integración de `indra-ocr` añadida.
- `docs/CHANGELOG.md`: entrada 2026-12-09 (sesión 012) añadida.

## Verificación final
- El informe `INDRA_OCR_ANALYSIS.md` existe con las tablas solicitadas (comparativa, errores, viabilidad, integración, conclusión, checklist).
- El texto crudo de `indra-ocr` se generó ejecutando `scripts/probar_indra.py` con el Python portable.
- `scripts/ocr.py` no fue modificado.
- Todos los ficheros de documentación existen y son UTF-8 sin BOM.

---

## Sesión adicional — Prueba exhaustiva de TrOCR handwritten (ONNX)

### Fecha
2026-12-14

### Objetivo
Ejecutar una prueba exhaustiva del modelo TrOCR handwritten (`ifesther/trocr-spanish-handwritten`, exportado a ONNX en `trocr-handwritten-onnx/`) sobre TODOS los recortes de detección de PaddleOCR-json de los 9 manuscritos (`manuscrito-001` a `manuscrito-009`), para evaluar la precisión real del modelo. No modificar `scripts/ocr.py` en esta sesión.

### Ficheros generados
- `scripts/probar_trocr_handwritten_todos.py`: script de prueba exhaustiva (nuevo).
- `recursos/salida/trocr_handwritten_todos.json`: resultados detallados por detección (nuevo).
- `docs/validation/TROCR_HANDWRITTEN_ANALYSIS.md`: informe de análisis con tablas (nuevo).

### Resultados del análisis

| Métrica | PaddleOCR-json | TrOCR handwritten (ONNX) | Diferencia |
|---------|---------------|--------------------------|------------|
| Total detecciones | 911 | 911 | — |
| Detecciones correctas | 61 | 27 | −34 |
| Detecciones incorrectas | 849 | 883 | +34 |
| Detecciones vacías | 1 | 1 | 0 |
| Precisión | 6.7% | 2.96% | −3.73 pp |

Por manuscrito, TrOCR handwritten no supera a PaddleOCR-json en ninguno de los 9 casos:
- manuscrito-001: Paddle 13.1% vs TrOCR 4.0%
- manuscrito-002: Paddle 5.1% vs TrOCR 3.1%
- manuscrito-003: Paddle 9.7% vs TrOCR 1.0%
- manuscrito-004: Paddle 4.8% vs TrOCR 1.0%
- manuscrito-005: Paddle 12.0% vs TrOCR 6.0%
- manuscrito-006: Paddle 4.0% vs TrOCR 3.0%
- manuscrito-007: Paddle 2.9% vs TrOCR 2.0%
- manuscrito-008: Paddle 5.9% vs TrOCR 4.0%
- manuscrito-009: Paddle 2.9% vs TrOCR 2.9%

### Veredicto
**TrOCR handwritten NO mejora la precisión en manuscritos.** Obtiene 2.96% frente al 6.7% de PaddleOCR-json sobre los mismos recortes (−3.73 pp). No merece la pena integrarlo como motor OCR ni como fallback para manuscritos basándose en esta prueba exhaustiva.

> Nota: los ficheros `_esperado.json` de los manuscritos son plantillas idénticas (fuente: `mecanografiado-001.pdf`), por lo que la precisión ABSOLUTA es indicativa, no real. La comparación RELATIVA PaddleOCR vs TrOCR sobre los mismos recortes sí es válida.

### Ficheros modificados
- Ningún fichero de código (`scripts/ocr.py` sin cambios en esta sesión).
- Solo documentación nueva y documentación de sesión.

### Documentación actualizada
- `docs/validation/TROCR_HANDWRITTEN_ANALYSIS.md`: nuevo (informe de análisis).
- `docs/sessions/SESSION-012.md`: actualizado (este registro, sesión adicional).
- `docs/HANDOVER.md`: notas de sesión 013 añadidas.
- `docs/PROJECT_STATUS.md`: prueba de TrOCR handwritten marcada como completada (no se integra).
- `docs/NEXT_SESSION.md`: tareas completadas y riesgos actualizados.
- `docs/CHANGELOG.md`: entrada 2026-12-14 (sesión 013) añadida.

### Verificación final
- El script `probar_trocr_handwritten_todos.py` existe y se ha ejecutado.
- El JSON `trocr_handwritten_todos.json` existe con la estructura correcta (9 manuscritos + resumen global).
- El informe `TROCR_HANDWRITTEN_ANALYSIS.md` existe con las tablas solicitadas.
- `scripts/ocr.py` no fue modificado.
- Todos los ficheros de documentación existen y son UTF-8 sin BOM.

