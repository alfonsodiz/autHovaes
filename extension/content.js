/**
 * content.js — Content script de la extensión autHovaes.
 *
 * Se inyecta en https://www.edu.xunta.gal/hovaes/*.
 * Detecta el formulario ED434A (#formularioHomologacion), recibe el JSON
 * del pipeline OCR desde el background y precarga los valores en los
 * campos del formulario por id, con espera de carga dinámica y change
 * en cascada.
 *
 * Nunca envía el formulario. El usuario revisa y envía manualmente.
 */

// Mapeo de campos del JSON de OCR -> id del elemento en el formulario ED434A
const CAMPO_A_ID = {
  nome: "nome",
  primeiroApelido: "primeiroApelido",
  segundoApelido: "segundoApelido",
  dni: "doiSolicitante",
  tipoVia: "enderezoSolicitanteTipoVia",
  nomeVia: "enderezoSolicitanteNomeVia",
  numero: "enderezoSolicitanteNumero",
  bloque: "enderezoSolicitanteBloque",
  andar: "enderezoSolicitanteAndar",
  porta: "enderezoSolicitantePorta",
  parroquia: "enderezoSolicitanteParroquia",
  lugar: "enderezoSolicitanteCodLugar",
  cp: "enderezoSolicitanteCp",
  provincia: "enderezoSolicitanteCodProvincia",
  concello: "enderezoSolicitanteCodConcello",
  localidade: "enderezoSolicitanteCodLocalidade",
  telefono: "telefono",
  telefonoMovil: "mobil",
  correo: "mail",
  dataNacemento: "formularioHomologacion_solicitude_dataNacementoSolicitante",
  sexo: "sexo",
  nomeRepresentante: "nomeRepresentante",
  tituloEstranxeiro: "nomeTituloExtranjeiro",
  paisTitulo: "codPais",
  nomeCentro: "nomeCentro",
  anoAcademico: "codAnoAcademico",
  examesOficiais: "examesOficiaisSuperados",
};

// IDs de los radios de sexo
const RADIO_SEXO = {
  F: "formularioHomologacion_solicitude_xeneroSolicitanteF",
  M: "formularioHomologacion_solicitude_xeneroSolicitanteM",
};

// Orden de precarga de campos territoriales (dependencias en cascada)
const ORDEN_TERRITORIAL = [
  { campo: "provincia", id: "enderezoSolicitanteCodProvincia" },
  { campo: "concello", id: "enderezoSolicitanteCodConcello" },
  { campo: "localidade", id: "enderezoSolicitanteCodLocalidade" },
  { campo: "lugar", id: "enderezoSolicitanteCodLugar" },
];

let jsonDatos = null;
let panelFlotante = null;

// ---------------------------------------------------------------------------
// Utilidades de DOM
// ---------------------------------------------------------------------------

function esperarElemento(id, timeoutMs = 10000) {
  return new Promise((resolve) => {
    const t0 = Date.now();
    function probar() {
      const el = document.getElementById(id);
      if (el) {
        resolve(el);
        return;
      }
      if (Date.now() - t0 >= timeoutMs) {
        resolve(null);
        return;
      }
      requestAnimationFrame(probar);
    }
    probar();
  });
}

/**
 * Espera a que un select tenga opciones distintas del placeholder vacío.
 * Devuelve true si se cargaron opciones, false si timeout.
 */
async function esperarOpcionesSelect(id, timeoutMs = 10000) {
  const t0 = Date.now();
  function probar() {
    const el = document.getElementById(id);
    if (!el) return false;
    const opcionesReales = Array.from(el.options).filter(
      (o) => o.value && o.value !== ""
    );
    if (opcionesReales.length > 0) return true;
    if (Date.now() - t0 >= timeoutMs) return false;
    return null;
  }
  return new Promise((resolve) => {
    function bucle() {
      const r = probar();
      if (r === true) {
        resolve(true);
      } else if (r === false) {
        resolve(false);
      } else {
        requestAnimationFrame(bucle);
      }
    }
    bucle();
  });
}

/**
 * Setea el valor de un select y dispara change.
 * Devuelve true si se encontró la option y se seteo.
 */
