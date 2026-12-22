# HANDOVER

## Situación actual

Implementación activa. Fase de arquitectura cerrada (ADR-001, ADR-002, ADR-003). Pipeline OCR completo funcionando: PDF → imagen (pypdfium2) → OCR (PaddleOCR-json) → matching por palabras clave → matching territorial (Levenshtein + validación por prefijo INE sobre el catálogo de Galicia, umbral de corrección 0.80) → JSON en UTF-8 sin BOM. Extensión Chrome implementada (Opción A: precarga mínima) en `extension/`.

## Último trabajo realizado

- Decisiones arquitectónicas publicadas:
  - **ADR-003**: pypdfium2 (Apache/BSD) como rasterizador de PDF (descartado PyMuPDF por riesgo AGPL).
  - **ADR-001**: PaddleOCR-json como motor OCR + HTTP local (`127.0.0.1:puerto efímero`) como mecanismo de comunicación; Native Messaging descartado por requerir registro (`HKCU`).
- Implementación del pipeline OCR mínimo:
  - `scripts/ocr.py`: PDF → imagen PNG con pypdfium2 (300 DPI configurable).
  - `iniciar_ocr.bat`: lanza `python.exe scripts/ocr.py` manualmente.
  - `scripts/__init__.py`: paquete.
  - `recursos/libs/`: `pypdfium2 5.15.2`, `Pillow` (instalados con `pip install --target`).
  - `recursos/python-portable/`: Python Portable 3.14, con `pip` e `import site` activado.
- Prueba de humo: `.\iniciar_ocr.bat recursos\pdfs-exemplo\solicitude-001.pdf` → `C:\autHovaes\recursos\salida\solicitude-001_p1.png` (2473 × 3378 px, correcto).
- `.gitignore` actualizado: `recursos/salida/` y `recursos/pdfs-exemplo/`.
- Commit `28722d4`: «Pipeline OCR mínimo: PDF -> imagen con pypdfium2 (300 DPI)».
- Repositorio GitHub privado sincronizado: `https://github.com/alfonsodiz/autHovaes`.
- Catálogo (`catalogo-hovaes-lugares-galicia-completo.json`), binarios y PDFs de ejemplo fuera del repo (ignorados).
- Sesión 007: matching territorial implementado en `scripts/ocr.py` y ejecutado sobre los 5 PDFs de ejemplo (informe en `docs/validation/MATCHING_TERRITORIAL_ANALYSIS.md`).

## Problemas abiertos

- Extensión Chrome (`manifest.json`, `background.js`, `content.js`, `popup.html`) — implementada (Opción A: precarga mínima) + modo de depuración + precarga de comboboxes (select + input visible). Pendiente: prueba real contra el formulario ED434A de la Xunta de Galicia.
- Baseline con PDFs reales (`OCR_VALIDATION.md`).
- Mapeo `codAnoAcademico` → año (pendiente de recibir el JSON del formulario).
- Prueba visual de los PDFs `solicitude-002` y `solicitude-003`.
- Licencias (proyecto y catálogo original de Hovaes).
- Matching por etiquetas mejorado: ~54% de campos detectados (14 de 26) vs ~27% antes (7 de 26). Ver `docs/validation/MATCHING_IMPROVEMENT_ANALYSIS.md`.
- Matching territorial mejorado: provincia inferida del CP con código INE, concello con código INE mediante matching filtrado.

## Próxima acción recomendada

Continuar la implementación:
1. Probar la extensión Chrome contra el formulario ED434A real (modo desarrollador).
2. Mejorar matching por etiquetas (ampliar ETIQUETAS, relajar geometría, relajar validación de formato).
3. Baseline con PDFs reales.
4. Mapeo `codAnoAcademico` → año.

## Estado

LISTO PARA CONTINUAR

## Notas de la sesión 006

- Baseline de PDFs manuscritos ejecutado y analizado (`manuscrito-001`, `manuscrito-002`, `manuscrito-003`).
- Tasa de coherencia ~49% con manuscritos (frente al ~84-92% con mecanografiados).
- Campos que más fallan: `nome`/`apelidos`, `provincia`/`concello`/`localidade`, `correo`, `tipoVia`/`nomeVia`.
- Campos casi no detectados: `dni`, `cp`, `dataNacemento`, `telefono`.
- Informe: `docs/validation/MATCHING_BASELINE_MANUSCRITOS.md`.

