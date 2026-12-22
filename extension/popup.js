/**
 * popup.js — Lógica del popup de la extensión autHovaes.
 *
 * Se comunica con background.js mediante chrome.runtime.sendMessage.
 */

const $ = (id) => document.getElementById(id);

function mostrarEstado(elementoId, texto, tipo) {
  const el = $(elementoId);
  el.textContent = texto;
  el.className = "estado " + tipo;
  el.style.display = "block";
}

function ocultarEstado(elementoId) {
  const el = $(elementoId);
  el.style.display = "none";
}

// ---------------------------------------------------------------------------
// Cargar configuración guardada al abrir el popup
// ---------------------------------------------------------------------------

chrome.runtime.sendMessage({ tipo: "obtenerConfig" }, (respuesta) => {
  if (respuesta && respuesta.ok && respuesta.config) {
    const { puerto, token } = respuesta.config;
    if (puerto) $("puerto").value = puerto;
    if (token) $("token").value = token;
  }
});

// ---------------------------------------------------------------------------
// Guardar configuración
// ---------------------------------------------------------------------------

$("btnGuardar").addEventListener("click", () => {
  const puerto = $("puerto").value.trim();
  const token = $("token").value.trim();
  if (!puerto || !token) {
    mostrarEstado("estadoConexion", "Puerto y token son obligatorios", "err");
    return;
  }
  chrome.runtime.sendMessage(
    { tipo: "guardarConfig", puerto, token },
    (respuesta) => {
      if (respuesta && respuesta.ok) {
        mostrarEstado("estadoConexion", "Configuración guardada", "ok");
      } else {
        mostrarEstado("estadoConexion", "Error al guardar: " + (respuesta && respuesta.error), "err");
      }
    }
  );
});

// ---------------------------------------------------------------------------
// Probar conexión al servidor
// ---------------------------------------------------------------------------

$("btnProbar").addEventListener("click", () => {
  const puerto = $("puerto").value.trim();
  const token = $("token").value.trim();
  if (!puerto || !token) {
    mostrarEstado("estadoConexion", "Puerto y token son obligatorios", "err");
    return;
  }
  ocultarEstado("estadoConexion");
  $("btnProbar").disabled = true;
  $("btnProbar").textContent = "Probando...";

  chrome.runtime.sendMessage(
    { tipo: "comprobarServidor" },
    (respuesta) => {
      $("btnProbar").disabled = false;
      $("btnProbar").textContent = "Probar conexión al servidor";
      if (respuesta && respuesta.ok) {
        mostrarEstado(
          "estadoConexion",
          `Servidor OK (puerto ${respuesta.data.port}, PID ${respuesta.data.pid})`,
          "ok"
        );
      } else {
        mostrarEstado(
          "estadoConexion",
          "Servidor no disponible: " + (respuesta && respuesta.error),
          "err"
        );
      }
    }
  );
});

// ---------------------------------------------------------------------------
// Cargar JSON desde archivo local
// ---------------------------------------------------------------------------

$("btnCargarJson").addEventListener("click", () => {
  const input = $("archivoJson");
  if (!input.files || input.files.length === 0) {
    mostrarEstado("estadoJson", "Selecciona un archivo JSON primero", "err");
    return;
  }
  const file = input.files[0];
  const lector = new FileReader();
  lector.onload = (e) => {
    try {
      const datos = JSON.parse(e.target.result);
      chrome.runtime.sendMessage(
        { tipo: "cargarJsonArchivo", data: datos },
        (respuesta) => {
          if (respuesta && respuesta.ok) {
            mostrarEstado("estadoJson", "JSON cargado. Ahora envíalo al formulario.", "ok");
          } else {
            mostrarEstado("estadoJson", "Error: " + (respuesta && respuesta.error), "err");
          }
        }
      );
    } catch (err) {
      mostrarEstado("estadoJson", "JSON inválido: " + err.message, "err");
    }
  };
  lector.readAsText(file);
});

// ---------------------------------------------------------------------------
// Enviar JSON cargado al content script de la pestaña activa
// ---------------------------------------------------------------------------

function enviarJsonActivo() {
  chrome.runtime.sendMessage({ tipo: "obtenerConfig" }, (respuesta) => {
    if (!respuesta || !respuesta.ok || !respuesta.config || !respuesta.config.ultimoJson) {
      mostrarEstado("estadoJson", "No hay JSON cargado. Selecciona un archivo JSON.", "err");
      return;
    }
    chrome.runtime.sendMessage(
      { tipo: "enviarJsonContent", data: respuesta.config.ultimoJson },
      (res2) => {
        if (res2 && res2.ok) {
          mostrarEstado("estadoJson", "JSON enviado al formulario ED434A", "ok");
        } else {
          mostrarEstado("estadoJson", "Error al enviar: " + (res2 && res2.error), "err");
        }
      }
    );
  });
}

