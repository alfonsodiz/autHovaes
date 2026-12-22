# CHANGELOG

## Formato

### YYYY-MM-DD

#### Added

#### Changed

#### Fixed

#### Decisions

## Registro

### 2026-12-16 (sesión 021)

#### Added
- `scripts/probar_pipeline_indra_todos.py`: script de prueba del pipeline OCR integrado con Indra OCR (words=True) sobre los 16 PDFs del baseline.
- `recursos/salida/indra_integrado_todos_resultados.json`: resultados detallados del pipeline integrado (368 campos con valor esperado, 225 correctos, 61.14% precisión global).
- `docs/validation/INDRA_OCR_INTEGRATION_ANALYSIS.md`: informe de integración con cambios en `scripts/ocr.py`, resultados por PDF, comparación con baseline PaddleOCR-json y comparación con Indra OCR sin integrar.

#### Changed
- `scripts/ocr.py`: Indra OCR (con `words=True`) sustituye a PaddleOCR-json como motor OCR. Eliminado `subprocess`, `pypdfium2`, `_PADDLE_OCR_JSON`, `ejecutar_paddleocr_json()`, `extraer_primera_pagina_como_imagen()`. Añadido `indra_ocr` import, `ejecutar_indra_ocr()`, adaptación de `centro_bbox()` para formato de bbox de Indra. `main()` usa `ejecutar_indra_ocr()` directamente sobre el PDF.
- `docs/HANDOVER.md`: añadidas notas de la sesión 021 (integración de Indra OCR en el pipeline, precisión 90.68% / 38.16%).
- `docs/PROJECT_STATUS.md`: marcada integración de Indra OCR en `scripts/ocr.py` como completada.
- `docs/NEXT_SESSION.md`: marcada integración de Indra OCR como completada.

#### Decisions
- Indra OCR (con `words=True`) es el nuevo motor OCR del pipeline, sustituyendo a PaddleOCR-json.
- Para mecanografiados: motor principal (90.68% vs 54.4% de PaddleOCR-json, +36.28 pp).
- Para manuscritos: motor de fallback (38.16% vs 7.3% de PaddleOCR-json, +30.86 pp).
- `words=True` habilita matching posicional por bboxes en todos los 16 PDFs, necesario para futuras mejoras.
- No se modificó el contrato JSON de salida (`DATA_MODEL.md`).

### 2026-12-21 (sesión 026)

#### Added
- `scripts/ocr.py`: `ETIQUETAS` ampliada con ~50 variantes en gallego/castellano (nome, primeiroApelido, dni, tipoVia, nomeVia, cp, concello, telefonoMovil, correo, dataNacemento, sexo, paisTitulo, anoAcademico, etc.).
- `scripts/ocr.py`: restricciones geométricas relajadas (valor debajo: `dy < 6*altura_e`; valor a la derecha: nueva búsqueda).
- `scripts/ocr.py`: `es_valor_valido()` más permisivo (cp≥5 dígitos, dni≥7 dígitos+letra, dataNacemento=8 dígitos, teléfono≥9 dígitos, provincia rechaza 5 dígitos).
- `scripts/ocr.py`: nueva función `aplicar_matching_territorial_mejorado()` con inferencia de provincia del CP, matching de provincias por proximidad (Levenshtein ≥0.50), filtrado jerárquico (concello→localidad→lugar), casos especiales CP (32001-32004, 23005 → Ourense).
- `scripts/ocr.py`: constantes `PROVINCIAS_GALICIA`, `CODIGO_A_PROVINCIA`, `CP_ESPECIALES`.
- `extension/content.js`: `setearSelect()` actualiza `<input>` visible (`*_input`) con texto de la opción.
- `extension/content.js`: nueva función `setearCombobox(idSelect, valor, textoVisible)`.
- `extension/content.js`: `precargarTerritorial()` usa `setearCombobox` con `campo.nome`.
- `extension/content.js`: `ejecutarPrecarga()` copia `matching.*.nome` a `campos.*.nome`.
- `docs/validation/MATCHING_IMPROVEMENT_ANALYSIS.md`: informe de mejoras de matching y pruebas.
- `docs/sessions/SESSION-026.md`: registro de la sesión 026.

