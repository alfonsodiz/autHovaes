/**
 * background.js — Service worker de la extensión autHovaes.
 *
 * Gestiona la configuración del servidor HTTP local (puerto, token) en
 * chrome.storage.local, hace fetch() al servidor (ADR-001) y reenvía
 * mensajes entre el popup y el content script.
 *
 * No puede leer directamente %TEMP%\authovaes-ocr.json (el service worker
 * no tiene acceso al sistema de archivos). El usuario introduce el puerto
 * y el token en el popup, o selecciona un JSON local mediante
 * <input type="file">.
 */

const STORAGE_KEYS = {
  puerto: "authovaes_puerto",
  token: "authovaes_token",
  extensionId: "authovaes_extension_id",
  ultimoJson: "authovaes_ultimo_json",
};

// ---------------------------------------------------------------------------
// Utilidades de storage
// ---------------------------------------------------------------------------

async function getConfig() {
  const items = await chrome.storage.local.get([
    STORAGE_KEYS.puerto,
    STORAGE_KEYS.token,
    STORAGE_KEYS.ultimoJson,
  ]);
  return {
    puerto: items[STORAGE_KEYS.puerto] || null,
    token: items[STORAGE_KEYS.token] || null,
    ultimoJson: items[STORAGE_KEYS.ultimoJson] || null,
  };
}

async function setConfig({ puerto, token, ultimoJson } = {}) {
  const datos = {};
  if (puerto !== undefined) datos[STORAGE_KEYS.puerto] = puerto;
  if (token !== undefined) datos[STORAGE_KEYS.token] = token;
  if (ultimoJson !== undefined) datos[STORAGE_KEYS.ultimoJson] = ultimoJson;
  await chrome.storage.local.set(datos);
}

// ---------------------------------------------------------------------------
// Comunicación con el servidor HTTP local
// ---------------------------------------------------------------------------

function servidorUrl(puerto) {
  return `http://127.0.0.1:${puerto}`;
}

/**
 * Comprueba si el servidor está disponible (GET /status).
 * Devuelve { ok: true, data: {...} } o { ok: false, error: "..." }.
 */
async function comprobarServidor(puerto, token) {
  try {
    const resp = await fetch(`${servidorUrl(puerto)}/status`, {
      method: "GET",
      headers: {
        "X-Auth-Token": token || "",
        "Content-Type": "application/json",
      },
      mode: "cors",
    });
    if (!resp.ok) {
      return { ok: false, error: `HTTP ${resp.status}` };
    }
    const data = await resp.json();
    return { ok: true, data };
  } catch (e) {
    return { ok: false, error: e.message };
  }
}

/**
 * Ejecuta OCR sobre un PDF mediante POST /ocr.
 * pdf_path es una ruta local del sistema de archivos del servidor Python.
 * Devuelve { ok: true, data: {...} } o { ok: false, error: "..." }.
 */
async function ejecutarOCR(puerto, token, pdfPath) {
  try {
    const resp = await fetch(`${servidorUrl(puerto)}/ocr`, {
      method: "POST",
      headers: {
        "X-Auth-Token": token || "",
        "Content-Type": "application/json",
      },
      mode: "cors",
      body: JSON.stringify({ pdf_path: pdfPath }),
    });
    const body = await resp.json();
    if (!resp.ok) {
      return { ok: false, error: body.error || `HTTP ${resp.status}` };
    }
    return { ok: true, data: body };
  } catch (e) {
    return { ok: false, error: e.message };
  }
}

/**
 * Ejecuta OCR en modo depuración sobre un PDF enviado en base64.
 * pdfBase64 es el contenido del PDF codificado en base64 (sin el prefijo data:).
 * pdfName es el nombre original del fichero.
 * Devuelve { ok: true, data: {...} } o { ok: false, error: "..." }.
 * El campo data incluye p1_png_base64, bboxes_png_base64 y debug_json_full.
 */
async function ejecutarOCRDebug(puerto, token, pdfBase64, pdfName) {
  try {
    const resp = await fetch(`${servidorUrl(puerto)}/ocr`, {
      method: "POST",
      headers: {
        "X-Auth-Token": token || "",
        "Content-Type": "application/json",
      },
      mode: "cors",
      body: JSON.stringify({
        pdf_base64: pdfBase64,
        pdf_name: pdfName,
        debug: true,
      }),
    });
    const body = await resp.json();
    if (!resp.ok) {
      return { ok: false, error: body.error || `HTTP ${resp.status}` };
    }
    return { ok: true, data: body };
  } catch (e) {
    return { ok: false, error: e.message };
  }
}

// ---------------------------------------------------------------------------
// Escucha de mensajes (popup <-> background <-> content script)
// ---------------------------------------------------------------------------

chrome.runtime.onMessage.addListener((mensaje, remitente, enviarRespuesta) => {
  const manejar = async () => {
    try {
      switch (mensaje.tipo) {
        case "guardarConfig": {
          await setConfig({
            puerto: mensaje.puerto,
            token: mensaje.token,
          });
          enviarRespuesta({ ok: true });
          break;
        }

        case "obtenerConfig": {
          const config = await getConfig();
          enviarRespuesta({ ok: true, config });
          break;
        }

        case "comprobarServidor": {
          const config = await getConfig();
          const resultado = await comprobarServidor(config.puerto, config.token);
          enviarRespuesta(resultado);
          break;
        }

        case "ejecutarOCR": {
          const config = await getConfig();
          const resultado = await ejecutarOCR(
            config.puerto,
            config.token,
            mensaje.pdfPath
          );
          if (resultado.ok) {
            await setConfig({ ultimoJson: resultado.data });
          }
          enviarRespuesta(resultado);
          break;
        }

        case "ejecutarOCRDebug": {
          const config = await getConfig();
          const resultado = await ejecutarOCRDebug(
            config.puerto,
            config.token,
            mensaje.pdfBase64,
            mensaje.pdfName
          );
          enviarRespuesta(resultado);
          break;
        }

        case "enviarJsonContent": {
          const [pestana] = await chrome.tabs.query({
            active: true,
            currentWindow: true,
          });
          if (pestana && pestana.id) {
            await chrome.tabs.sendMessage(pestana.id, {
              tipo: "jsonParaPrecarga",
              data: mensaje.data,
            });
            enviarRespuesta({ ok: true });
          } else {
            enviarRespuesta({ ok: false, error: "No hay pestaña activa" });
          }
          break;
        }

        case "cargarJsonArchivo": {
          await setConfig({ ultimoJson: mensaje.data });
          enviarRespuesta({ ok: true });
          break;
        }

        default: {
          enviarRespuesta({ ok: false, error: `Tipo desconocido: ${mensaje.tipo}` });
        }
      }
    } catch (e) {
      enviarRespuesta({ ok: false, error: e.message });
    }
  };

  manejar();
  return true;
});

// ---------------------------------------------------------------------------
// Instalación: guardar el ID de la extensión para CORS
// ---------------------------------------------------------------------------

chrome.runtime.onInstalled.addListener(async () => {
  const id = chrome.runtime.id;
  await setConfig({ extensionId: id });
  console.log(`[autHovaes] Extensión instalada. ID: ${id}`);
});