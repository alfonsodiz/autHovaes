# NEXT SESSION

## Objetivo

Continuar la implementación del pipeline OCR y de la extensión Chrome. La fase de definición de arquitectura está cerrada (ADR-001 y ADR-003 aceptadas).

## Tareas

- [ ] Integrar PaddleOCR-json en `scripts/ocr.py` (imagen → texto OCR).
  - Verificar que `paddleocr-json.exe` se ejecuta.
  - Entender el formato de entrada/salida.
  - Mapear la salida al contrato JSON (`DATA_MODEL.md`).
- [ ] Normalización de texto (minúsculas, sin tildes, espacios colapsados, sin paréntesis).
- [x] Matching territorial (Levenshtein + validación por prefijo INE), con umbrales 0.70/0.75/0.80 y N=5: implementado y ejecutado sobre los 5 PDFs de ejemplo.
- [ ] Escribir `iniciar_ocr.bat` definitivo (con socket HTTP local, fichero de estado en `%TEMP%`, token compartido).
- [ ] Extensión Chrome (`manifest.json`, `background.js`, `content.js`).
  - Lectura del fichero de estado en `%TEMP%`.
  - `fetch()` al puerto efímero.
  - Espera de carga dinámica de los selects.
  - Inyección por `id` y disparo de `change` en cascada.
- [x] Baseline riguroso con 16 PDFs (7 mecanografiados + 9 manuscritos) comparados contra `_esperado.json` (`docs/validation/BASELINE_16PDFS.md`).
- [ ] Analizar resultados del baseline y decidir qué campos requieren mejora de OCR o reglas de post-procesamiento.
- [ ] Integrar `indra-ocr` como motor de fallback para manuscritos (ver `docs/validation/INDRA_OCR_ANALYSIS.md`): probar `words=True`, anclaje por palabras clave, validación de formato y matching territorial; comparar precisión contra `BASELINE_16PDFS.md` (objetivo: superar 7.3% en manuscritos).
- [ ] Generar `_esperado.json` reales por cada manuscrito (actualmente son plantillas idénticas de `mecanografiado-001.pdf`) para obtener precisión absoluta fiable en pruebas de OCR de manuscritos.
- [x] (Completado, resultado negativo) Probar TrOCR handwritten exhaustivamente sobre los 9 manuscritos: `docs/validation/TROCR_HANDWRITTEN_ANALYSIS.md`. TrOCR 2.96% vs PaddleOCR 6.7% — NO mejora, no se integrar.
- [x] Probar Indra OCR sobre `mecanografiado-001`: 91.3% precisión vs 54.4% de PaddleOCR-json en mecanografiados. Informe en `docs/validation/INDRA_OCR_ANALYSIS.md` (sección 9).
- [x] Validar Indra OCR sobre los 7 PDFs mecanografiados del baseline: 89.44% precisión global (informe en `docs/validation/INDRA_OCR_MECANOGRAFIADOS_ANALYSIS.md`).
- [x] Validar Indra OCR sobre los 9 PDFs manuscritos del baseline: 35.27% precisión global (informe en `docs/validation/INDRA_OCR_MANUSCRITOS_ANALYSIS.md`).
- [x] Probar Indra OCR con `words=True` (bboxes por palabra): viable para pipeline, habilita matching por etiquetas (informe en `docs/validation/INDRA_OCR_WORDS_ANALYSIS.md`).
- [x] Probar Indra OCR con `words=True` sobre TODOS los 16 PDFs del baseline (informe en `docs/validation/INDRA_OCR_WORDS_TODOS_ANALYSIS.md`). Resultado: precisión idéntica a `words=False`, bboxes disponibles en todos los PDFs para matching posicional.
- [x] Integrar Indra OCR (con `words=True`) en `scripts/ocr.py` sustituyendo a PaddleOCR-json (informe en `docs/validation/INDRA_OCR_INTEGRATION_ANALYSIS.md`). Resultado: 90.68% (mecanografiados), 38.16% (manuscritos).
- [ ] (Opcional) Recibir el JSON del mapeo `codAnoAcademico` → año y documentarlo en `FORM_ANALYSIS.md`.
- [ ] Implementar la extensión Chrome (Opción A: precarga mínima). Ver `CHROME_EXTENSION.md`.

## Resultado esperado

- Pipeline OCR completo: PDF → imagen → OCR → normalización → matching → JSON.
- Extensión Chrome que precarga el JSON en el formulario ED434A.
- Baseline de OCR con 10 PDFs.

## Tareas completadas en esta sesión

- [x] Crear `scripts/probar_trocr_handwritten_todos.py`: prueba exhaustiva de TrOCR handwritten (ONNX) sobre los 911 recortes de PaddleOCR-json de los 9 manuscritos.
- [x] Ejecutar el script y generar `recursos/salida/trocr_handwritten_todos.json`.
- [x] Generar `docs/validation/TROCR_HANDWRITTEN_ANALYSIS.md` con informe de análisis y tablas.
- [x] Actualizar documentación de sesión (HANDOVER.md, PROJECT_STATUS.md, NEXT_SESSION.md, CHANGELOG.md, SESSION-012.md).
- [x] No modificar `scripts/ocr.py`.

## Riesgos a vigilar

- Precisión OCR en manuscrito (menos del 30% según estudio externo; tasa de coherencia ~49% medida en sesión 006).
- Campos críticos no detectados en manuscritos: `dni`, `cp`, `dataNacemento`, `telefono`.
- Los `_esperado.json` de los manuscritos son plantillas idénticas (no reales), lo que impide medir precisión absoluta fiable por campo.
- Carga dinámica de los selects del formulario: la extensión debe esperar y disparar `change` en cascada.
- Duplicados: la UI debe presentarlos como filas separadas con código INE visible.
- HTTP local: bind solo a `127.0.0.1`, CORS estricto, token compartido.

## Tareas

- [x] **Completar `scripts/servidor_ocr.py`** (clase `RequestHandler`, clase `ServidorOCR`, `main()`, CORS, token, timeout, instancia única).
- [x] **Actualizar `iniciar_ocr.bat`** para lanzar el servidor HTTP.
- [x] **Probar el servidor HTTP** con un cliente simple (curl o script Python): socket, fichero de estado, endpoint, token, instancia única — todos OK (informe en `docs/validation/HTTP_LOCAL_ANALYSIS.md`).
- [x] **Implementar la extensión Chrome** (manifest.json, background.js, content.js, popup.html) — Opción A: precarga mínima. Informe en `docs/validation/CHROME_EXTENSION_ANALYSIS.md`. Pendiente: prueba real contra el formulario ED434A.
- [ ] **Mapeo `codAnoAcademico` → año**.
- [ ] **Generar `_esperado.json` reales** para los 9 manuscritos.

## Nuevas tareas sugeridas para la siguiente sesión

1. Probar la extensión Chrome contra el formulario ED434A real (modo desarrollador en Chrome/Edge), validando precarga de comboboxes con `<input>` visible.
2. Recibir el JSON del mapeo `codAnoAcademico` → año y documentarlo en `FORM_ANALYSIS.md`.
3. Generar `_esperado.json` reales por cada manuscrito para mediciones de precisión absoluta fiables.
4. Considerar matching posicional por bboxes para campos que no tienen etiqueta clara.
5. Validar el pipeline con más PDFs reales para medir precisión estadística.