#### Changed
- `scripts/ocr.py`: `main()` usa `aplicar_matching_territorial_mejorado()` en lugar de `aplicar_matching_territorial()`.
- `docs/HANDOVER.md`: matching mejorado (~54% campos vs ~27% antes) y matching territorial mejorado documentados.
- `docs/PROJECT_STATUS.md`: mejora matching por etiquetas, matching territorial y comboboxes marcados como completados.
- `docs/NEXT_SESSION.md`: tareas actualizadas (probar extensión contra formulario real, mapeo codAnoAcademico, etc.).

#### Decisions
- Mejora de matching: 14/26 campos detectados (~54%) vs 7/26 antes (~27%) en PDF de prueba.
- Provincia inferida del CP (prefijos 15, 27, 32, 36) con código INE correcto.
- Concello con código INE mediante matching filtrado por provincia.
- Comboboxes: input visible (`*_input`) se actualiza junto con el select.

### 2026-12-21 (sesión 025)

#### Added
- `extension/manifest.json`: manifiesto MV3 con permisos `activeTab`, `scripting`, `storage`; `host_permissions` para `edu.xunta.gal` y `127.0.0.1`; service worker `background.js`; content script `content.js` en `https://www.edu.xunta.gal/hovaes/*`; acción con `popup.html`.
- `extension/background.js`: service worker que gestiona configuración (puerto, token) en `chrome.storage.local`, hace `fetch()` al servidor HTTP local (`/status` y `/ocr` con token `X-Auth-Token`), y reenvía mensajes entre popup y content script.
- `extension/content.js`: content script que detecta `#formularioHomologacion`, recibe el JSON del OCR, precarga campos por `id` con orden provincia→concello→localidad→lugar→resto, espera carga dinámica de selects y dispara `change` en cascada, y muestra un panel flotante resumen opcional.
- `extension/popup.html` + `extension/popup.js`: UI para configurar puerto/token, probar conexión, cargar JSON desde archivo, ejecutar OCR vía HTTP local y enviar JSON al formulario.
- `docs/validation/CHROME_EXTENSION_ANALYSIS.md`: informe de validación de la extensión Chrome/Edge (Opción A).
- `docs/sessions/SESSION-024.md`: registro de la sesión 024.

#### Changed
- `docs/HANDOVER.md`: extensión Chrome marcada como implementada (Opción A: precarga mínima); próxima acción actualizada a prueba contra el formulario real.
- `docs/PROJECT_STATUS.md`: extensión Chrome marcada como completada (`[x]`).
- `docs/NEXT_SESSION.md`: implementación de la extensión Chrome marcada como completada; tareas sugeridas actualizadas (probar contra formulario real).

#### Decisions
- La extensión usa `chrome.storage.local` para puerto/token (el service worker no puede leer `%TEMP%\\authovaes-ocr.json` directamente).
- El panel flotante es opcional y se puede cerrar; cumple el espíritu de "no UI intrusiva" de la Opción A.
- La extensión nunca envía el formulario (pre-relleno asistido, revisión manual del usuario).

### 2026-12-17 (sesión 023)

#### Added
- `scripts/servidor_ocr.py`: completo con clase `RequestHandler` (endpoints `/status` GET y `/ocr` POST), clase `ServidorOCR` (ciclo de vida, timeout 30 min, instancia única, fichero de estado en `%TEMP%`, cleanup), y función `main()` con argumentos `--puerto`, `--token`, `--extension-id` y manejo de `KeyboardInterrupt`.
- `docs/validation/HTTP_LOCAL_ANALYSIS.md`: informe de validación del servidor HTTP local con resultados de pruebas (socket, fichero de estado, endpoint `/ocr`, validación de token, CORS estricto, instancia única, timeout).
- `docs/sessions/SESSION-023.md`: registro de la sesión 023.

