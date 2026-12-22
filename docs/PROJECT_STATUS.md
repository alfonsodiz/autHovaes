# PROJECT STATUS

## Fase actual

**Implementación** (no «Definición de arquitectura»). La fase de arquitectura está cerrada con las ADR-001 y ADR-003 aceptadas y documentadas. El pipeline OCR mínimo (PDF → imagen) está funcionando en modo de prueba.

- Fase: **Implementación**
- Documentación: castellano (sin cambiar la política de traducción)
- Repositorio: `https://github.com/alfonsodiz/autHovaes` (privado)

## Completado

- [x] Estructura documental
- [x] Catálogo territorial cargado y analizado (317 concellos, 3.790 localidades, 34.164 lugares)
- [x] Decisión de matching por niveles (ADR-002)
- [x] Contrato JSON de salida definido (`DATA_MODEL.md`)
- [x] Comportamiento del formulario ED434A observado y selectores documentados (`FORM_ANALYSIS.md`)
- [x] Traducción al castellano de los 21 ficheros `.md`
- [x] Corrección de mojibake en `CATALOGS.md`, `DATA_MODEL.md`, `DEVELOPMENT_ENVIRONMENT.md`
- [x] `GLOSARIO.md` creado
- [x] ADR-001: runtime OCR (PaddleOCR-json + HTTP local + `.bat` manual + fichero de estado `%TEMP%`)
- [x] ADR-003: extracción PDF → imagen (`pypdfium2`)
- [x] `OCR_PIPELINE.md` completado (umbrales, N, duplicados)
- [x] `DEPLOYMENT_CONSTRAINTS.md` actualizado (Native Messaging descartado, HTTP local documentado, bundle permitido)
- [x] Implementación del pipeline OCR mínimo
  - `scripts/ocr.py`: PDF → imagen PNG (pypdfium2, 300 DPI configurable)
  - `iniciar_ocr.bat`: lanza `python.exe scripts/ocr.py`
  - `scripts/__init__.py`: paquete de `scripts/`
- [x] Matching por palabras clave con variantes en castellano (nombre, apellido, tipo de vía, fecha de nacimiento, etc.)
- [x] Corrección de 5 falsos positivos en matching por palabras clave (`MATCHING_ANALYSIS_2.md`)
  - Tolerancia vertical reducida de `6 * altura_e` a `3 * altura_e`
  - `es_valor_valido` descarta `nomeRepresentante` < 4 caracteres
- [x] Baseline con PDFs manuscritos (`MATCHING_BASELINE_MANUSCRITOS.md`): ~49% coherencia, campos críticos (`dni`, `cp`, `dataNacemento`, `telefono`) no detectados.
- [x] Baseline con PDFs mecanografiados (`MATCHING_BASELINE_MECANOGRAFADOS.md`, `MATCHING_ANALYSIS.md`): 100% coherencia en campos detectados
- [x] Implementación del pipeline OCR mínimo
  - `scripts/ocr.py`: PDF → imagen PNG (pypdfium2, 300 DPI configurable)
  - `iniciar_ocr.bat`: lanza `python.exe scripts/ocr.py`
  - `scripts/__init__.py`: paquete de `scripts/`
- [x] Prueba de humo con `solicitude-001.pdf` (2473 × 3378 px, A4 a 300 DPI)
- [x] Repositorio GitHub privado (`https://github.com/alfonsodiz/autHovaes`) con implementación mínima
- [x] Commit `28722d4`: «Pipeline OCR mínimo: PDF -> imagen con pypdfium2 (300 DPI)»

## En curso

- [ ] Probar los dos PDFs restantes (`solicitude-002`, `solicitude-003`) y verificar visualmente la rasterización de `scripts/ocr.py`.
- [ ] Integrar PaddleOCR-json en el pipeline (imagen → texto OCR).
- [ ] Normalización de texto.
- [x] Matching territorial (Levenshtein + validación por prefijo INE): implementado en `scripts/ocr.py` y ejecutado sobre los 5 PDFs de ejemplo (`docs/validation/MATCHING_TERRITORIAL_ANALYSIS.md`).
- [x] Ajuste de umbral de corrección de 0.85 a 0.80; recuperado `mecanografiado-001` (concello "Carballiño (O)" 32019, score 0.8333) (`docs/validation/MATCHING_TERRITORIAL_ANALYSIS_2.md`).
- [ ] Contrato JSON (`DATA_MODEL.md` como fichero, no solo como documento).
- [x] Extensión Chrome (`manifest.json`, `background.js`, `content.js`, `popup.html`) — implementada (Opción A: precarga mínima). Informe en `docs/validation/CHROME_EXTENSION_ANALYSIS.md`. Pendiente: prueba real contra el formulario ED434A.
- [x] Baseline riguroso con 16 PDFs (7 mecanografiados + 9 manuscritos) comparados contra `_esperado.json` (`docs/validation/BASELINE_16PDFS.md`). Precisión global 27.9% (34.9% con variación).
- [x] Prueba exhaustiva de TrOCR handwritten (ONNX) sobre los 911 recortes de los 9 manuscritos (`docs/validation/TROCR_HANDWRITTEN_ANALYSIS.md`). Resultado: TrOCR 2.96% vs PaddleOCR 6.7% — NO mejora, no se integra.
- [ ] Mapeo `codAnoAcademico` → año (pendiente de recibir el JSON del formulario).