## Notas de la sesión 005

- Corregidos 5 falsos positivos en `scripts/ocr.py`:
  - **Corrección A**: tolerancia vertical reducida de `6 * altura_e` a `3 * altura_e` (línea 430).
  - **Corrección B**: `es_valor_valido` descarta `nomeRepresentante` con menos de 4 caracteres (líneas 324-325).
- Verificado con ambos PDFs mecanografiados (`mecanografiado-001`, `mecanografiado-002`).
- Informe: `docs/validation/MATCHING_ANALYSIS_2.md`.

## Notas de la sesión 007

- Matching territorial implementado y ejecutado sobre los 5 PDFs de ejemplo.
- manuscritoi-001: concello "ourense" y localidade "oorense" corregidos a "Ourense" (32054 / 3205400); provincia "3204" corregida a "Ourense" (32). Confianza 0.8571.
- manuscritoi-002 y 003: sin cambios (OCR demasiado desviado o sin concello detectado; no se introduce ruido).
- mecanografiado-001: sin cambio automático (mejor candidato "O Carballiño" ≈ 0.818 < 0.85).
- mecanografiado-002: coincidencia exacta (Monterrei 32050 / San Cristovo 320500901), confianza 1.0, prefijos INE validados.
- Informe: `docs/validation/MATCHING_TERRITORIAL_ANALYSIS.md`.

## Notas de la sesión 008

- Ajuste del umbral de corrección del matching territorial de 0.85 a 0.80 en `scripts/ocr.py` (`UMBRAL_ACEPTAR_CONCELLO`, `UMBRAL_ACEPTAR_LOCALIDADE`, `UMBRAL_ACEPTAR_LUGAR`).
- Reejecutado el pipeline sobre los 5 PDFs de ejemplo.
- mecanografiado-001: concello "CARBALLINO," corregido a "Carballiño (O)" (32019), score 0.8333 ≥ 0.80; provincia derivada "Ourense" (32). Antes (0.85) no se corregía (score ≈ 0.818 < 0.85).
- manuscrito-001: sin cambios (ya corregido con 0.85).
- manuscrito-002 y 003: sin cambios (OCR demasiado desviado).
- mecanografiado-002: sin cambios (coincidencia exacta, confianza 1.0).
- Ningún campo empeorado; no se detectaron falsos positivos.
- Informe: `docs/validation/MATCHING_TERRITORIAL_ANALYSIS_2.md`.

## Notas de la sesión 009

- Ejecutado el pipeline sobre los 16 PDFs de prueba (7 mecanografiados + 9 manuscritos) con sus correspondientes `_esperado.json`.
- Generado informe de baseline riguroso: `docs/validation/BASELINE_16PDFS.md`.
- Precisión global: 27.9% (correcto exacto), 34.9% (incluyendo variaciones).
- Mecanografiados: precisión 54.4% (63.2% con variación). Manuscritos: precisión 7.3% (12.8% con variación).
- Campos que fallan sistemáticamente (>50%): tipoVia, bloque, andar, porta, parroquia, examesOficiais (100%), dni (87.5%), cp (75%), correo (68.8%), etc.
- Matching territorial: solo 7 de 16 PDFs tienen provincia/concello/localidade correctos (los que OCR leyó bien); el resto queda vacío (sin ruido).
- Ningún `scripts/ocr.py` modificado en esta sesión (solo ejecución y análisis).

## Notas de la sesión 012

- Analizado `indra-ocr` sobre `manuscrito-001_p1.png` (`scripts/probar_indra.py` + Python portable); salida cruda en `recursos/salida/indra_manuscrito-001_raw.txt`.
- Generado `docs/validation/INDRA_OCR_ANALYSIS.md`: tabla comparativa indra-ocr vs `_esperado.json` vs pipeline actual, análisis de errores, evaluación de viabilidad y propuesta de integración.
- Resultado: indra-ocr detecta ~18 de 26 campos (4 exactos) frente a 4 del pipeline actual (0 correctos). Viable como motor de fallback para manuscritos; no como sustituto de PaddleOCR-json en mecanografiados.
- No se modificó `scripts/ocr.py` en esta sesión.
- Próxima acción: integrar `indra-ocr` como fallback para manuscritos (anclaje por palabras clave, validación de formato y matching territorial; `status: "review"` en todos los campos).