#### Changed
- `iniciar_ocr.bat`: ahora lanza `scripts/servidor_ocr.py` por defecto (servidor HTTP); con ruta de PDF como argumento ejecuta `scripts/ocr.py` una sola vez. Usa `python312-temp\python.exe` (requerido por `indra_ocr`).
- `docs/HANDOVER.md`: sesión 022 marcada como completada (servidor HTTP terminado).
- `docs/PROJECT_STATUS.md`: riesgo de HTTP local actualizado como implementado.
- `docs/NEXT_SESSION.md`: tareas de servidor HTTP marcadas como completadas; añadidas nuevas tareas sugeridas (extensión Chrome, mapeo `codAnoAcademico`, `_esperado.json` reales).

#### Decisions
- El servidor usa Python 3.12 (`python312-temp`) porque `indra_ocr` depende de numpy compilado para cp312; el Python Portable 3.14 de `recursos/` no es compatible con esos binarios.
- El timeout de inactividad (30 min) se implementa con un hilo separado que comprueba cada 60 segundos.
- La instancia única se verifica tanto por fichero de estado (PID vivo) como por puerto en uso.
- `servidor_ocr.py` usa solo la biblioteca estándar de Python (`http.server`, `socket`, `threading`), sin dependencias externas.

#### Added
- `scripts/probar_pipeline_indra_todos.py`: script de prueba del pipeline OCR integrado con Indra OCR (words=True) sobre los 16 PDFs del baseline.
- `recursos/salida/indra_integrado_todos_resultados.json`: resultados detallados del pipeline integrado (368 campos con valor esperado, 225 correctos, 61.14% precisión global).
- `docs/validation/INDRA_OCR_INTEGRATION_ANALYSIS.md`: informe de integración con cambios en `scripts/ocr.py`, resultados por PDF, comparación con baseline PaddleOCR-json y comparación con Indra OCR sin integrar.

#### Changed
- `scripts/ocr.py`: Indra OCR (con `words=True`) sustituye a PaddleOCR-json como motor OCR. Eliminado `subprocess`, `pypdfium2`, `_PADDLE_OCR_JSON`, `ejecutar_paddleocr_json()`, `extraer_primera_pagina_como_imagen()`. Añadido `indra_ocr` import, `ejecutar_indra_ocr()`, adaptación de `centro_bbox()` para formato de bbox de Indra. `main()` usa `ejecutar_indra_ocr()` directamente sobre el PDF.
- `docs/HANDOVER.md`: añadidas notas de la sesión 021 (integración de Indra OCR en el pipeline, precisión 90.68% / 38.16%).
- `docs/PROJECT_STATUS.md`: marcada integración de Indra OCR en `scripts/ocr.py` como completada.
- `docs/NEXT_SESSION.md`: marcada integración de Indra OCR como completada.

#### Decisions
- Indra OCR (con `words=True`) es el nuevo motor OCR del pipeline, sustituyendo a PaddleOCR-json.
- Para mecanografiados: motor principal (90.68% vs 54.4% de PaddleOCR-json, +36.28 pp).
- Para manuscritos: motor de fallback (38.16% vs 7.3% de PaddleOCR-json, +30.86 pp).
- `words=True` habilita matching posicional por bboxes en todos los 16 PDFs, necesario para futuras mejoras.
- No se modificó el contrato JSON de salida (`DATA_MODEL.md`).

### 2026-12-16 (sesión 020)

#### Added
- `scripts/probar_indra_words_todos.py`: script de prueba de Indra OCR con `words=True` sobre TODOS los 16 PDFs del baseline (7 mecanografiados + 9 manuscritos).
- `recursos/salida/indra_words_todos_resultados.json`: resultados detallados por PDF y campo (368 campos con valor esperado, 217 correctos, 58.97% precisión global).
- `docs/validation/INDRA_OCR_WORDS_TODOS_ANALYSIS.md`: informe de análisis con tablas por PDF, precisión global, comparación con `words=False` y PaddleOCR-json, patrones de error y conclusión.

#### Changed
- `docs/HANDOVER.md`: añadidas notas de la sesión 020 (prueba de `words=True` sobre 16 PDFs, conclusión viable para pipeline).
- `docs/PROJECT_STATUS.md`: marcada prueba de `words=True` sobre 16 PDFs como completada.
- `docs/NEXT_SESSION.md`: marcada prueba de `words=True` sobre 16 PDFs como completada.

