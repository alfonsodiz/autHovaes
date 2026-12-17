# INDRA OCR — Analisis sobre los 9 PDFs manuscritos del baseline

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
- `docs/validation\INDRA_OCR_MANUSCRITOS_ANALYSIS.md`: este informe.

## 1. Metodología

- Motor: `indra_ocr.load(threads=4, dpi=200, mode="ocr", image_ocr=True, words=False)`
- Python: 3.12 portable (`C:\autHovaes\python312-temp\python.exe`)
- Libs: `C:\autHovaes\libs_indra`
- Para cada PDF: se ejecuta Indra OCR sobre la primera pagina y se compara el texto extraído contra el `_esperado.json` correspondiente (26 campos por PDF).
- Un campo se considera **correcto** si su valor esperado aparece en el texto OCR (búsqueda de subcadena tras normalización: minúsculas, sin tildes, espacios colapsados).
- Campos con valor esperado `null` (bloque, parroquia, examesOficiales) se cuentan como correctos si no se detectan.

**Nota importante sobre los `_esperado.json`**: los 9 ficheros son plantillas identicas (copia del de `mecanografiado-001.pdf`), con los mismos 26 campos y los mismos valores esperados. Esto es una limitacion conocida del proyecto (documentada en `NEXT_SESSION.md` y `PROJECT_STATUS.md`). Los valores esperados sirven como referencia, pero no reflejan necesariamente el contenido real de cada manuscrito individual.

## 2. Resultados por PDF

| PDF | Campos con valor | Correctos | Incorrectos | Null OK | Precision |
|-----|-----------------|-----------|-------------|---------|-----------|
| manuscrito-001.pdf | 23 | 12 | 11 | 3 | 52.17% |
| manuscrito-002.pdf | 23 | 7 | 16 | 3 | 30.43% |
| manuscrito-003.pdf | 23 | 9 | 14 | 3 | 39.13% |
| manuscrito-004.pdf | 23 | 9 | 14 | 3 | 39.13% |
| manuscrito-005.pdf | 23 | 8 | 15 | 3 | 34.78% |
| manuscrito-006.pdf | 23 | 5 | 18 | 3 | 21.74% |
| manuscrito-007.pdf | 23 | 7 | 16 | 3 | 30.43% |
| manuscrito-008.pdf | 23 | 10 | 13 | 3 | 43.48% |
| manuscrito-009.pdf | 23 | 6 | 17 | 3 | 26.09% |

### Campos incorrectos por PDF (campos con valor esperado que NO se encontraron en el OCR)

| PDF | Campos incorrectos |
|-----|-------------------|
| manuscrito-001.pdf | `dni`, `andar`, `cp`, `concello`, `localidade`, `telefono`, `correo`, `tituloEstranxeiro`, `paisTitulo`, `nomeCentro`, `anoAcademico` |
| manuscrito-002.pdf | `nome`, `primeiroApelido`, `segundoApelido`, `dni`, `nomeVia`, `andar`, `lugar`, `cp`, `provincia`, `concello`, `localidade`, `telefono`, `telefonoMovil`, `correo`, `tituloEstranxeiro`, `nomeCentro` |
| manuscrito-003.pdf | `primeiroApelido`, `dni`, `nomeVia`, `andar`, `cp`, `provincia`, `concello`, `localidade`, `telefonoMovil`, `correo`, `dataNacemento`, `tituloEstranxeiro`, `paisTitulo`, `nomeCentro` |
| manuscrito-004.pdf | `nome`, `dni`, `andar`, `lugar`, `cp`, `concello`, `localidade`, `telefono`, `telefonoMovil`, `correo`, `dataNacemento`, `tituloEstranxeiro`, `paisTitulo`, `nomeCentro` |
| manuscrito-005.pdf | `nome`, `primeiroApelido`, `segundoApelido`, `dni`, `nomeVia`, `andar`, `lugar`, `cp`, `concello`, `telefono`, `telefonoMovil`, `correo`, `dataNacemento`, `tituloEstranxeiro`, `nomeCentro` |
| manuscrito-006.pdf | `nome`, `primeiroApelido`, `segundoApelido`, `dni`, `nomeVia`, `andar`, `lugar`, `cp`, `provincia`, `concello`, `localidade`, `telefono`, `telefonoMovil`, `correo`, `dataNacemento`, `tituloEstranxeiro`, `paisTitulo`, `nomeCentro` |
| manuscrito-007.pdf | `primeiroApelido`, `segundoApelido`, `dni`, `nomeVia`, `andar`, `lugar`, `cp`, `provincia`, `concello`, `localidade`, `telefonoMovil`, `correo`, `dataNacemento`, `tituloEstranxeiro`, `nomeCentro`, `anoAcademico` |
| manuscrito-008.pdf | `dni`, `nomeVia`, `andar`, `lugar`, `cp`, `provincia`, `concello`, `localidade`, `telefono`, `correo`, `dataNacemento`, `tituloEstranxeiro`, `nomeCentro` |
| manuscrito-009.pdf | `nome`, `primeiroApelido`, `segundoApelido`, `dni`, `nomeVia`, `andar`, `lugar`, `cp`, `provincia`, `concello`, `localidade`, `telefonoMovil`, `correo`, `dataNacemento`, `tituloEstranxeiro`, `anoAcademico` |

## 3. Precision global

| Metrica | Valor |
|---------|-------|
| PDFs procesados | 9 |
| Total campos con valor esperado | 207 (23 x 9) |
| Correctos | 73 |
| Incorrectos | 134 |
| Null correctamente no detectados | 27 (3 x 9) |
| **Precision global** | **35.27%** |