## Notas de la sesión 013 (actual)

- Ejecutada prueba exhaustiva de TrOCR handwritten (ONNX) sobre los 911 recortes de PaddleOCR-json de los 9 manuscritos (`scripts/probar_trocr_handwritten_todos.py`).
- Generado `recursos/salida/trocr_handwritten_todos.json` con resultados detallados por detección.
- Generado `docs/validation/TROCR_HANDWRITTEN_ANALYSIS.md` con informe de análisis.
- Resultado: TrOCR handwritten obtiene 2.96% de precisión frente al 6.7% de PaddleOCR-json sobre los mismos recortes (empeora en −3.73 pp). No supera a PaddleOCR en ninguno de los 9 manuscritos.
- Conclusión: no merece la pena integrar TrOCR handwritten como motor OCR ni fallback para manuscritos basándose en esta prueba.
- No se modificó `scripts/ocr.py` en esta sesión.

## Notas de la sesión 016 (actual)

- Instalado `indra-ocr` 1.3.1 en `C:\autHovaes\libs_indra` con Python Portable 3.12 (`C:\autHovaes\python312-temp\python.exe`).
- Reescrito `scripts/probar_indra.py`: ahora prueba Indra OCR sobre `mecanografiado-001.pdf` (antes probaba `manuscrito-001_p1.png`).
- Ejecutada prueba de Indra OCR sobre `mecanografiado-001.pdf`: lee correctamente 21 de 23 campos con valor (91.3% precisión).
- Errores reales: `dni` (Z→7), `andar` (mezclado en tabla).
- Generado `docs/validation/INDRA_OCR_ANALYSIS.md` (sección 9 añadida con el análisis de mecanografiado-001).
- Generado `docs/sessions/SESSION-016.md` (registro de la sesión).
- Conclusión: Indra OCR mejora claramente la precisión en mecanografiados respecto a PaddleOCR-json (91.3% vs 54.4%).
- No se modificó `scripts/ocr.py` en esta sesión.

## Notas de la sesión 017 (actual)

- Creado `scripts/probar_indra_todos_mecanografiados.py`: prueba Indra OCR sobre los 7 PDFs mecanografiados del baseline.
- Ejecutado sobre los 7 mecanografiados: precisión global 89.44% (144/161 campos correctos).
- Precisión por PDF: 91.30% (001-005), 86.96% (006), 82.61% (007).
- Errores sistemáticos: `dni` (Z→7, 7/7), `andar` (1º no detectado, 7/7), `concello` (2/7), `correo` (1/7).
- Generado `recursos/salida/indra_mecanografiados_resultados.json` con resultados detallados por PDF y campo.
- Generado `docs/validation/INDRA_OCR_MECANOGRAFIADOS_ANALYSIS.md` con informe de análisis completo.
- Generado `docs/sessions/SESSION-017.md` (registro de la sesión).
- Conclusión: Indra OCR es viable como motor principal para formularios mecanografiados (89.44% vs 54.4% de PaddleOCR-json).
- No se modificó `scripts/ocr.py` en esta sesión.

## Notas de la sesión 018 (actual)

- Creado `scripts/probar_indra_todos_manuscritos.py`: prueba Indra OCR sobre los 9 PDFs manuscritos del baseline.
- Ejecutado sobre los 9 manuscritos: precisión global 35.27% (73/207 campos correctos).
- Precisión por PDF: 52.17% (001), 30.43% (002), 39.13% (003), 39.13% (004), 34.78% (005), 21.74% (006), 30.43% (007), 43.48% (008), 26.09% (009).
- Errores sistemáticos: `dni`, `correo`, `concello`, `cp`, `andar`, `nomeCentro`, `tituloEstranxeiro` (0/9 correctos cada uno).
- Campos con 100% de acierto: `tipoVia`, `porta`, `sexo`.
- Generado `recursos/salida/indra_manuscritos_resultados.json` con resultados detallados por PDF y campo.
- Generado `docs/validation/INDRA_OCR_MANUSCRITOS_ANALYSIS.md` con informe de análisis completo.
- Generado `docs/sessions/SESSION-018.md` (registro de la sesión).
- Conclusión: Indra OCR mejora claramente en manuscritos (35.27% vs 7.3% PaddleOCR-json vs 2.96% TrOCR) pero no es suficiente como motor principal; recomendado como fallback para manuscritos.
- No se modificó `scripts/ocr.py` en esta sesión.