#### Decisions
- `words=True` mantiene la precisión idéntica a `words=False` (89.44% mecanografiados, 35.27% manuscritos) porque el texto extraído es el mismo.
- `words=True` habilita matching posicional por bboxes en todos los 16 PDFs, necesario para futuras mejoras del pipeline.
- No se modifica `scripts/ocr.py` en esta sesión.

### 2026-12-16 (sesión 019)

#### Added
- `scripts/probar_indra_words.py`: script de prueba de Indra OCR con `words=True` sobre `mecanografiado-001` y `manuscrito-001`.
- `recursos/salida/indra_words_resultados.json`: resultados resumidos (344 palabras en mecanografiado, 335 en manuscrito, con bboxes).
- `docs/validation/INDRA_OCR_WORDS_ANALYSIS.md`: informe de análisis con comparación con y sin `words=True`, patrones de error y conclusión.
- `docs/sessions/SESSION-019.md`: registro de la sesión 019 (prueba de `words=True`).

#### Changed
- `docs/HANDOVER.md`: añadidas notas de la sesión 019 (prueba de `words=True`, conclusión viable para pipeline).
- `docs/PROJECT_STATUS.md`: marcada prueba de `words=True` como completada; añadida pendiente de implementar matching por etiquetas con bboxes.
- `docs/NEXT_SESSION.md`: marcada prueba de `words=True` como completada.

#### Decisions
- `words=True` es viable para el pipeline: no añade coste computacional, mismo texto extraído, pero habilita matching por etiquetas basado en coordenadas (bboxes por palabra).
- No corrige errores de reconocimiento (DNI Z→7, concello no detectado, etc.).
- No se modifica `scripts/ocr.py` en esta sesión.

### 2026-12-16 (sesión 018)

#### Added
- `scripts/probar_indra_todos_manuscritos.py`: script de prueba de Indra OCR sobre los 9 PDFs manuscritos del baseline.
- `recursos/salida/indra_manuscritos_resultados.json`: resultados detallados por PDF y campo (207 campos con valor esperado, 73 correctos, 35.27% precisión).
- `docs/validation/INDRA_OCR_MANUSCRITOS_ANALYSIS.md`: informe de análisis con tabla por PDF, precisión global, comparación con PaddleOCR-json y TrOCR handwritten, patrones de error y conclusión.
- `docs/sessions/SESSION-018.md`: registro de la sesión 018 (validación de Indra OCR sobre 9 manuscritos).

#### Changed
- `docs/HANDOVER.md`: añadidas notas de la sesión 018 (Indra OCR validado sobre 9 manuscritos, 35.27% precisión).
- `docs/PROJECT_STATUS.md`: marcada prueba de Indra OCR sobre 9 manuscritos como completada; tarea de integración actualizada.
- `docs/NEXT_SESSION.md`: marcada validación de Indra OCR sobre 9 manuscritos como completada.

#### Decisions
- Indra OCR mejora claramente en manuscritos (35.27% vs 7.3% de PaddleOCR-json vs 2.96% de TrOCR handwritten) pero la precisión sigue siendo baja para usarse como motor principal sin revisión intensiva del usuario. Recomendado como motor de fallback específico para manuscritos.
- Indra OCR es viable como motor principal para formularios mecanografiados (89.44% vs 54.4% de PaddleOCR-json).
- No se modifica `scripts/ocr.py` en esta sesión.

### 2026-12-16 (sesión 017)

#### Added
- `scripts/probar_indra_todos_mecanografiados.py`: script de prueba de Indra OCR sobre los 7 PDFs mecanografiados del baseline.
- `recursos/salida/indra_mecanografiados_resultados.json`: resultados detallados por PDF y campo (161 campos con valor esperado, 144 correctos, 89.44% precisión).
- `docs/validation/INDRA_OCR_MECANOGRAFIADOS_ANALYSIS.md`: informe de análisis con tabla por PDF, precisión global, comparación con PaddleOCR-json, patrones de error y conclusión.
- `docs/sessions/SESSION-017.md`: registro de la sesión 017 (validación de Indra OCR sobre 7 mecanografiados).