function setearSelect(id, valor) {
  const el = document.getElementById(id);
  if (!el) return false;
  for (const opcion of el.options) {
    if (opcion.value == valor) {
      el.value = valor;
      el.dispatchEvent(new Event("change", { bubbles: true }));
      // También actualizar el input visible del combobox si existe
      const inputVisible = document.getElementById(id + "_input");
      if (inputVisible) {
        inputVisible.value = opcion.text;
        inputVisible.dispatchEvent(new Event("input", { bubbles: true }));
        inputVisible.dispatchEvent(new Event("change", { bubbles: true }));
      }
      return true;
    }
  }
  return false;
}

/**
 * Setea un combobox: select por código INE + input visible por texto.
 * Devuelve true si se encontró y se seteo ambos.
 */
function setearCombobox(idSelect, valor, textoVisible) {
  const exitoSelect = setearSelect(idSelect, valor);
  if (!exitoSelect) return false;
  // Actualizar input visible con el texto proporcionado
  if (textoVisible) {
    const inputVisible = document.getElementById(idSelect + "_input");
    if (inputVisible) {
      inputVisible.value = textoVisible;
      inputVisible.dispatchEvent(new Event("input", { bubbles: true }));
      inputVisible.dispatchEvent(new Event("change", { bubbles: true }));
    }
  }
  return true;
}

/**
 * Setea el valor de un input de texto.
 */
function setearInput(id, valor) {
  const el = document.getElementById(id);
  if (!el) return false;
  el.value = valor;
  el.dispatchEvent(new Event("input", { bubbles: true }));
  el.dispatchEvent(new Event("change", { bubbles: true }));
  return true;
}

/**
 * Marca un radio por su id.
 */
function setearRadio(idRadio) {
  const el = document.getElementById(idRadio);
  if (!el) return false;
  el.checked = true;
  el.dispatchEvent(new Event("change", { bubbles: true }));
  return true;
}

/**
 * Marca un checkbox por su id.
 */
function setearCheckbox(id, marcado) {
  const el = document.getElementById(id);
  if (!el) return false;
  el.checked = marcado === true;
  el.dispatchEvent(new Event("change", { bubbles: true }));
  return true;
}

// ---------------------------------------------------------------------------
// Detección del formulario ED434A
// ---------------------------------------------------------------------------

function estaEnFormularioED434A() {
  return !!document.getElementById("formularioHomologacion");
}

// ---------------------------------------------------------------------------
// Precarga de campos
// ---------------------------------------------------------------------------

/**
 * Precarga los campos territoriales en orden, esperando la carga dinámica
 * de cada select antes de continuar con el siguiente nivel.
 */
async function precargarTerritorial(campos) {
  for (const paso of ORDEN_TERRITORIAL) {
    const campo = campos[paso.campo];
    if (!campo || !campo.value) continue;

    const id = paso.id;
    const el = await esperarElemento(id, 5000);
    if (!el) {
      console.warn(`[autHovaes] No se encontró el elemento ${id}`);
      continue;
    }

    if (el.tagName === "SELECT") {
      const tieneOpciones = await esperarOpcionesSelect(id, 8000);
      if (!tieneOpciones) {
        console.warn(`[autHovaes] El select ${id} no tiene opciones tras esperar`);
      }
    }

    const exito = setearCombobox(id, campo.value, campo.nome);
    if (exito) {
      console.log(`[autHovaes] Precargado ${id} = ${campo.value} (${campo.nome || ""})`);
    } else {
      console.warn(`[autHovaes] No se encontró option con valor ${campo.value} en ${id}`);
    }

    await new Promise((r) => setTimeout(r, 500));
  }
}

/**
 * Precarga el resto de campos (no territoriales) del formulario.
 */
function precargarResto(campos) {
  const camposOrd = [
    "nome",
    "primeiroApelido",
    "segundoApelido",
    "dni",
    "tipoVia",
    "nomeVia",
    "numero",
    "bloque",
    "andar",
    "porta",
    "parroquia",
    "cp",
    "telefono",
    "telefonoMovil",
    "correo",
    "dataNacemento",
    "sexo",
    "nomeRepresentante",
    "tituloEstranxeiro",
    "paisTitulo",
    "nomeCentro",
    "anoAcademico",
    "examesOficiales",
  ];

  for (const campo of camposOrd) {
    const datos = campos[campo];
    if (!datos || !datos.value) continue;

    const id = CAMPO_A_ID[campo];
    if (!id) continue;

    if (campo === "sexo") {
      const idRadio = RADIO_SEXO[datos.value];
      if (idRadio) setearRadio(idRadio);
      continue;
    }

    const el = document.getElementById(id);
    if (!el) continue;

    if (el.tagName === "SELECT") {
      setearSelect(id, datos.value);
    } else if (el.tagName === "INPUT") {
      if (el.type === "checkbox") {
        setearCheckbox(id, true);
      } else {
        setearInput(id, datos.value);
      }
    } else if (el.tagName === "TEXTAREA") {
      el.value = datos.value;
      el.dispatchEvent(new Event("input", { bubbles: true }));
      el.dispatchEvent(new Event("change", { bubbles: true }));
    }
  }
}