## Pendiente

- [x] Ejecutar Indra OCR sobre todos los 7 mecanografiados del baseline para obtener precisión estadística rigurosa: 89.44% (informe en `docs/validation/INDRA_OCR_MECANOGRAFIADOS_ANALYSIS.md`).
- [x] Ejecutar Indra OCR sobre todos los 9 manuscritos del baseline: 35.27% (informe en `docs/validation/INDRA_OCR_MANUSCRITOS_ANALYSIS.md`).
- [x] Probar `words=True` para obtener bboxes por palabra y habilitar matching por etiquetas con Indra OCR (informe en `docs/validation/INDRA_OCR_WORDS_ANALYSIS.md`).
- [x] Probar `words=True` sobre TODOS los 16 PDFs del baseline para validar mejora en matching (informe en `docs/validation/INDRA_OCR_WORDS_TODOS_ANALYSIS.md`). Resultado: precisión idéntica a `words=False` (89.44% / 35.27%), bboxes disponibles en todos los PDFs.
- [x] Integrar Indra OCR (con `words=True`) en `scripts/ocr.py` sustituyendo a PaddleOCR-json. Resultado: 90.68% (mecanografiados), 38.16% (manuscritos), 61.14% global (informe en `docs/validation/INDRA_OCR_INTEGRATION_ANALYSIS.md`).
- [x] **Modo de depuración (`--debug`) en `scripts/ocr.py`**: genera `_p1.png`, `_bboxes.png`, `_debug.json` (informe en `docs/validation/DEBUG_MODE_ANALYSIS.md`).
- [x] **Modo de depuración en `servidor_ocr.py`**: endpoint `/ocr` acepta `pdf_base64`, `debug=true`, devuelve imágenes en base64.
- [x] **Modo de depuración en extensión Chrome**: botón seleccionar PDF en `popup.html`, lógica en `popup.js` y `background.js`, permiso `downloads` en `manifest.json`.
- [x] **Mejora matching por etiquetas en `scripts/ocr.py`**: `ETIQUETAS` ampliada (+50 variantes), restricciones geométricas relajadas, `es_valor_valido()` más permisivo. Resultado: 14/26 campos (~54%) vs 7/26 antes (~27%). Informe en `docs/validation/MATCHING_IMPROVEMENT_ANALYSIS.md`.
- [x] **Mejora matching territorial en `scripts/ocr.py`**: `aplicar_matching_territorial_mejorado()` con inferencia de provincia del CP, matching por proximidad, filtrado jerárquico, casos especiales CP.
- [x] **Precarga de comboboxes en `extension/content.js`**: `setearSelect()` actualiza input visible (`*_input`), nueva función `setearCombobox()`, `precargarTerritorial()` usa `setearCombobox`.
- [ ] Integrar `indra-ocr` como motor alternativo para manuscritos y como motor principal para mecanografiados (análisis en `docs/validation/INDRA_OCR_ANALYSIS.md`, `docs/validation/INDRA_OCR_MECANOGRAFIADOS_ANALYSIS.md` y `docs/validation/INDRA_OCR_MANUSCRITOS_ANALYSIS.md`): reutilizar anclaje por palabras clave, validación de formato por campo y matching territorial; `status: "review"` en todos los campos. No modificar `scripts/ocr.py` hasta la sesión de integración.
- [ ] Implementar matching por etiquetas con bboxes en `scripts/ocr.py` (sesion futura).
- [ ] Licencia del proyecto (o confirmar que se mantiene sin licencia).
- [ ] (A medio plazo) Extractor propio del Nomenclátor para sustituir el catálogo de Hovaes (escenario C).
- [ ] Generar `_esperado.json` reales por cada manuscrito (actualmente son plantillas idénticas de `mecanografiado-001.pdf`) para obtener precisión absoluta fiable en pruebas de OCR de manuscritos.

## Riesgos

- Precisión OCR en manuscrito (estudio externo: menos del 30% con PaddleOCR; probable reformulación como «pre-relleno asistido con revisión total»).
- Encoding UTF-8 sin BOM: lectura explícita obligatoria.
- 23 duplicados de parroquia/lugar requieren desambiguación por el usuario.
- Licencia del catálogo original no confirmada. Mitigación: catálogo fuera del repo; sustitución a medio plazo por extracto del Nomenclátor.
- Carga dinámica de los selects del formulario: la extensión debe esperar y disparar `change` en cascada.
- HTTP local: servidor implementado en `scripts/servidor_ocr.py` (RequestHandler, ServidorOCR, main, CORS estricto, token, timeout 30 min, instancia única, fichero de estado en `%TEMP%`). Informe en `docs/validation/HTTP_LOCAL_ANALYSIS.md`.
- Prueba visual pendiente de los PDFs `solicitude-002` y `solicitude-003`.