#### Changed
- `docs/HANDOVER.md`: añadidas notas de la sesión 017 (Indra OCR validado sobre 7 mecanografiados, 89.44% precisión).
- `docs/PROJECT_STATUS.md`: marcada prueba de Indra OCR sobre 7 mecanografiados como completada; tarea de integración actualizada.
- `docs/NEXT_SESSION.md`: marcada validación de Indra OCR sobre 7 mecanografiados como completada.

#### Decisions
- Indra OCR es viable como motor principal para formularios mecanografiados: 89.44% precisión global en 7 documentos vs 54.4% de PaddleOCR-json (+35 pp de mejora). Errores consistentes y corregibles con validación de formato y matching territorial.
- No se modifica `scripts/ocr.py` en esta sesión.

### 2026-12-16 (sesión 016)

#### Added
- `scripts/probar_indra.py`: reescrito para probar Indra OCR sobre `mecanografiado-001.pdf` (antes probaba `manuscrito-001_p1.png`).
- `docs/sessions/SESSION-016.md`: registro de la sesión 016 (prueba de Indra OCR sobre mecanografiado-001).
- Sección 9 en `docs/validation/INDRA_OCR_ANALYSIS.md`: análisis de Indra OCR sobre mecanografiado-001 (91.3% precisión vs 54.4% de PaddleOCR-json).

#### Changed
- `docs/HANDOVER.md`: añadidas notas de la sesión 016 (Instalación de indra-ocr, prueba sobre mecanografiado-001, conclusión positiva).
- `docs/PROJECT_STATUS.md`: tarea de integración de indra-ocr actualizada (motor alternativo para manuscritos y motor principal para mecanografiados); añadidas nuevas pendientes (precisión estadística sobre 7 mecanografiados, probar `words=True`, evaluar en manuscritos).
- `docs/NEXT_SESSION.md`: marcada prueba de Indra OCR sobre mecanografiado-001 como completada.

#### Decisions
- Indra OCR mejora claramente la precisión en mecanografiados (91.3% en mecanografiado-001 vs 54.4% de PaddleOCR-json en baseline). Se recomienda considerar Indra OCR como motor principal para mecanografiados y como fallback para manuscritos.
- No se modifica `scripts/ocr.py` en esta sesión.

### 2026-12-14 (sesión 013)

#### Added
- `scripts/probar_trocr_handwritten_todos.py`: script de prueba exhaustiva de TrOCR handwritten (ONNX) sobre los 911 recortes de PaddleOCR-json de los 9 manuscritos (manuscrito-001 a manuscrito-009).
- `recursos/salida/trocr_handwritten_todos.json`: resultados detallados por detección (texto PaddleOCR, texto TrOCR, similitud, campo, correcto/incorrecto/vacío).
- `docs/validation/TROCR_HANDWRITTEN_ANALYSIS.md`: informe de análisis con tabla por manuscrito, precisión global, comparación con PaddleOCR-json (7.3%), campos que funcionan mejor/peor y conclusión.
- `docs/sessions/SESSION-012.md`: registro de la sesión 013 (actualizado con notas de la sesión de TrOCR handwritten).

#### Changed
- `docs/HANDOVER.md`: añadidas notas de la sesión 013 (prueba exhaustiva de TrOCR handwritten, resultado negativo).
- `docs/PROJECT_STATUS.md`: marcada prueba exhaustiva de TrOCR handwritten como completada (no se integra); añadido pendiente de generar `_esperado.json` reales por manuscrito.
- `docs/NEXT_SESSION.md`: actualizadas tareas completadas y riesgos a vigilar (incluyendo que `_esperado.json` son plantillas idénticas).