// Botón para enviar JSON al formulario
const btnEnviar = document.createElement("button");
btnEnviar.textContent = "Enviar JSON al formulario (pestaña activa)";
btnEnviar.style.width = "100%";
btnEnviar.style.padding = "8px 12px";
btnEnviar.style.background = "#2e7d32";
btnEnviar.style.color = "#fff";
btnEnviar.style.border = "none";
btnEnviar.style.borderRadius = "4px";
btnEnviar.style.fontSize = "13px";
btnEnviar.style.cursor = "pointer";
btnEnviar.style.marginTop = "6px";
btnEnviar.addEventListener("click", enviarJsonActivo);
$("archivoJson").parentNode.appendChild(btnEnviar);

// ---------------------------------------------------------------------------
// Ejecutar OCR vía HTTP local y precargar
// ---------------------------------------------------------------------------

$("btnEjecutarOCR").addEventListener("click", () => {
  const pdfPath = $("pdfPath").value.trim();
  if (!pdfPath) {
    mostrarEstado("estadoOCR", "Escribe la ruta del PDF", "err");
    return;
  }
  ocultarEstado("estadoOCR");
  $("btnEjecutarOCR").disabled = true;
  $("btnEjecutarOCR").textContent = "Ejecutando OCR...";

  chrome.runtime.sendMessage(
    { tipo: "ejecutarOCR", pdfPath },
    (respuesta) => {
      $("btnEjecutarOCR").disabled = false;
      $("btnEjecutarOCR").textContent = "Ejecutar OCR y precargar";
      if (respuesta && respuesta.ok) {
        mostrarEstado("estadoOCR", "OCR completado. JSON enviado al formulario.", "ok");
        chrome.runtime.sendMessage(
          { tipo: "enviarJsonContent", data: respuesta.data },
          (res2) => {
            if (res2 && res2.ok) {
              mostrarEstado("estadoOCR", "Valores precargados en el formulario ED434A", "ok");
            } else {
              mostrarEstado(
                "estadoOCR",
                "OCR OK pero error al enviar al formulario: " + (res2 && res2.error),
                "err"
              );
            }
          }
        );
      } else {
        mostrarEstado(
          "estadoOCR",
          "Error en OCR: " + (respuesta && respuesta.error),
          "err"
        );
      }
    }
  );
});

// ---------------------------------------------------------------------------
// Modo de depuración: seleccionar PDF local y ejecutar OCR + debug
// ---------------------------------------------------------------------------

$("btnDebugPDF").addEventListener("click", () => {
  const input = $("archivoPdf");
  if (!input.files || input.files.length === 0) {
    mostrarEstado("estadoDebug", "Selecciona un archivo PDF primero", "err");
    return;
  }
  const file = input.files[0];
  const lector = new FileReader();
  lector.onload = (e) => {
    const base64 = e.target.result.split(",")[1]; // quitar data:application/pdf;base64,
    ocultarEstado("estadoDebug");
    $("btnDebugPDF").disabled = true;
    $("btnDebugPDF").textContent = "Procesando...";

    chrome.runtime.sendMessage(
      { tipo: "ejecutarOCRDebug", pdfBase64: base64, pdfName: file.name },
      (respuesta) => {
        $("btnDebugPDF").disabled = false;
        $("btnDebugPDF").textContent = "Ejecutar OCR + Depuración";
        if (respuesta && respuesta.ok) {
          const data = respuesta.data;
          // Guardar los archivos de depuración usando la API de descargas de Chrome
          const downloads = [];
          if (data.p1_png_base64) {
            downloads.push({
              url: "data:image/png;base64," + data.p1_png_base64,
              filename: file.name.replace(/\.pdf$/i, "") + "_p1.png",
              saveAs: true,
            });
          }
          if (data.bboxes_png_base64) {
            downloads.push({
              url: "data:image/png;base64," + data.bboxes_png_base64,
              filename: file.name.replace(/\.pdf$/i, "") + "_bboxes.png",
              saveAs: true,
            });
          }
          if (data.debug_json_full) {
            downloads.push({
              url: "data:application/json;base64," + btoa(unescape(encodeURIComponent(JSON.stringify(data.debug_json_full, null, 2)))),
              filename: file.name.replace(/\.pdf$/i, "") + "_debug.json",
              saveAs: true,
            });
          }
          downloads.forEach((d) => chrome.downloads.download(d));
          mostrarEstado("estadoDebug", "Depuración completada. Archivos guardados en Descargas.", "ok");
        } else {
          mostrarEstado(
            "estadoDebug",
            "Error en depuración: " + (respuesta && respuesta.error),
            "err"
          );
        }
      }
    );
  };
  lector.readAsDataURL(file);
});