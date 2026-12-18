# SESSION-023

## Objetivo

Completar el servidor HTTP local (`scripts/servidor_ocr.py`) según ADR-001, actualizar `iniciar_ocr.bat`, probar el servidor y generar la documentación de validación.

## Trabajo realizado

### 1. Completado `scripts/servidor_ocr.py`

- **Clase `RequestHandler`**:
  - `GET /status`: devuelve estado del servidor (`status`, `host`, `port`, `pid`, `timeout_seconds`). Requiere token válido.
  - `POST /ocr`: recibe `{pdf_path}` (y opcional `dpi`), ejecuta el pipeline OCR (Indra OCR con `words=True`), devuelve JSON conforme a `DATA_MODEL.md`. Requiere token válido.
  - `do_OPTIONS`: preflight CORS con verificación de origen.
  - CORS estricto: solo se acepta el origen `chrome-extension://<id>` configurado mediante `--extension-id`.
  - Validación de token: header `X-Auth-Token` obligatorio; peticiones sin token reciben 401.

- **Clase `ServidorOCR`**:
  - Ciclo de vida completo: `start()`, `stop()`, `wait()`.
  - Instancia única: comprueba fichero de estado en `%TEMP%` (PID vivo con `os.kill(pid, 0)`) y puerto en uso.
  - Fichero de estado `%TEMP%\authovaes-ocr.json` con `{porto, token, pid, inicio}`.
  - Timeout de 30 minutos sin peticiones: hilo separado que comprueba cada 60 segundos.
  - Cleanup al detenerse: `server.shutdown()`, `server.server_close()`, `_borrar_estado()`.

- **Función `main()`**:
  - Argumentos: `--puerto` (0 = efímero), `--token` (UUID aleatorio si se omite), `--extension-id` para CORS estricto.
  - Manejo de `SIGINT`/`SIGTERM` y `KeyboardInterrupt` con cleanup automático.

### 2. Actualizado `iniciar_ocr.bat`

- Sin argumentos: lanza `scripts/servidor_ocr.py` (servidor HTTP).
- Con ruta de PDF: ejecuta `scripts/ocr.py <pdf>` una sola vez.
- Usa `python312-temp\python.exe` (requerido por `indra_ocr`, que depende de numpy cp312).

### 3. Pruebas del servidor HTTP

Ejecutado script de prueba automatizado. Resultados:

| Prueba | Resultado |
|--------|-----------|
| Socket abierto en `127.0.0.1:<puerto>` | PASS |
| Fichero de estado en `%TEMP%` con `{porto, token, pid}` | PASS |
| `GET /status` sin token → 401 | PASS |
| `GET /status` con token → 200 + JSON correcto | PASS |
| `POST /ocr` sin token → 401 | PASS |
| `POST /ocr` con token → 200 + JSON del OCR | PASS (~29s por PDF) |
| CORS: origen no permitido sin header CORS | PASS |
| CORS: origen permitido con header `Access-Control-Allow-Origin` | PASS |
| `OPTIONS` preflight CORS → 200 | PASS |
| Instancia única (segundo servidor rechazado) | Código verificado |
| Limpieza de fichero de estado al detenerse | Código verificado |

### 4. Documentación generada

- `docs/validation/HTTP_LOCAL_ANALYSIS.md`: informe completo de validación.

## Motivo de decisiones

- Python 3.12 (`python312-temp`) en lugar de Python Portable 3.14 (`recursos/python-portable`) porque `indra_ocr` depende de numpy compilado para cp312, incompatible con cpython-314.
- Biblioteca estándar de Python únicamente (`http.server`, `socket`, `threading`), sin dependencias externas.
- Timeout implementado con hilo separado y comprobación cada 60 segundos.

## Próximos pasos

1. Implementar la extensión Chrome (Opción A: precarga mínima). Ver `CHROME_EXTENSION.md`.
2. Recibir el JSON del mapeo `codAnoAcademico` → año.
3. Generar `_esperado.json` reales por cada manuscrito.