#### Decisions
- TrOCR handwritten NO se integra como motor OCR ni fallback para manuscritos: obtiene 2.96% de precisión frente al 6.7% de PaddleOCR-json sobre los mismos 911 recortes (empeora en −3.73 pp). No supera a PaddleOCR en ninguno de los 9 manuscritos.
- Mantener PaddleOCR-json como motor OCR. Se recomienda generar `_esperado.json` reales por manuscrito para mediciones de precisión absoluta fiables.

### 2026-12-09 (sesión 012)

#### Added
- `docs/validation/INDRA_OCR_ANALYSIS.md`: informe de análisis de `indra-ocr` sobre `manuscrito-001_p1.png`, comparado con `_esperado.json` y el pipeline actual (PaddleOCR-json). Conclusión: viable como motor de fallback para manuscritos, no como sustituto directo.
- `docs/sessions/SESSION-012.md`: registro de la sesión 012.
- `recursos/salida/indra_manuscrito-001_raw.txt`: texto crudo devuelto por `indra-ocr`.

#### Changed
- `docs/HANDOVER.md`, `docs/PROJECT_STATUS.md`, `docs/NEXT_SESSION.md`: reflejado análisis de `indra-ocr` y decisión de integración como fallback.

#### Decisions
- `indra-ocr` se integra como motor de fallback para manuscritos (no se modifica `scripts/ocr.py` en esta sesión); se reutiliza el anclaje por palabras clave, la validación de formato y el matching territorial, con `status: "review"` en todos los campos.

### 2026-11-27 (sesión 009)

#### Added

- `docs/validation/BASELINE_16PDFS.md`: informe de baseline riguroso con 16 PDFs (7 mecanografiados + 9 manuscritos) comparados contra `_esperado.json`.
- `docs/sessions/SESSION-009.md`: registro de la sesión 009.

#### Changed

- `docs/HANDOVER.md`, `docs/PROJECT_STATUS.md`, `docs/NEXT_SESSION.md`: reflejado baseline de 16 PDFs completado.

### 2026-11-27

#### Added

- `scripts/ocr.py`: umbral de corrección del matching territorial bajado de 0.85 a 0.80 (`UMBRAL_ACEPTAR_CONCELLO`, `UMBRAL_ACEPTAR_LOCALIDADE`, `UMBRAL_ACEPTAR_LUGAR`).
- `docs/validation/MATCHING_TERRITORIAL_ANALYSIS_2.md`: informe de análisis antes/después del ajuste de umbral sobre los 5 PDFs de ejemplo.
- `docs/sessions/SESSION-008.md`: registro de la sesión 008.

#### Changed

- `docs/HANDOVER.md`, `docs/PROJECT_STATUS.md`, `docs/NEXT_SESSION.md`: reflejado ajuste de umbral a 0.80.

### 2026-11-27

#### Added

- `scripts/ocr.py`: matching territorial (`cargar_catalogo`, `normalizar_para_catalogo`, `buscar_en_catalogo`, `aplicar_matching_territorial`) sobre el catálogo de Galicia, con umbrales 0.70/0.75/0.80 y corrección automática a partir de 0.85; validación de prefijo INE; provincia derivada del concello.
- `docs/validation/MATCHING_TERRITORIAL_ANALYSIS.md`: informe de análisis antes/después de los 5 PDFs de ejemplo.
- `docs/sessions/SESSION-007.md`: registro de la sesión 007.

#### Changed

- `scripts/ocr.py`: `sys.stdout.reconfigure(encoding="utf-8")` para que la salida JSON vía redirección del `.bat` sea UTF-8 sin BOM.
- `docs/HANDOVER.md`, `docs/PROJECT_STATUS.md`, `docs/NEXT_SESSION.md`: reflejado nuevo estado (matching territorial implementado).

### 2026-11-26

#### Added

- `docs/validation/MATCHING_BASELINE_MANUSCRITOS.md`: informe de baseline de PDFs manuscritos con análisis de coherencia por campo.
- `docs/sessions/SESSION-006.md`: registro de la sesión 006.

#### Fixed

- (ninguno)

#### Changed

