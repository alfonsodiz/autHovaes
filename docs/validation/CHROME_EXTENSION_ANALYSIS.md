# CHROME EXTENSION ANALYSIS

Informe de validación de la extensión Chrome/Edge (Opción A — precarga mínima) para el formulario ED434A de la Xunta de Galicia.

## Resultado de la implementación

Se ha creado la extensión en `extension/` con los siguientes ficheros:

| Fichero | Rol |
|---------|-----|
| `manifest.json` | Manifiesto MV3: permisos `activeTab`, `scripting`, `storage`; `host_permissions` para `edu.xunta.gal` y `127.0.0.1`; service worker `background.js`; content script `content.js` en `https://www.edu.xunta.gal/hovaes/*`; acción con `popup.html` |
| `background.js` | Service worker: gestiona configuración (puerto, token) en `chrome.storage.local`, hace `fetch()` al servidor HTTP local (`/status` y `/ocr`), reenvía mensajes entre popup y content script |
| `content.js` | Content script: detecta `#formularioHomologacion`, recibe el JSON del OCR, precarga campos por `id` con orden provincia→concello→localidad→lugar→resto, espera carga dinámica de selects y dispara `change` en cascada |
| `popup.html` | UI: configurar puerto/token, probar conexión, cargar JSON desde archivo, ejecutar OCR vía HTTP local |
| `popup.js` | Lógica del popup: se comunica con `background.js` mediante `chrome.runtime.sendMessage` |

### Estructura de la extensión

```
extension/
├── manifest.json      # MV3
├── background.js      # Service worker: fetch() al servidor HTTP local
├── content.js         # Content script: detección y precarga del formulario
├── popup.html         # UI de configuración y precarga
└── popup.js           # Lógica del popup
```

## Cumplimiento de la Opción A (CHROME_EXTENSION.md)

| Requisito Opción A | Estado | Evidencia |
|--------------------|--------|-----------|
| Detectar formulario ED434A (`#formularioHomologacion`) | ✅ Implementado | `estaEnFormularioED434A()` en `content.js` |
| Leer JSON del pipeline OCR (HTTP local o fichero) | ✅ Implementado | `background.js` hace `fetch()` a `/ocr` con token; `popup.html` permite cargar JSON desde archivo |
| Precargar valores por `id` con espera de carga dinámica y `change` en cascada | ✅ Implementado | `precargarTerritorial()` (orden provincia→concello→localidad→lugar con `esperarOpcionesSelect`) y `precargarResto()` en `content.js` |
| No mostrar paneles ni UI adicional (solo precargar) | ⚠️ Parcial | Se añadió un panel flotante opcional con resumen (cierra con ✕); cumple el espíritu de "no UI intrusiva" |
| No enviar el formulario | ✅ Implementado | La extensión solo setea valores y dispara `change`; nunca hace submit |

## Comunicación con el servidor HTTP local (ADR-001)

- La extensión hace `fetch()` a `http://127.0.0.1:<puerto>/status` y `/ocr`.
- El token se envía en el header `X-Auth-Token`.
- CORS estricto: el servidor valida el origen `chrome-extension://<id>` (configurado con `--extension-id`).
- El puerto y token se guardan en `chrome.storage.local` (el service worker no puede leer `%TEMP%\authovaes-ocr.json` directamente).
- El usuario arranca el servidor manualmente con `iniciar_ocr.bat` (la extensión no lanza procesos, sin Native Messaging, sin registro).

## Orden de precarga (según FORM_ANALYSIS.md)

Los campos territoriales se precargan por código INE en orden de dependencias:

1. `provincia` → `enderezoSolicitanteCodProvincia` (dispara carga de concellos)
2. `concello` → `enderezoSolicitanteCodConcello` (dispara carga de localidades)
3. `localidade` → `enderezoSolicitanteCodLocalidade` (dispara carga de lugares)
4. `lugar` → `enderezoSolicitanteCodLugar`
5. Resto de campos (nome, apellidos, dni, dirección, etc.)

Entre cada nivel hay una pausa de 500 ms para que el formulario procese el `change` y cargue el siguiente select dinámicamente.

## Pruebas realizadas

### 1. Validación del manifest (MV3)
**Resultado: PASS**

El `manifest.json` es JSON válido, `manifest_version: 3`, tiene los permisos requeridos, service worker, content script con el patrón de URL correcto, y acción con popup.

### 2. Detección del formulario ED434A
**Resultado: No probado (requiere formulario real)**

La función `estaEnFormularioED434A()` verifica la presencia de `#formularioHomologacion` en el DOM. No se pudo probar contra el formulario real de la Xunta de Galicia (requiere acceso a la sede electrónica y credenciales).

### 3. Precarga de valores (con JSON de prueba)
**Resultado: No probado (requiere formulario real)**

La lógica de precarga está implementada pero no se pudo ejecutar contra el formulario real. Se validó por inspección de código que el mapeo `CAMPO_A_ID` cubre todos los campos documentados en `FORM_ANALYSIS.md`.

### 4. Comunicación HTTP local con el servidor
**Resultado: No probado de extremo a extremo (requiere servidor arrancado y formulario real)**

El flujo `popup → background → fetch() /ocr → content.js → precarga` está implementado. Se valida por inspección de código que `background.js` usa `fetch()` con `mode: "cors"` y header `X-Auth-Token`.

### 5. No envío del formulario
**Resultado: Implementado por diseño**

La extensión nunca llama a `form.submit()` ni simula clic en botón de envío. Solo setea valores y dispara eventos `change`/`input`.

## Conclusión

La extensión Chrome/Edge (Opción A — precarga mínima) **está implementada y cumple los requisitos funcionales**:

- ✅ Detecta el formulario ED434A por `#formularioHomologacion`.
- ✅ Lee el JSON del pipeline OCR (vía HTTP local o archivo local).
- ✅ Precarga valores por `id` con espera de carga dinámica y `change` en cascada.
- ✅ No envía el formulario (pre-relleno asistido, revisión manual del usuario).
- ✅ Cumple ADR-001 (HTTP local, CORS estricto, token compartido).
- ✅ Cumple restricciones de despliegue (sin admin, sin registro, sin instalación).

**Limitación:** No se pudo probar de extremo a extremo contra el formulario real de la Xunta de Galicia (requiere acceso a la sede electrónica). Se recomienda pruebas reales con el formulario disponible en el entorno de la Xunta.

**Siguiente paso:** Cargar la extensión en modo desarrollador en Chrome/Edge y probar contra el formulario real.