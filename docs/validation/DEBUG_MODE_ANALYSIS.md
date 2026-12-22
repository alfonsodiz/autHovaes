# DEBUG MODE ANALYSIS

Informe de implementación y pruebas del modo de depuración del pipeline OCR (autHovaes).

Fecha: 21/12/2026
Sesión: 025

## 1. Resultado de la implementación

### 1.1 `scripts/ocr.py` — modo de depuración (`--debug`)

Se añadió el parámetro `--debug` (y `--output-dir` opcional). Cuando está activo, genera tres ficheros:

| Fichero | Patrón | Contenido |
|---------|--------|-----------|
| Imagen primera página | `<nombre>_p1.png` | PNG de la primera hoja del PDF (pypdfium2) |
| Imagen con cajas | `<nombre>_bboxes.png` | PNG con cajas de etiquetas (rojo) y valores (azul, cv2) |
| JSON completo | `<nombre>_debug.json` | JSON completo con todos los campos, incluso `missing` |

Funciones nuevas: `render_pdf_page_to_image()`, `dibujar_bbox()`, `generar_imagen_debug()`, `guardar_archivos_debug()`.

### 1.2 `scripts/servidor_ocr.py` — soporte debug vía HTTP

Endpoint `POST /ocr` modificado para aceptar `pdf_base64`, `debug: true` y `output_dir`. Cuando `debug=true`, devuelve `p1_png_base64`, `bboxes_png_base64` y `debug_json_full` en la respuesta JSON.

### 1.3 Extensión Chrome — modo de depuración

- `manifest.json`: añadido permiso `downloads`.
- `popup.html`: sección "Modo de depuración OCR" con `<input type="file">` y botón `btnDebugPDF`.
- `popup.js`: lee PDF como base64, envía `ejecutarOCRDebug` al background, descarga los 3 ficheros con `chrome.downloads.download`.
- `background.js`: función `ejecutarOCRDebug()` y case handler en el message listener.

## 2. Resultado de la prueba con el PDF real

Probado con `recursos/pdfs-exemplo/mecanografiados/mecanografiado-001.pdf` (PDF mecanografiado, 112 KB, 1 página).

Comando ejecutado:
```
python scripts/ocr.py recursos/pdfs-exemplo/mecanografiados/mecanografiado-001.pdf 300 --debug
```

Los tres ficheros se generaron correctamente:
- `mecanografiado-001_p1.png` (1.76 MB)
- `mecanografiado-001_bboxes.png` (1.82 MB)
- `mecanografiado-001_debug.json` (3.2 KB)

También se probó el servidor HTTP con `pdf_base64` + `debug=true`, confirmando que devuelve las imágenes en base64 y el JSON completo.

### 2.1 Campos detectados en el JSON

El JSON devuelve 10 entradas en `fields` (7 únicos + 3 duplicados):

| Campo | Valor | Estado |
|-------|-------|--------|
| nome | "PERICO" | review |
| primeiroApelido | (ausente) | missing |
| segundoApelido | (ausente) | missing |
| dni | (ausente) | missing |
| tipoVia | (ausente) | missing |
| nomeVia | (ausente) | missing |
| numero | "12" | review |
| bloque | (ausente) | missing |
| andar | (ausente) | missing |
| porta | (ausente) | missing |
| parroquia | (ausente) | missing |
| lugar | "ALBEIROS" | review |
| cp | (ausente) | missing |
| provincia | "Ourense" | review |
| concello | "Amoeiro" | review |
| localidade | "TRASALBA" | review |
| telefono | "988123456" | review |
| telefonoMovil | (ausente) | missing |
| correo | (ausente) | missing |
| dataNacemento | (ausente) | missing |
| sexo | "M" | review |
| nomeRepresentante | (ausente) | missing |
| tituloEstranxeiro | (ausente) | missing |
| paisTitulo | (ausente) | missing |
| nomeCentro | (ausente) | missing |
| anoAcademico | (ausente) | missing |
| examesOficiales | (ausente) | missing |

**7 de 26 campos detectados (~27%).** Campos faltantes: 19.

## 3. Diagnóstico: ¿por qué solo se detectan ~6-7 campos?

### El OCR funciona bien (no es el problema principal)

Indra OCR con `words=True` lee correctamente el texto mecanografiado. Los valores detectados tienen `confidence: 1.0`. Se encontraron 36 etiquetas (`num_etiquetas: 36`), confirmando que el OCR detecta muchas palabras.

### El matching por etiquetas es el cuello de botella

El algoritmo `asignar_etiquetas_a_campos()` requiere:
1. Una etiqueta conocida con similitud ≥ 0.75 contra `ETIQUETAS`
2. Un valor debajo de la etiqueta (dy entre 0 y 3×altura, dx < 0.8×ancho)

Muchos campos fallan porque:
- Las etiquetas del formulario ED434A real no coinciden con las variantes codificadas
- La posición relativa etiqueta→valor no cumple las restricciones geométricas (valor puede estar a la derecha, no debajo)
- `es_valor_valido()` descarta valores con errores menores de OCR

### El PDF no es el problema

El PDF es de buena calidad (texto mecanografiado nítido, 300 DPI). El problema no es la calidad del escaneo.

## 4. Conclusión y próximos pasos

### Causa principal

El problema es el **matching por etiquetas**, no el OCR ni el PDF. Indra OCR lee bien, pero el algoritmo no encuentra las etiquetas ni asigna los valores correctamente para la mayoría de campos.

### Mejoras recomendadas (por prioridad)

| Prioridad | Acción |
|-----------|--------|
| Alta | Ampliar `ETIQUETAS` con variantes reales del ED434A tras analizar el PDF real |
| Alta | Relajar restricciones geométricas (buscar valor a la derecha, no solo debajo) |
| Media | Relajar `es_valor_valido()` (permitir formato aproximado en DNI, CP, fecha) |
| Media | Usar matching posicional por bboxes de Indra OCR (`words=True`) |
| Media | Reducir umbral de similitud de etiquetas de 0.75 a 0.65 |

### Verificación visual

Examinar `mecanografiado-001_bboxes.png` para verificar qué etiquetas se detectan (rojo) y qué valores se asignan (azul), comparando con el PDF original.