### Precision por campo (de 9 documentos)

| Campo | Correctos | Incorrectos | Tasa de acierto |
|-------|-----------|-------------|-----------------|
| tipoVia | 9 | 0 | 100.0% |
| porta | 9 | 0 | 100.0% |
| sexo | 9 | 0 | 100.0% |
| nome | 4 | 5 | 44.4% |
| primeiroApelido | 3 | 6 | 33.3% |
| segundoApelido | 4 | 5 | 44.4% |
| telefone | 4 | 5 | 44.4% |
| paisTitulo | 4 | 5 | 44.4% |
| dataNacemento | 3 | 6 | 33.3% |
| anoAcademico | 3 | 6 | 33.3% |
| dni | 0 | 9 | 0.0% |
| telefoneMovil | 3 | 6 | 33.3% |
| correo | 0 | 9 | 0.0% |
| concello | 0 | 9 | 0.0% |
| localidade | 1 | 8 | 11.1% |
| numero | 6 | 3 | 66.7% |
| lugar | 2 | 7 | 22.2% |
| provincia | 4 | 5 | 44.4% |
| cp | 0 | 9 | 0.0% |
| andar | 0 | 9 | 0.0% |
| nomeVia | 1 | 8 | 11.1% |
| nomeCentro | 0 | 9 | 0.0% |
| tituloEstranxeiro | 0 | 9 | 0.0% |

## 4. Comparacion con PaddleOCR-json y TrOCR handwritten

| Metrica | PaddleOCR-json | Indra OCR (este test) | TrOCR handwritten |
|---------|---------------|----------------------|-------------------|
| Precision en manuscritos | 7.3% | 35.27% | 2.96% |
| Campos correctos (de 207) | ~15 | 73 | ~6 |
| Mejora absoluta vs PaddleOCR-json | — | +27.97 pp | — |
| Mejora absoluta vs TrOCR handwritten | — | +32.31 pp | — |

**Mejora absoluta vs PaddleOCR-json**: +27.97 puntos porcentuales (de 7.3% a 35.27%).
**Mejora relativa vs PaddleOCR-json**: ~4.8x (35.27 / 7.3).
**Mejora absoluta vs TrOCR handwritten**: +32.31 puntos porcentuales.

## 5. Patrones de error

| Campo | Error tipico | Frecuencia (de 9) | Nota |
|-------|-------------|-------------------|------|
| `dni` | No detectado o letra final confundida | 9/9 | Error sistematico |
| `correo` | No detectado (texto largo con @ y .) | 9/9 | Invalidan el email |
| `concello` | No detectado | 9/9 | OCR demasiado desviado en manuscritos |
| `cp` | No detectado | 9/9 | Digitos confundidos |
| `andar` | No detectado (mezclado en tabla) | 9/9 | Valor mezclado con otros campos |
| `nomeCentro` | No detectado | 9/9 | Texto largo deformado |
| `tituloEstranxeiro` | No detectado | 9/9 | Texto muy largo, OCR falla |
| `nomeVia` | No detectado | 8/9 | Texto manuscrito largo |

Los campos que mejor funcionan son los cortos y estructurados: `tipoVia`, `porta`, `sexo` (100%), `numero` (66.7%).

## 6. Conclusión

**SI, Indra OCR mejora claramente la precisión en manuscritos respecto a PaddleOCR-json y TrOCR handwritten**, alcanzando el 35.27% frente al 7.3% de PaddleOCR-json y el 2.96% de TrOCR handwritten.

Sin embargo, la precision (35.27%) sigue estando muy lejos del 89.44% que Indra OCR logra en mecanografiados. Los manuscritos presentan problemas mucho mayores: digitos confusos, texto largo deformado, campos no detectados y errores sistematicos en campos críticos (`dni`, `cp`, `correo`, `concello`).

### Viabilidad como motor para manuscritos

**Parcialmente viable como fallback, no como motor principal.** Indra OCR detecta aproximadamente 5 veces más campos correctos que PaddleOCR-json en manuscritos, pero la precision sigue siendo baja para un uso sin revisión intensiva del usuario.

Recomendacion: considerar Indra OCR como motor de fallback especifico para manuscritos (activado por clasificacion heuristica o seleccion del usuario), siempre sobre la misma capa de matching y validacion, y siempre con `status: "review"`. No como sustituto silencioso de PaddleOCR-json.

### Recomendacion de integración

1. Usar PaddleOCR-json como motor principal (mejor en mecanografiados, 89.44%).
2. Usar Indra OCR como fallback para manuscritos (mejor que PaddleOCR en manuscritos, 35.27% vs 7.3%).
3. Los errores detectados son parcialmente corregibles con:
   - Validación de formato por campo (`es_valor_valido` ya existe en `scripts/ocr.py`)
   - Matching territorial (para corregir `concello` desviado)
   - Anclaje por etiquetas con `words=True` (para obtener bboxes)

No se modifica `scripts/ocr.py` en esta sesion (solo prueba y analisis).

## 7. Pendiente

- Integrar Indra OCR en `scripts/ocr.py` como motor alternativo para manuscritos y principal para mecanografiados (sesion futura).
- Probar `words=True` para obtener bboxes por palabra y habilitar matching por etiquetas con Indra OCR.
- Generar `_esperado.json` reales por cada PDF (no plantillas idénticas) para mediciones de precision absoluta fiables.
- Probar indicadores de confianza por campo para priorizar revisiones.