## Notas de la sesión 019 (actual)

- Creado `scripts/probar_indra_words.py`: prueba Indra OCR con `words=True` sobre `mecanografiado-001` y `manuscrito-001`.
- Ejecutado: `words=True` devuelve 344 palabras (mecanografiado) y 335 palabras (manuscrito) con bboxes precisos.
- El texto plano es idéntico con y sin `words=True` (no hay mejora en reconocimiento OCR).
- DNI se lee como "123456787" (Z→7) tanto con como sin `words=True`: error de reconocimiento, no de segmentación.
- `words=True` habilita matching por etiquetas basado en coordenadas (bboxes por palabra).
- Generado `recursos/salida/indra_words_resultados.json` con resultados resumidos.
- Generado `docs/validation/INDRA_OCR_WORDS_ANALYSIS.md` con informe de análisis completo.
- Generado `docs/sessions/SESSION-019.md` (registro de la sesión).
- Conclusión: `words=True` es viable para el pipeline (sin coste extra, habilita matching por coordenadas) pero no corrige errores de reconocimiento.
- No se modificó `scripts/ocr.py` en esta sesión.

## Notas de la sesión 020 (actual)

- Creado `scripts/probar_indra_words_todos.py`: prueba Indra OCR con `words=True` sobre TODOS los 16 PDFs del baseline (7 mecanografiados + 9 manuscritos).
- Ejecutado: resultados idénticos a `words=False` porque el texto extraído es el mismo.
- Precisión mecánografiados: 89.44% (144/161). Precisión manuscritos: 35.27% (73/207). Precisión global: 58.97% (217/368).
- Generado `recursos/salida/indra_words_todos_resultados.json` con resultados detallados por PDF y campo.
- Generado `docs/validation/INDRA_OCR_WORDS_TODOS_ANALYSIS.md` con informe de análisis completo.
- Conclusión: `words=True` mantiene la precisión (89.44% / 35.27%) y habilita matching posicional por bboxes en todos los 16 PDFs.
- No se modificó `scripts/ocr.py` en esta sesión.

## Notas de la sesión 021 (actual)

- Modificado `scripts/ocr.py`: Indra OCR (con `words=True`) sustituye a PaddleOCR-json como motor OCR del pipeline.
  - Eliminado: `subprocess`, `pypdfium2`, `_PADDLE_OCR_JSON`, `ejecutar_paddleocr_json()`, `extraer_primera_pagina_como_imagen()`.
  - Añadido: `indra_ocr` import, `ejecutar_indra_ocr()` con `words=True`, adaptación de `centro_bbox()` para formato de bbox de Indra `[x0,y0,x1,y1]`.
  - Modificado: `main()` usa `ejecutar_indra_ocr()` directamente sobre el PDF.
  - No modificado: `asignar_etiquetas_a_campos()`, `aplicar_matching_territorial()`, `es_valor_valido()`, contrato JSON de salida.
- Ejecutado el pipeline integrado sobre los 16 PDFs: precisión 90.68% (mecanografiados), 38.16% (manuscritos), 61.14% global.
- Generado `recursos/salida/indra_integrado_todos_resultados.json` con resultados detallados.
- Generado `docs/validation/INDRA_OCR_INTEGRATION_ANALYSIS.md` con informe de integración.
- Conclusión: Indra OCR mejora claramente sobre PaddleOCR-json (+36.28 pp en mecanografiados, +30.86 pp en manuscritos). Viable como motor principal para mecanografiados y fallback para manuscritos.


## Notas de sesión 022 (completada en sesión 023)

- **Servidor HTTP local**: completado en `scripts/servidor_ocr.py`:
  - Implementado: clase `RequestHandler` (endpoints `/ocr` y `/status`), clase `ServidorOCR` (timeout, instancia única, cleanup), función `main()`, validación de CORS y token.
  - Pruebas superadas: socket, fichero de estado en `%TEMP%` con `{porto, token, pid}`, endpoint `POST /ocr` con JSON, validación de token (401 sin token), CORS estricto, OPTIONS preflight.
  - `iniciar_ocr.bat` actualizado: lanza el servidor HTTP sin argumentos; con ruta de PDF ejecuta OCR una sola vez.
  - Informe de validación: `docs/validation/HTTP_LOCAL_ANALYSIS.md`.