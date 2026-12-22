# SESSION-025

Fecha: 21/12/2026

## Objetivo

Implementar un MODO DE DEPURACIÓN para diagnosticar por qué el pipeline OCR solo detecta ~6 campos con un PDF real. El modo de depuración debe generar:
1. Imagen PNG de la primera hoja del PDF.
2. Imagen PNG con cajas (bbox) de etiquetas detectadas (rojo) y valores asignados (azul).
3. JSON completo (todos los campos, incluso `missing`).

## Resumen de cambios

### `scripts/ocr.py`
- Añadido `import argparse`, `import pypdfium2 as pdfium`, `import cv2`, `import numpy as np`.
- Añadido parámetro `--debug` y `--output-dir` a `main()`.
- Nuevas funciones:
  - `render_pdf_page_to_image()`: renderiza primera página del PDF a imagen numpy (BGR) con pypdfium2.
  - `dibujar_bbox()`: dibuja rectángulo y texto sobre imagen con cv2.
  - `generar_imagen_debug()`: dibuja cajas de etiquetas (rojo, BGR 0,0,255) y valores (azul, BGR 255,0,0).
  - `guardar_archivos_debug()`: guarda `_p1.png`, `_bboxes.png`, `_debug.json` en carpeta del PDF (o `--output-dir`).
- Cuando `--debug` está activo, se generan los tres ficheros y se imprimen las rutas por stderr.

### `scripts/servidor_ocr.py`
- Añadido `import base64`.
- Endpoint `POST /ocr` ahora acepta `pdf_base64`, `debug=true` y `output_dir`.
- Si se proporciona `pdf_base64`, se decodifica a un fichero temporal.
- Cuando `debug=true`, se añade `--debug` y `--output-dir` al comando de `ocr.main`.
- Después de ejecutar, lee los ficheros generados y los devuelve en base64: `p1_png_base64`, `bboxes_png_base64`, `debug_json_full`.

### `extension/manifest.json`
- Añadido permiso `downloads`.

### `extension/popup.html`
- Añadida sección "Modo de depuración OCR" con:
  - `<input type="file" id="archivoPdf" accept=".pdf">`
  - `<button id="btnDebugPDF">Ejecutar OCR + Depuración</button>`
  - `<div id="estadoDebug" class="estado">`

### `extension/popup.js`
- Añadido listener en `btnDebugPDF` que:
  1. Lee PDF seleccionado como base64 con `FileReader.readAsDataURL`.
  2. Envía `tipo: "ejecutarOCRDebug"` al background con `pdfBase64` y `pdfName`.
  3. Recibe respuesta con `p1_png_base64`, `bboxes_png_base64`, `debug_json_full`.
  4. Descarga los 3 ficheros con `chrome.downloads.download` (`saveAs: true`).

### `extension/background.js`
- Añadida función `ejecutarOCRDebug(puerto, token, pdfBase64, pdfName)` que hace `POST /ocr` con `debug: true`.
- Añadido case `"ejecutarOCRDebug"` en el message listener.

### `docs/validation/DEBUG_MODE_ANALYSIS.md`
- Informe completo de implementación y pruebas del modo de depuración.

## Resultado de la prueba

Probado con `recursos/pdfs-exemplo/mecanografiados/mecanografiado-001.pdf`:

Comando:
```
python scripts/ocr.py recursos/pdfs-exemplo/mecanografiados/mecanografiado-001.pdf 300 --debug
```

Ficheros generados:
- `mecanografiado-001_p1.png` (1.76 MB)
- `mecanografiado-001_bboxes.png` (1.82 MB)
- `mecanografiado-001_debug.json` (3.2 KB)

Además, se probó el servidor HTTP con `pdf_base64` + `debug=true`, confirmando que devuelve las imágenes en base64 y el JSON completo.

Campos detectados: 7 de 26 (~27%):
- Detectados: nome, numero, lugar, provincia, concello, localidade, telefono, sexo
- Faltantes: primeiroApelido, segundoApelido, dni, tipoVia, nomeVia, bloque, andar, porta, parroquia, cp, telefonoMovil, correo, dataNacemento, nomeRepresentante, tituloEstranxeiro, paisTitulo, nomeCentro, anoAcademico, examesOficiales

## Diagnóstico

El OCR funciona bien (Indra OCR lee correctamente con confidence 1.0, 36 etiquetas encontradas). El problema es el **matching por etiquetas** (`asignar_etiquetas_a_campos()`):
1. Las etiquetas del formulario ED434A real no coinciden con las variantes codificadas en `ETIQUETAS`.
2. La posición relativa etiqueta→valor no cumple las restricciones geométricas (valor puede estar a la derecha, no solo debajo).
3. `es_valor_valido()` descarta valores con errores menores de OCR.

El PDF no es el problema (texto mecanografiado nítido, 300 DPI).

## Próximos pasos

1. Ampliar `ETIQUETAS` con variantes reales del ED434A.
2. Relajar restricciones geométricas (buscar valor a la derecha, no solo debajo).
3. Relajar `es_valor_valido()` (permitir formato aproximado en DNI, CP, fecha).
4. Probar contra el formulario ED434A real (modo desarrollador Chrome/Edge).

## Documentación de sesión actualizada

- `docs/HANDOVER.md`: añadido modo de depuración implementado; problema de bajo % de campos documentado.
- `docs/PROJECT_STATUS.md`: modo de depuración marcado como completado.
- `docs/NEXT_SESSION.md`: añadida tarea de mejorar matching por etiquetas.
- `docs/CHANGELOG.md`: entrada de sesión 025 añadida.
- `docs/sessions/SESSION-025.md`: este fichero.