- `docs/HANDOVER.md`: añadidas notas de la sesión 006 (baseline de manuscritos).
- `docs/PROJECT_STATUS.md`: marcado baseline de manuscritos como completado.
- `docs/NEXT_SESSION.md`: añadidas tareas completadas de sesión 006 y riesgos actualizados.
- `docs/validation/MATCHING_ANALYSIS_2.md`: informe de sesión 005 (mecanografiados).

### 2026-11-26

#### Fixed

- `scripts/ocr.py`: reducida tolerancia vertical de `6 * altura_e` a `3 * altura_e` para evitar que una etiqueta coja valores de columnas más abajo (falsos positivos: `nome = AVENIDA`, `parroquia = OURENSE`, `lugar = email`).
- `scripts/ocr.py`: `es_valor_valido` descarta valores de `nomeRepresentante` con menos de 4 caracteres (falso positivo: `nomeRepresentante = ueipa`).

#### Changed

- `docs/HANDOVER.md`: reflejada corrección de falsos positivos y eliminación de problema abierto resuelto.
- `docs/PROJECT_STATUS.md`: añadida corrección de 5 falsos positivos como completado.
- `docs/NEXT_SESSION.md`: eliminadas tareas de corrección de campos (completadas) y añadido registro de tareas completadas.
- `docs/validation/MATCHING_ANALYSIS_2.md`: nuevo informe de comparación antes/después.

### 2026-10-26

#### Added

- Catálogo territorial `.\recursos\catalogo-hovaes-lugares-galicia-completo.json`.
- ADR-002: matching por niveles con códigos INE.
- `CATALOGS.md`, `DATA_MODEL.md`, `HOVAES_CATALOG_ANALYSIS.md`, `FORM_ANALYSIS.md`.

#### Decisions

- Provincia derivada por prefijo del concello (`15`, `27`, `32`, `36`).
- «Localidade» como término funcional (nivel de 7 dígitos).
- Descatalogados eliminados en la extracción.
- Duplicados (23) devueltos como candidatos múltiples.

### 2026-11-16 (traducción y definición)

#### Added

- `GLOSARIO.md`: referencia cruzada gallego ↔ castellano ↔ identificador técnico.
- `ADR-001-runtime-ocr.md`: PaddleOCR-json + HTTP local + `.bat` manual + fichero de estado en `%TEMP%`.
- `ADR-003-extraccion-pdf-imaxe.md`: pypdfium2 (Apache/BSD).
- `sessions/SESSION-002.md`: cierre de la sesión de traducción y definición.
- Repositorio GitHub privado `https://github.com/alfonsodiz/autHovaes`.

#### Changed

- Traducción al castellano de los 21 ficheros `.md` de `docs/`.
- Corrección de mojibake en `CATALOGS.md`, `DATA_MODEL.md`, `DEVELOPMENT_ENVIRONMENT.md`.
- `FORM_ANALYSIS.md` ampliado con selectores completos, valores de radios/selects, comportamiento dinámico, bloques Documentación y Comprobación de datos.
- `CATALOGS.md` §Duplicados corregida (parroquia vs lugar, no capital vs entidad).
- `OCR_PIPELINE.md` completado (umbrales, N, duplicados).
- `DEPLOYMENT_CONSTRAINTS.md` actualizado (Native Messaging descartado, HTTP local documentado, bundle permitido).

#### Decisions

- Política de traducción: texto narrativo a castellano; identificadores técnicos, rutas, claves JSON, valores de enum y nombres propios del catálogo sin cambios.
- `concello` se mantiene como galleguismo técnico del dominio (ver `GLOSARIO.md`).
- `localidade` se traduce a «localidad» en el texto; en backticks cuando es identificador.
- Catálogo fuera del repositorio GitHub (escenario B). Sustitución a medio plazo por extracto del Nomenclátor (escenario C).
- pypdfium2 elegido como rasterizador de PDF (licencia limpia, despliegue autocontenido).
- HTTP local (`127.0.0.1`, puerto efímero) como mecanismo de comunicación extensión ↔ proceso Python. Native Messaging descartado por requerir registro.
- `.bat` lanzado manualmente por el usuario; la extensión no lanza procesos.
- Umbrales de similitud: concello ≥ 0.70, localidad ≥ 0.75, lugar ≥ 0.80. N=5 para concello y localidad; todos los lugares que superen el umbral.
- Duplicados presentados como filas separadas, con nombre completo y `codigo` visible.