/**
 * Ejecuta la precarga completa del JSON recibido.
 */
async function ejecutarPrecarga(datosJson) {
  if (!estaEnFormularioED434A()) {
    console.warn("[autHovaes] No se detectó el formulario ED434A en esta página");
    return { ok: false, error: "No se detectó el formulario ED434A" };
  }

  const campos = datosJson.fields || {};
  const matching = datosJson.matching || {};

  if (matching.provincia && matching.provincia.codigo) {
    if (!campos.provincia) campos.provincia = {};
    campos.provincia.value = matching.provincia.codigo;
    campos.provincia.nome = matching.provincia.nome || "";
  }
  if (matching.concello && matching.concello.codigo) {
    if (!campos.concello) campos.concello = {};
    campos.concello.value = matching.concello.codigo;
    campos.concello.nome = matching.concello.nome || "";
  }
  if (matching.localidade && matching.localidade.codigo) {
    if (!campos.localidade) campos.localidade = {};
    campos.localidade.value = matching.localidade.codigo;
    campos.localidade.nome = matching.localidade.nome || "";
  }
  if (matching.lugar && matching.lugar.codigo) {
    if (!campos.lugar) campos.lugar = {};
    campos.lugar.value = matching.lugar.codigo;
    campos.lugar.nome = matching.lugar.nome || "";
  }

  await precargarTerritorial(campos);
  precargarResto(campos);

  mostrarPanelResumen(campos);

  return { ok: true, camposPrecargados: Object.keys(campos).length };
}

// ---------------------------------------------------------------------------
// Panel flotante resumen (opcional)
// ---------------------------------------------------------------------------

function mostrarPanelResumen(campos) {
  if (panelFlotante) panelFlotante.remove();

  const total = Object.keys(campos).length;
  const conValor = Object.values(campos).filter((c) => c && c.value).length;

  panelFlotante = document.createElement("div");
  panelFlotante.id = "autHovaes-panel";
  panelFlotante.style.cssText = `
    position: fixed;
    top: 10px;
    right: 10px;
    z-index: 2147483647;
    background: #e8f5e9;
    border: 1px solid #2e7d32;
    border-radius: 6px;
    padding: 12px;
    font-family: Arial, sans-serif;
    font-size: 13px;
    color: #1b5e20;
    max-width: 260px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.15);
  `;
  panelFlotante.innerHTML = `
    <div style="font-weight: bold; margin-bottom: 6px; display: flex; justify-content: space-between; align-items: center;">
      <span>autHovaes — Precarga ED434A</span>
      <button id="autHovaes-cerrar-panel" style="background:none;border:none;cursor:pointer;font-size:16px;padding:0 4px;">✕</button>
    </div>
    <div style="font-size: 12px; margin-bottom: 4px;">Campos precargados: <b>${conValor} / ${total}</b></div>
    <div style="font-size: 11px; color: #558; margin-top: 4px;">Revisa los valores antes de enviar.</div>
  `;

  panelFlotante.querySelector("#autHovaes-cerrar-panel").addEventListener("click", () => {
    panelFlotante.remove();
    panelFlotante = null;
  });

  document.body.appendChild(panelFlotante);
}

// ---------------------------------------------------------------------------
// Escucha de mensajes del background
// ---------------------------------------------------------------------------

chrome.runtime.onMessage.addListener((mensaje) => {
  if (mensaje.tipo === "jsonParaPrecarga" && mensaje.data) {
    ejecutarPrecarga(mensaje.data).then((resultado) => {
      console.log(
        `[autHovaes] ${
          resultado.ok ? "Precarga completada" : "Precarga falló"
        }: ${resultado.error || ""}`
      );
    });
  }
});

// Auto-detección al cargar el content script
console.log("[autHovaes] Content script cargado en", location.href);