### 2026-11-16 (implementación del pipeline PDF → imagen)

#### Added

- `scripts/__init__.py` (baleiro, para que `scripts/` sea un paquete).
- `scripts/ocr.py`: pipeline mínimo PDF → imagen. Extrae la primera página del PDF, la rasteriza con pypdfium2 a 300 DPI (configurable como argumento opcional) y guarda un PNG en `recursos/salida/`.
- `iniciar_ocr.bat` en la raíz: lanza `python.exe scripts/ocr.py` con argumentos.
- `sessions/SESSION-003.md`: registro de la sesión de implementación.
- Bundle local (no versionado): Python Portable 3.14 + `pip` + `pypdfium2 5.15.2` + `Pillow` en `recursos/libs/`.

#### Changed

- `.gitignore`: añadidas las reglas `recursos/salida/` y `recursos/pdfs-exemplo/`.
- `HANDOVER.md`: refleja el pipeline PDF → imagen y el commit `28722d4`.
- `PROJECT_STATUS.md`: fase actual «Implementación», no «Definición de arquitectura».
- `NEXT_SESSION.md`: el siguiente paso es integrar PaddleOCR-json, probar los dos PDFs restantes y empezar el matching territorial.

#### Fixed

- (ninguno)

#### Decisions

- Python 3.14 (embeddable) como versión del Python Portable. `pip` instalado con `get-pip.py` + edición de `python314._pth` (`import site` y `Lib\site-packages`).
- Pillow añadido como dependencia explícita (necesario para `bitmap.to_pil()` de pypdfium2).
- DPI por defecto 300, configurable como argumento opcional (`.\iniciar_ocr.bat <pdf> [dpi]`).
- Salida en `recursos/salida/` (relativo al proyecto), no en `%TEMP%`.
- Solo se procesa la primera página del PDF (ver `FORM_ANALYSIS.md` §Alcance del OCR).

### 2026-11-20 (mejora del matching por palabras clave)

#### Added

- Variantes en castellano de etiquetas en `scripts/ocr.py` (nombre, primer apellido, segundo apellido, tipo de vía, nombre de la vía, fecha de nacimiento, etc.)
- Tolerancia vertical aumentada (6 × altura_e en lugar de 4 × altura_e) para buscar el valor debajo de la etiqueta
- Validación de formato por campo (`es_valor_valido`): `cp` (5 dígitos), `dni` (8 dígitos + letra), `correo` (contiene @), `dataNacemento` (dd/mm/yyyy), `sexo` (F/M), `anoAcademico` (4 dígitos)
- Lista `ETIQUETAS_FORMULARIO` para descartar etiquetas como valores

#### Changed

- `scripts/ocr.py`: búsqueda de valor desplazada de "misma línea a la derecha" a "debajo de la etiqueta, misma columna"
- `docs/validation/MATCHING_BASELINE_MECANOGRAFADOS.md`: actualizado con resultados tras corrección
- `docs/validation/MATCHING_ANALYSIS.md`: nuevo informe de comparación antes/después
- `docs/HANDOVER.md`: reflejado nuevo estado del matching
- `docs/PROJECT_STATUS.md`: matching por palabras clave marcado como completado
- `docs/NEXT_SESSION.md`: tareas actualizadas con corrección de problemas de asignación

#### Fixed

- `cp` ya no se detecta como `AYUNTAMIENTO` (ahora detecta CP válido: `32500`, `32618`)
- `tipoVia` ya no se detecta como `NOMBRE DE LA VIA` (ahora detecta `AVENIDA`, `Rua`)
- `provincia` ya no se detecta como `AYUNTAMIENTO`

#### Decisions

- Buscar valor debajo de la etiqueta (no a la derecha) para adaptarse a formularios mecanografiados con etiquetas sobre el valor
- Umbral de similitud para `es_etiqueta` mantenido en 0.75 para variantes en castellano
