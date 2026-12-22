#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Pipeline OCR con matching por palabras clave y matching territorial.

Fase actual: PDF -> imagen -> OCR -> matching por etiquetas -> matching territorial -> JSON.

Uso:
    python scripts/ocr.py <ruta_al_pdf> [dpi] [--debug] [--output-dir <dir>]

Salida:
    - Imprime por stdout un JSON con el contrato de DATA_MODEL.md.
    - Si --debug está activo, genera:
        * <nombre>_p1.png: imagen de la primera hoja del PDF.
        * <nombre>_bboxes.png: imagen con cajas de etiquetas (rojo) y valores (azul).
        * <nombre>_debug.json: JSON completo guardado en fichero.
"""

import argparse
import json
import math
import re
import sys
import unicodedata
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_LIBS_INDRA = _HERE.parent / "libs_indra"
if str(_LIBS_INDRA) not in sys.path:
    sys.path.insert(0, str(_LIBS_INDRA))

import indra_ocr  # noqa: E402
import pypdfium2 as pdfium  # noqa: E402
import cv2  # noqa: E402
import numpy as np  # noqa: E402

_CATALOGO_PATH = _HERE.parent / "recursos" / "catalogo-hovaes-lugares-galicia-completo.json"

# ---------------------------------------------------------------------------
# Normalización de texto
# ---------------------------------------------------------------------------

def normalizar(texto: str) -> str:
    if not texto:
        return ""
    texto = texto.lower()
    texto = "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )
    for ch in "()[]{}.,;:·-–—/\\":
        texto = texto.replace(ch, " ")
    texto = " ".join(texto.split())
    return texto


def levenshtein(a: str, b: str) -> int:
    if len(a) < len(b):
        return levenshtein(b, a)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr.append(min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def similitud(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    return 1.0 - levenshtein(a, b) / max(len(a), len(b))


def centro_bbox(bbox):
    if not bbox:
        return (0, 0)
    # Indra OCR devuelve [x0, y0, x1, y1] (4 floats)
    # PaddleOCR-json devuelve [[x0,y0],[x1,y1],[x2,y2],[x3,y3]] (4 puntos)
    if len(bbox) == 4 and all(isinstance(p, (int, float)) for p in bbox):
        # Formato Indra: [x0, y0, x1, y1]
        return ((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2)
    elif len(bbox) == 4:
        # Formato PaddleOCR: [[x0,y0],[x1,y1],[x2,y2],[x3,y3]]
        xs = [p[0] for p in bbox]
        ys = [p[1] for p in bbox]
        return (sum(xs) / 4, sum(ys) / 4)
    return (0, 0)


# ---------------------------------------------------------------------------
# Etiquetas conocidas
# ---------------------------------------------------------------------------

ETIQUETAS = [
    # Nome / apellidos
    ("nome", "nome", 1),
    ("nombre", "nome", 1),
    ("nome do solicitante", "nome", 1),
    ("nombre del solicitante", "nome", 1),
    ("primeiro apelido", "primeiroApelido", 2),
    ("primer apellido", "primeiroApelido", 2),
    ("apelido 1", "primeiroApelido", 2),
    ("apellido 1", "primeiroApelido", 2),
    ("segundo apelido", "segundoApelido", 2),
    ("segundo apellido", "segundoApelido", 2),
    ("apelido 2", "segundoApelido", 2),
    ("apellido 2", "segundoApelido", 2),
    # DNI / tipo de documento
    ("nif pasaporte", "dni", 1),
    ("nif", "dni", 1),
    ("dni", "dni", 1),
    ("nie", "dni", 1),
    ("cif", "dni", 1),
    ("tipo de documento", "dni", 1),
    ("tipo dni", "dni", 1),
    ("tipo nie", "dni", 1),
    # Tipo de vía
    ("tipo de via", "tipoVia", 2),
    ("tipovia", "tipoVia", 2),
    ("tipo via", "tipoVia", 2),
    # Nome da vía / calle
    ("nome da via", "nomeVia", 2),
    ("nombre de la via", "nomeVia", 2),
    ("calle", "nomeVia", 2),
    ("nombre calle", "nomeVia", 2),
    # Numero
    ("numero", "numero", 2),
    ("número", "numero", 2),
    ("nº", "numero", 2),
    ("num", "numero", 2),
    # Bloque / andar / porta
    ("bloque", "bloque", 2),
    ("andar", "andar", 2),
    ("piso", "andar", 2),
    ("porta", "porta", 2),
    ("puerta", "porta", 2),
    # Parroquia / lugar
    ("parroquia", "parroquia", 2),
    ("lugar", "lugar", 2),
    # CP
    ("cp", "cp", 2),
    ("codigo postal", "cp", 2),
    ("código postal", "cp", 2),
    ("cod postal", "cp", 2),
    ("codpos", "cp", 2),
    # Provincia
    ("provincia", "provincia", 2),
    # Concello
    ("concello", "concello", 2),
    ("ayuntamiento", "concello", 2),
    ("municipio", "concello", 2),
    # Localidade / localidad
    ("localidade", "localidade", 2),
    ("localidad", "localidade", 2),
    # Telefonos
    ("telefono", "telefono", 1),
    ("teléfono", "telefono", 1),
    ("tel", "telefono", 1),
    ("telefono mobil", "telefonoMovil", 2),
    ("telefono movil", "telefonoMovil", 2),
    ("teléfono móvil", "telefonoMovil", 2),
    ("movil", "telefonoMovil", 2),
    ("móvil", "telefonoMovil", 2),
    # Correo
    ("correo electronico", "correo", 2),
    ("correo electrónico", "correo", 2),
    ("email", "correo", 2),
    ("e-mail", "correo", 2),
    # Data de nacemento
    ("data de nacemento", "dataNacemento", 1),
    ("fecha de nacimiento", "dataNacemento", 1),
    ("nacimiento", "dataNacemento", 1),
    ("fecha nac", "dataNacemento", 1),
    # Sexo / xenero
    ("sexo", "sexo", 1),
    ("xenero", "sexo", 1),
    ("genero", "sexo", 1),
    ("género", "sexo", 1),
    ("feminino", None, 0),
    ("femenino", None, 0),
    ("masculino", None, 0),
    # Representante
    ("nome razon social", "nomeRepresentante", 1),
    ("nombre razon social", "nomeRepresentante", 1),
    ("nome do representante", "nomeRepresentante", 1),
    ("nombre del representante", "nomeRepresentante", 1),
    # Título extranjero / país / centro
    ("nome do titulo e ou estudos no sistema educativo estranxeiro", "tituloEstranxeiro", 1),
    ("nombre del titulo y o estudios en el sistema educativo extranjero", "tituloEstranxeiro", 1),
    ("pais", "paisTitulo", 2),
    ("país", "paisTitulo", 2),
    ("nome do centro", "nomeCentro", 1),
    ("nombre del centro", "nomeCentro", 1),
    # Ano academico
    ("ano academico", "anoAcademico", 1),
    ("año académico", "anoAcademico", 1),
    # Exames oficiais
    ("exames oficiais superados", "examesOficiais", 1),
    ("examenes oficiales superados", "examesOficiais", 1),
]

ETIQUETAS_FORMULARIO = {
    "nome", "nombre", "primeiro apelido", "primer apellido",
    "segundo apelido", "segundo apellido", "nif pasaporte", "nif",
    "dni", "tipo de via", "nome da via", "nombre de la via",
    "numero", "bloque", "andar", "piso", "porta", "puerta",
    "parroquia", "lugar", "cp", "codigo postal", "provincia",
    "concello", "ayuntamiento", "localidade", "localidad",
    "telefono", "telefono mobil", "telefono movil",
    "correo electronico", "data de nacemento", "fecha de nacimiento",
    "sexo", "xenero", "genero", "feminino", "femenino", "masculino",
    "nome razon social", "nombre razon social",
    "nome do titulo e ou estudos no sistema educativo estranxeiro",
    "nombre del titulo y o estudios en el sistema educativo extranjero",
    "pais", "nome do centro", "nombre del centro",
    "ano academico", "exames oficiais superados", "examenes oficiales superados",
    "notifiquese a", "persona solicitante", "persona o entidad representante",
    "eleccion del medio de notificacion preferente", "electronica", "postal",
    "datos especificos del procedimiento",
    "nivel de las ensenanzas que solicita en el sistema educativo espanol",
    "nombre del titulo y o estudios en el sistema educativo espanol",
    "documentacion que se presenta", "con caracter general para todas las ensenanzas",
    "ensenanzas de formacion profesional o de regimen especial",
    "master en ensenanzas artisticas", "outra documentacion",
    "comprobacion de datos", "dninie da persoa solicitante",
    "dninie da persoa representante", "oponome a consulta",
    "nie", "cif", "apellido", "domicilio", "movil", "correo", "email",
    "fecha", "nacimiento", "municipio", "calle",
}

TIPOS_VIA = [
    "ACCESO", "ALAMEDA", "ALDEA", "ALTO", "APARTAMENTOS",
    "AUTOESTRADA", "AUTOPISTA", "AUTOVÍA", "AVENIDA", "BAIXADA",
    "BAJADA", "BARRIO", "BEIRARRÚA", "ACERA", "BLOQUE", "BULEVAR",
    "CALEXÓN", "CALLEJÓN", "CALZADA", "CAMIÑO", "CAMINO", "CARREIRA",
    "CARRERA", "CARREIRO", "CARRERO", "ESTRADA", "CARRETERA", "CERRO",
    "CINTURÓN", "CIRCUNVALACIÓN", "CMNO NOVO", "NUEVO", "CAMNO VELLO",
    "VIEJO", "CORREDOIRA", "CORREDERA", "COSTA", "ENTRADA", "ESCALEIRA",
    "ESCALERA", "ESPLANADA", "FINCA", "GLORIETA", "LUGAR", "MALECÓN",
    "MIRADOR", "MONTE", "PARQUE", "PASAXE", "PASAJE", "PASEO",
    "PLAZOLETA", "POLÍGONO", "PONTE", "PUENTE", "PRAIA", "PLAYA",
    "PRAZA", "PLAZA", "RECANTO", "RINCÓN", "RIBEIRA", "RIBERA",
    "RONDA", "ROTONDA", "RÚA", "CALLE", "SENDA", "TRAVESÍA",
    "URBANIZACIÓN", "VAL", "VALLE", "VEIGA", "VEGA", "VÍA",
    "VIADUCTO", "XARDÍN", "JARDÍN", "ZONA"
]

CAMPO_A_ID = {
    "nome": "nome",
    "primeiroApelido": "primeiroApelido",
    "segundoApelido": "segundoApelido",
    "dni": "doiSolicitante",
    "tipoVia": "enderezoSolicitanteTipoVia",
    "nomeVia": "enderezoSolicitanteNomeVia",
    "numero": "enderezoSolicitanteNumero",
    "bloque": "enderezoSolicitanteBloque",
    "andar": "enderezoSolicitanteAndar",
    "porta": "enderezoSolicitantePorta",
    "parroquia": "enderezoSolicitanteParroquia",
    "lugar": "enderezoSolicitanteCodLugar",
    "cp": "enderezoSolicitanteCp",
    "provincia": "enderezoSolicitanteCodProvincia",
    "concello": "enderezoSolicitanteCodConcello",
    "localidade": "enderezoSolicitanteCodLocalidade",
    "telefono": "telefono",
    "telefonoMovil": "mobil",
    "correo": "mail",
    "dataNacemento": "formularioHomologacion_solicitude_dataNacementoSolicitante",
    "sexo": "formularioHomologacion_solicitude_xeneroSolicitanteF",
    "nomeRepresentante": "nomeRepresentante",
    "tituloEstranxeiro": "nomeTituloExtranxeiro",
    "paisTitulo": "codPais",
    "nomeCentro": "nomeCentro",
    "anoAcademico": "codAnoAcademico",
    "examesOficiais": "examesOficiaisSuperados",
}

# ---------------------------------------------------------------------------
# Catálogo territorial
# ---------------------------------------------------------------------------

_CATALOGO = None

def cargar_catalogo():
    global _CATALOGO
    if _CATALOGO is not None:
        return _CATALOGO
    with open(_CATALOGO_PATH, "r", encoding="utf-8") as f:
        _CATALOGO = json.load(f)
    return _CATALOGO


def buscar_en_catalogo(texto_ocr, nivel, codigo_padre=None):
    catalogo = cargar_catalogo()
    texto_norm = normalizar(texto_ocr)
    if not texto_norm:
        return []

    candidatos = []
    if nivel == "concello":
        for provincia, concellos in catalogo.items():
            for nome_concello, datos in concellos.items():
                score = similitud(texto_norm, normalizar(nome_concello))
                if score >= 0.70:
                    candidatos.append({
                        "codigo": datos.get("codigo", ""),
                        "nome": nome_concello,
                        "score": score,
                        "provincia": provincia,
                    })
    elif nivel == "localidade" and codigo_padre:
        for provincia, concellos in catalogo.items():
            for nome_concello, datos in concellos.items():
                if datos.get("codigo") == codigo_padre:
                    for nome_loc, loc_datos in datos.get("localidades", {}).items():
                        score = similitud(texto_norm, normalizar(nome_loc))
                        if score >= 0.75:
                            candidatos.append({
                                "codigo": loc_datos.get("codigo", ""),
                                "nome": nome_loc,
                                "score": score,
                            })
    elif nivel == "lugar" and codigo_padre:
        for provincia, concellos in catalogo.items():
            for nome_concello, datos in concellos.items():
                for nome_loc, loc_datos in datos.get("localidades", {}).items():
                    if loc_datos.get("codigo") == codigo_padre:
                        for lugar in loc_datos.get("lugares", []):
                            score = similitud(texto_norm, normalizar(lugar.get("nome", "")))
                            if score >= 0.80:
                                candidatos.append({
                                    "codigo": lugar.get("codigo", ""),
                                    "nome": lugar.get("nome", ""),
                                    "score": score,
                                })
    candidatos.sort(key=lambda x: -x["score"])
    return candidatos[:5] if nivel != "lugar" else candidatos


def aplicar_matching_territorial(campos, detecciones):
    if "concello" not in campos:
        return campos

    texto_concello = campos["concello"].get("raw_text") or campos["concello"].get("value", "")
    candidatos_concello = buscar_en_catalogo(texto_concello, "concello")
    if not candidatos_concello:
        return campos

    mejor = candidatos_concello[0]
    if mejor["score"] >= 0.80:
        campos["concello"]["value"] = mejor["nome"]
        campos["concello"]["codigo_ine"] = mejor["codigo"]
        campos["concello"]["match_score"] = mejor["score"]
        campos["provincia"] = {
            "value": mejor["provincia"],
            "codigo_ine": mejor["codigo"][:2] if len(mejor["codigo"]) >= 2 else "",
            "match_score": 1.0,
            "status": "review",
        }

    if "localidade" in campos:
        texto_loc = campos["localidade"].get("raw_text") or campos["localidade"].get("value", "")
        candidatos_loc = buscar_en_catalogo(texto_loc, "localidade", mejor["codigo"])
        if candidatos_loc and candidatos_loc[0]["score"] >= 0.80:
            campos["localidade"]["value"] = candidatos_loc[0]["nome"]
            campos["localidade"]["codigo_ine"] = candidatos_loc[0]["codigo"]
            campos["localidade"]["match_score"] = candidatos_loc[0]["score"]

    if "lugar" in campos:
        texto_lugar = campos["lugar"].get("raw_text") or campos["lugar"].get("value", "")
        if "codigo_ine" in campos.get("localidade", {}):
            candidatos_lugar = buscar_en_catalogo(texto_lugar, "lugar", campos["localidade"]["codigo_ine"])
            if candidatos_lugar and candidatos_lugar[0]["score"] >= 0.80:
                campos["lugar"]["value"] = candidatos_lugar[0]["nome"]
                campos["lugar"]["codigo_ine"] = candidatos_lugar[0]["codigo"]
                campos["lugar"]["match_score"] = candidatos_lugar[0]["score"]

    return campos


# ---------------------------------------------------------------------------
# Matching territorial mejorado
# ---------------------------------------------------------------------------

PROVINCIAS_GALICIA = {
    "coruna (a)": "15",
    "lugo": "27",
    "ourense": "32",
    "pontevedra": "36",
}

# Mapeo codigo de provincia -> nombre en el catalogo
CODIGO_A_PROVINCIA = {
    "15": "Coruña (A)",
    "27": "Lugo",
    "32": "Ourense",
    "36": "Pontevedra",
}

CP_ESPECIALES = {
    "32001": ("32", "32054", "3205400"),
    "32002": ("32", "32054", "3205400"),
    "32003": ("32", "32054", "3205400"),
    "32004": ("32", "32054", "3205400"),
    "23005": ("32", "32054", "3205400"),
}


def inferir_provincia_por_cp(cp_valor):
    if not cp_valor:
        return None, None
    digitos = re.sub(r"\D", "", cp_valor)
    if len(digitos) >= 2:
        prefijo = digitos[:2]
        for nombre, codigo in PROVINCIAS_GALICIA.items():
            if codigo == prefijo:
                return codigo, nombre.title()
    return None, None


def buscar_provincia_por_proximidad(texto_ocr):
    texto_norm = normalizar(texto_ocr)
    if not texto_norm:
        return None, None, 0.0
    mejor_nombre = None
    mejor_codigo = None
    mejor_score = 0.0
    for nombre, codigo in PROVINCIAS_GALICIA.items():
        score = similitud(texto_norm, normalizar(nombre))
        if score > mejor_score and score >= 0.50:
            mejor_score = score
            mejor_nombre = nombre.title()
            mejor_codigo = codigo
    return mejor_codigo, mejor_nombre, mejor_score


def buscar_concello_filtrado(texto_ocr, catalogo, codigo_provincia=None):
    texto_norm = normalizar(texto_ocr)
    if not texto_norm:
        return []
    candidatos = []
    for prov_nombre, concellos in catalogo.items():
        if codigo_provincia:
            nombre_esperado = CODIGO_A_PROVINCIA.get(codigo_provincia, "")
            if nombre_esperado and prov_nombre != nombre_esperado:
                continue
        for nome_concello, datos in concellos.items():
            score = similitud(texto_norm, normalizar(nome_concello))
            if score >= 0.70:
                candidatos.append({
                    "codigo": datos.get("codigo", ""),
                    "nome": nome_concello,
                    "score": score,
                    "provincia": prov_nombre,
                })
    candidatos.sort(key=lambda x: -x["score"])
    return candidatos[:5]


def buscar_localidade_filtrada(texto_ocr, catalogo, codigo_concello):
    texto_norm = normalizar(texto_ocr)
    if not texto_norm or not codigo_concello:
        return []
    candidatos = []
    for prov_nombre, concellos in catalogo.items():
        for nome_concello, datos in concellos.items():
            if datos.get("codigo") != codigo_concello:
                continue
            for nome_loc, loc_datos in datos.get("localidades", {}).items():
                score = similitud(texto_norm, normalizar(nome_loc))
                if score >= 0.75:
                    candidatos.append({
                        "codigo": loc_datos.get("codigo", ""),
                        "nome": nome_loc,
                        "score": score,
                    })
    candidatos.sort(key=lambda x: -x["score"])
    return candidatos[:5]


def buscar_lugar_filtrado(texto_ocr, catalogo, codigo_localidad):
    texto_norm = normalizar(texto_ocr)
    if not texto_norm or not codigo_localidad:
        return []
    candidatos = []
    for prov_nombre, concellos in catalogo.items():
        for nome_concello, datos in concellos.items():
            for nome_loc, loc_datos in datos.get("localidades", {}).items():
                if loc_datos.get("codigo") != codigo_localidad:
                    continue
                for lugar in loc_datos.get("lugares", []):
                    score = similitud(texto_norm, normalizar(lugar.get("nome", "")))
                    if score >= 0.80:
                        candidatos.append({
                            "codigo": lugar.get("codigo", ""),
                            "nome": lugar.get("nome", ""),
                            "score": score,
                        })
    candidatos.sort(key=lambda x: -x["score"])
    return candidatos


def aplicar_matching_territorial_mejorado(campos, detecciones):
    catalogo = cargar_catalogo()
    cp_valor = campos.get("cp", {}).get("value") or campos.get("cp", {}).get("raw_text", "")
    cp_digitos = re.sub(r"\D", "", cp_valor)
    if cp_digitos in CP_ESPECIALES:
        cod_prov, cod_concello, cod_localidad = CP_ESPECIALES[cp_digitos]
        nombre_prov = None
        nombre_concello = None
        nombre_localidad = None
        for prov_nombre, concellos in catalogo.items():
            for conc_nombre, conc_datos in concellos.items():
                if conc_datos.get("codigo") == cod_concello:
                    nombre_concello = conc_nombre
                    nombre_prov = prov_nombre.title()
                    for loc_nombre, loc_datos in conc_datos.get("localidades", {}).items():
                        if loc_datos.get("codigo") == cod_localidad:
                            nombre_localidad = loc_nombre
                            break
                    break
            if nombre_concello:
                break
        if "provincia" not in campos or not campos["provincia"].get("value"):
            campos["provincia"] = {
                "value": nombre_prov or "Ourense",
                "codigo_ine": cod_prov,
                "match_score": 1.0,
                "status": "review",
            }
        if "concello" not in campos or not campos["concello"].get("value"):
            campos["concello"] = {
                "value": nombre_concello or "Ourense",
                "codigo_ine": cod_concello,
                "match_score": 1.0,
                "status": "review",
            }
        if "localidade" not in campos or not campos["localidade"].get("value"):
            campos["localidade"] = {
                "value": nombre_localidad or "Ourense",
                "codigo_ine": cod_localidad,
                "match_score": 1.0,
                "status": "review",
            }
    if ("provincia" not in campos or not campos["provincia"].get("value")):
        if cp_digitos and len(cp_digitos) >= 2:
            cod_prov, nom_prov = inferir_provincia_por_cp(cp_digitos)
            if cod_prov:
                campos["provincia"] = {
                    "value": nom_prov,
                    "codigo_ine": cod_prov,
                    "match_score": 1.0,
                    "status": "review",
                    "_inferido_cp": True,
                }
    if "provincia" in campos and campos["provincia"].get("raw_text") and not campos["provincia"].get("value"):
        texto_prov = campos["provincia"].get("raw_text") or campos["provincia"].get("value", "")
        cod_prov, nom_prov, score = buscar_provincia_por_proximidad(texto_prov)
        if cod_prov and score >= 0.50:
            campos["provincia"] = {
                "value": nom_prov,
                "codigo_ine": cod_prov,
                "match_score": score,
                "status": "review",
            }

    # --- Paso 3: Matching de concello filtrado por provincia ---
    if "concello" in campos and campos["concello"].get("raw_text"):
        texto_concello = campos["concello"].get("raw_text") or campos["concello"].get("value", "")
        codigo_provincia = None
        if "provincia" in campos and campos["provincia"].get("codigo_ine"):
            codigo_provincia = campos["provincia"]["codigo_ine"]
        candidatos_concello = buscar_concello_filtrado(texto_concello, catalogo, codigo_provincia)
        if candidatos_concello:
            mejor = candidatos_concello[0]
            umbral = 0.75 if codigo_provincia else 0.80
            if mejor["score"] >= umbral:
                campos["concello"]["value"] = mejor["nome"]
                campos["concello"]["codigo_ine"] = mejor["codigo"]
                campos["concello"]["match_score"] = mejor["score"]
                if "provincia" not in campos or not campos["provincia"].get("value"):
                    cod_prov_derivada = mejor["codigo"][:2] if len(mejor["codigo"]) >= 2 else ""
                    nom_prov_derivada = mejor.get("provincia", "")
                    if cod_prov_derivada:
                        campos["provincia"] = {
                            "value": nom_prov_derivada,
                            "codigo_ine": cod_prov_derivada,
                            "match_score": 1.0,
                            "status": "review",
                            "_derivada_concello": True,
                        }

    # --- Paso 4: Matching de localidad filtrado por concello ---
    if "localidade" in campos and campos["localidade"].get("raw_text"):
        texto_loc = campos["localidade"].get("raw_text") or campos["localidade"].get("value", "")
        codigo_concello = campos.get("concello", {}).get("codigo_ine", "")
        if codigo_concello:
            candidatos_loc = buscar_localidade_filtrada(texto_loc, catalogo, codigo_concello)
            if candidatos_loc and candidatos_loc[0]["score"] >= 0.75:
                campos["localidade"]["value"] = candidatos_loc[0]["nome"]
                campos["localidade"]["codigo_ine"] = candidatos_loc[0]["codigo"]
                campos["localidade"]["match_score"] = candidatos_loc[0]["score"]

    # --- Paso 5: Matching de lugar filtrado por localidad ---
    if "lugar" in campos and campos["lugar"].get("raw_text"):
        texto_lugar = campos["lugar"].get("raw_text") or campos["lugar"].get("value", "")
        codigo_localidad = campos.get("localidade", {}).get("codigo_ine", "")
        if codigo_localidad:
            candidatos_lugar = buscar_lugar_filtrado(texto_lugar, catalogo, codigo_localidad)
            if candidatos_lugar and candidatos_lugar[0]["score"] >= 0.80:
                campos["lugar"]["value"] = candidatos_lugar[0]["nome"]
                campos["lugar"]["codigo_ine"] = candidatos_lugar[0]["codigo"]
                campos["lugar"]["match_score"] = candidatos_lugar[0]["score"]

    return campos


# ---------------------------------------------------------------------------
# OCR con Indra OCR (words=True)
# ---------------------------------------------------------------------------

def ejecutar_indra_ocr(pdf_path: Path, dpi: int = 200) -> list:
    """
    Ejecuta Indra OCR con words=True sobre un PDF y devuelve las detecciones
    de palabras con sus bboxes, en el mismo formato que usaba PaddleOCR-json.
    """
    converter = indra_ocr.load(
        threads=4,
        dpi=float(dpi),
        mode="ocr",
        image_ocr=True,
        words=True,
    )

    detecciones = []
    for page_index, page in converter.convert(str(pdf_path), max_pages=1):
        if not hasattr(page, "lines"):
            continue
        for line in page.lines:
            if not hasattr(line, "words"):
                continue
            for w in line.words:
                texto = w.text if hasattr(w, "text") else str(w)
                box = w.box if hasattr(w, "box") else []
                detecciones.append({
                    "raw_text": texto,
                    "bbox": box if isinstance(box, list) else [],
                    "confidence": 1.0,  # Indra no proporciona confianza por palabra
                })
    return detecciones


# ---------------------------------------------------------------------------
# Validación de formato
# ---------------------------------------------------------------------------

def es_valor_valido(campo, valor):
    if not valor:
        return False
    valor = valor.strip()
    if campo == "cp":
        # Aceptar CP si empieza por digitos y tiene al menos 5 caracteres
        digitos = re.sub(r"\D", "", valor)
        return len(digitos) >= 5
    if campo == "dni":
        # Aceptar DNI con formato aproximado: al menos 7 digitos + letra al final
        digitos = re.sub(r"\D", "", valor[:-1]) if valor else ""
        letra = valor[-1] if valor else ""
        return len(digitos) >= 7 and letra.isalpha()
    if campo == "correo":
        return "@" in valor
    if campo == "dataNacemento":
        # Aceptar fecha con formato aproximado: digitos y separadores
        digitos = re.sub(r"\D", "", valor)
        return len(digitos) == 8
    if campo in ("telefono", "telefonoMovil"):
        digitos = re.sub(r"\D", "", valor)
        return len(digitos) >= 9
    if campo in ("numero", "bloque", "andar", "porta"):
        # Aceptar cualquier valor con al menos un digito
        return bool(re.search(r"\d", valor))
    if campo == "provincia":
        # Rechazar valores que sean claramente un CP (5 digitos) o un codigo de concello
        digitos = re.sub(r"\D", "", valor)
        if len(digitos) == 5:
            return False
        return True
    if campo == "sexo":
        return valor.upper() in ("F", "M")
    if campo == "anoAcademico":
        digitos = re.sub(r"\D", "", valor)
        return len(digitos) >= 3
    return True


# ---------------------------------------------------------------------------
# Matching por palabras clave
# ---------------------------------------------------------------------------

def asignar_etiquetas_a_campos(detecciones: list) -> dict:
    validas = [d for d in detecciones if d["confidence"] >= 0.4]
    validas.sort(key=lambda d: (centro_bbox(d["bbox"])[1], centro_bbox(d["bbox"])[0]))

    usadas_etiqueta = set()
    usadas_valor = set()
    campos = {}

    def es_etiqueta(texto_norm):
        for etq, _, _ in ETIQUETAS:
            if similitud(etq, texto_norm) >= 0.75:
                return True
        if texto_norm in ETIQUETAS_FORMULARIO:
            return True
        FRAGMENTOS = {"nif", "nie", "dni", "cif", "cp", "email", "mail"}
        if len(texto_norm) <= 4 and texto_norm in FRAGMENTOS:
            return True
        return False

    # 1. Encontrar todas las etiquetas
    etiquetas_encontradas = []
    for idx, d in enumerate(validas):
        texto_norm = normalizar(d["raw_text"])
        mejor_etq = None
        mejor_score = 0.0
        for etq, campo, num_ap in ETIQUETAS:
            if campo is None:
                continue
            score = similitud(etq, texto_norm)
            if score > mejor_score and score >= 0.75:
                mejor_score = score
                mejor_etq = (etq, campo, num_ap)
        if mejor_etq is not None:
            etiquetas_encontradas.append((idx, d, mejor_etq, mejor_score))

    # 2. Procesar cada etiqueta
    for idx, d, (etq, campo, num_ap), score in etiquetas_encontradas:
        if idx in usadas_etiqueta:
            continue
        usadas_etiqueta.add(idx)

        if len(d["bbox"]) == 4 and all(isinstance(p, (int, float)) for p in d["bbox"]):
            # Formato Indra: [x0, y0, x1, y1]
            ancho_e = d["bbox"][2] - d["bbox"][0]
            altura_e = d["bbox"][3] - d["bbox"][1]
        elif len(d["bbox"]) == 4:
            # Formato PaddleOCR: [[x0,y0],[x1,y1],[x2,y2],[x3,y3]]
            xs = [p[0] for p in d["bbox"]]
            ys = [p[1] for p in d["bbox"]]
            ancho_e = max(xs) - min(xs)
            altura_e = max(ys) - min(ys)
        else:
            ancho_e = 100
            altura_e = 30

        x_e, y_e = centro_bbox(d["bbox"])

        # Caso especial: tipoVia
        if campo == "tipoVia":
            encontrado = False
            for j, v in enumerate(validas):
                if j == idx or j in usadas_valor or j in usadas_etiqueta:
                    continue
                texto_v_norm = normalizar(v["raw_text"])
                for tipo in TIPOS_VIA:
                    if similitud(normalizar(tipo), texto_v_norm) >= 0.80:
                        x_v, y_v = centro_bbox(v["bbox"])
                        dy = y_v - y_e
                        dx = abs(x_v - x_e)
                        if 0 < dy < 6 * altura_e and dx < ancho_e * 1.5:
                            usadas_valor.add(j)
                            clave = "tipoVia" if "tipoVia" not in campos else "tipoVia_2"
                            campos[clave] = {
                                "value": v["raw_text"],
                                "confidence": v["confidence"],
                                "bbox": v["bbox"],
                                "raw_text": v["raw_text"],
                                "status": "review",
                            }
                            encontrado = True
                            break
                if encontrado:
                    break
            continue

        # Caso normal: buscar valor debajo o a la derecha de la etiqueta
        mejor_valor = None
        mejor_dist = float("inf")
        mejor_idx_valor = None

        for j, v in enumerate(validas):
            if j == idx or j in usadas_valor or j in usadas_etiqueta:
                continue
            texto_v_norm = normalizar(v["raw_text"])
            if es_etiqueta(texto_v_norm):
                continue

            x_v, y_v = centro_bbox(v["bbox"])
            dy = y_v - y_e
            dx = abs(x_v - x_e)

            # Valor debajo de la etiqueta (tolerancia relajada: hasta 6*altura_e)
            if 0 < dy < 6 * altura_e and dx < ancho_e * 1.2:
                dist = dy
                if dist < mejor_dist:
                    mejor_dist = dist
                    mejor_valor = v
                    mejor_idx_valor = j
            # Valor en la misma linea a la derecha (dy aproximadamente 0, dx moderado)
            elif abs(dy) <= altura_e * 0.5 and ancho_e * 0.5 < dx < ancho_e * 3.0:
                dist = dx
                if dist < mejor_dist:
                    mejor_dist = dist
                    mejor_valor = v
                    mejor_idx_valor = j

        if mejor_valor is not None:
            valor = mejor_valor["raw_text"]
            if es_valor_valido(campo, valor):
                usadas_valor.add(mejor_idx_valor)
                clave = campo if campo not in campos else f"{campo}_2"
                campos[clave] = {
                    "value": valor or None,
                    "confidence": mejor_valor["confidence"],
                    "bbox": mejor_valor["bbox"],
                    "raw_text": valor,
                    "status": "review" if valor else "missing",
                }

    # Detectar sexo
    for d in validas:
        texto_norm = normalizar(d["raw_text"])
        if "feminino" in texto_norm or "femenino" in texto_norm:
            campos["sexo"] = {
                "value": "F",
                "confidence": d["confidence"],
                "bbox": d["bbox"],
                "raw_text": d["raw_text"],
                "status": "review",
            }
            break
        elif "masculino" in texto_norm:
            campos["sexo"] = {
                "value": "M",
                "confidence": d["confidence"],
                "bbox": d["bbox"],
                "raw_text": d["raw_text"],
                "status": "review",
            }
            break

    return campos


# ---------------------------------------------------------------------------
# NUEVA FUNCIÓN: calcular posiciones relativas respecto a la media de etiquetas
# ---------------------------------------------------------------------------

def calcular_posiciones_relativas(detecciones, etiquetas_encontradas):
    """
    Calcula la posición media de las etiquetas y añade x_rel, y_rel a cada detección.
    
    Las etiquetas están siempre mecanografiadas y en posiciones fijas relativas.
    Su media sirve como referencia para normalizar las posiciones de las detecciones.
    """
    if not etiquetas_encontradas:
        # Si no hay etiquetas, usar (0, 0) como referencia
        x_ref, y_ref = 0, 0
    else:
        xs = [centro_bbox(d["bbox"])[0] for (_, d, _, _) in etiquetas_encontradas]
        ys = [centro_bbox(d["bbox"])[1] for (_, d, _, _) in etiquetas_encontradas]
        x_ref = sum(xs) / len(xs)
        y_ref = sum(ys) / len(ys)
    
    # Añadir x_rel, y_rel a cada detección
    for d in detecciones:
        x, y = centro_bbox(d["bbox"])
        d["x_rel"] = x - x_ref
        d["y_rel"] = y - y_ref
    
    return x_ref, y_ref


# ---------------------------------------------------------------------------
# Funciones de modo de depuración
# ---------------------------------------------------------------------------

def render_pdf_page_to_image(pdf_path: Path, page_index: int = 0, dpi: int = 300) -> np.ndarray:
    """
    Renderiza una página del PDF a una imagen numpy (BGR, para cv2).
    Usa pypdfium2 al DPI indicado.
    """
    doc = pdfium.PdfDocument(str(pdf_path))
    try:
        page = doc[page_index]
        scale = dpi / 72.0
        bitmap = page.render(scale=scale, grayscale=False)
        arr = bitmap.to_numpy()
        if arr.ndim == 3 and arr.shape[2] == 4:
            arr = cv2.cvtColor(arr, cv2.COLOR_RGBA2BGR)
        elif arr.ndim == 3 and arr.shape[2] == 3:
            arr = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
        return np.ascontiguousarray(arr)
    finally:
        doc.close()


def dibujar_bbox(img: np.ndarray, bbox, color, grosor=2, texto=None, fuente_escala=0.5):
    """
    Dibuja un rectángulo (bbox) en la imagen. bbox puede ser [x0, y0, x1, y1]
    o [[x0,y0],[x1,y1],[x2,y2],[x3,y3]].
    """
    if not bbox or len(bbox) == 0:
        return None
    if len(bbox) == 4 and all(isinstance(p, (int, float)) for p in bbox):
        x0, y0, x1, y1 = int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])
    elif len(bbox) == 4:
        xs = [int(p[0]) for p in bbox]
        ys = [int(p[1]) for p in bbox]
        x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    else:
        return None

    x0 = max(0, min(x0, img.shape[1] - 1))
    y0 = max(0, min(y0, img.shape[0] - 1))
    x1 = max(0, min(x1, img.shape[1] - 1))
    y1 = max(0, min(y1, img.shape[0] - 1))

    cv2.rectangle(img, (x0, y0), (x1, y1), color, grosor)

    if texto is not None:
        cv2.putText(img, texto, (x0, max(y0 - 5, 15)),
                    cv2.FONT_HERSHEY_SIMPLEX, fuente_escala, color, 1, cv2.LINE_AA)

    return (x0, y0)


def generar_imagen_debug(imagen, detecciones, campos, etiquetas_encontradas):
    """
    Dibuja sobre una copia de la imagen:
    - Cajas de etiquetas detectadas en rojo.
    - Cajas de valores asignados en azul.
    Devuelve la imagen anotada.
    """
    img = imagen.copy()

    for idx, d, (etq, campo, num_ap), score in etiquetas_encontradas:
        dibujar_bbox(
            img,
            d["bbox"],
            (0, 0, 255),
            grosor=2,
            texto=f"ET:{etq[:20]}",
            fuente_escala=0.45,
        )

    for campo, datos in campos.items():
        bbox = datos.get("bbox")
        valor = datos.get("value") or ""
        dibujar_bbox(
            img,
            bbox,
            (255, 0, 0),
            grosor=2,
            texto=f"VA:{campo}={valor[:20]}",
            fuente_escala=0.45,
        )

    return img


def guardar_archivos_debug(pdf_path, imagen_pagina, imagen_bboxes, salida_json, output_dir=None):
    """
    Guarda los tres ficheros de depuración:
    - <nombre>_p1.png : imagen de la primera página.
    - <nombre>_bboxes.png : imagen con cajas de etiquetas y valores.
    - <nombre>_debug.json : JSON completo.
    Devuelve las rutas de los ficheros guardados.
    """
    if output_dir is None:
        output_dir = pdf_path.parent
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    nombre_base = pdf_path.stem

    ruta_p1 = output_dir / f"{nombre_base}_p1.png"
    ruta_bboxes = output_dir / f"{nombre_base}_bboxes.png"
    ruta_json = output_dir / f"{nombre_base}_debug.json"

    cv2.imwrite(str(ruta_p1), imagen_pagina)
    cv2.imwrite(str(ruta_bboxes), imagen_bboxes)

    with open(ruta_json, "w", encoding="utf-8") as f:
        json.dump(salida_json, f, ensure_ascii=False, indent=2)

    return {
        "p1_png": str(ruta_p1),
        "bboxes_png": str(ruta_bboxes),
        "debug_json": str(ruta_json),
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main(argv):
    parser = argparse.ArgumentParser(description="Pipeline OCR con matching por palabras clave y territorial.")
    parser.add_argument("pdf_path", help="Ruta al archivo PDF")
    parser.add_argument("dpi", nargs="?", type=int, default=300, help="DPI para rasterización (default: 300)")
    parser.add_argument("--debug", action="store_true", help="Activar modo de depuración: genera imágenes PNG y JSON de depuración")
    parser.add_argument("--output-dir", type=str, default=None, help="Carpeta de salida para ficheros de depuración (default: misma carpeta del PDF)")
    args = parser.parse_args(argv[1:])

    pdf_path = Path(args.pdf_path).resolve()
    dpi = args.dpi
    salida_dir = _HERE.parent / "recursos" / "salida"
    output_dir = Path(args.output_dir).resolve() if args.output_dir else None

    try:
        # Ejecutar Indra OCR con words=True directamente sobre el PDF
        detecciones = ejecutar_indra_ocr(pdf_path, dpi=dpi)
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2

    # Calcular posiciones relativas (para futura mejora del matching)
    validas = [d for d in detecciones if d["confidence"] >= 0.4]
    validas.sort(key=lambda d: (centro_bbox(d["bbox"])[1], centro_bbox(d["bbox"])[0]))
    etiquetas_encontradas = []
    for idx, d in enumerate(validas):
        texto_norm = normalizar(d["raw_text"])
        mejor_etq = None
        mejor_score = 0.0
        for etq, campo, num_ap in ETIQUETAS:
            if campo is None:
                continue
            score = similitud(etq, texto_norm)
            if score > mejor_score and score >= 0.75:
                mejor_score = score
                mejor_etq = (etq, campo, num_ap)
        if mejor_etq is not None:
            etiquetas_encontradas.append((idx, d, mejor_etq, mejor_score))
    x_ref, y_ref = calcular_posiciones_relativas(detecciones, etiquetas_encontradas)

    fields = asignar_etiquetas_a_campos(detecciones)
    fields = aplicar_matching_territorial_mejorado(fields, detecciones)

    for campo, datos in fields.items():
        if campo in CAMPO_A_ID:
            datos["form_id"] = CAMPO_A_ID[campo]

    matching = {}
    if "provincia" in fields:
        matching["provincia"] = {"codigo": fields["provincia"].get("codigo_ine", ""), "nome": fields["provincia"].get("value", "")}
    if "concello" in fields:
        matching["concello"] = {"codigo": fields["concello"].get("codigo_ine", ""), "nome": fields["concello"].get("value", "")}
    if "localidade" in fields:
        matching["localidade"] = {"codigo": fields["localidade"].get("codigo_ine", ""), "nome": fields["localidade"].get("value", "")}
    if "lugar" in fields:
        matching["lugar"] = {"codigo": fields["lugar"].get("codigo_ine", ""), "nome": fields["lugar"].get("value", "")}
    matching["match_confidence"] = 0.0
    matching["candidates"] = []

    salida_json = {
        "version": "1.0",
        "source_pdf": pdf_path.name,
        "pages": 1,
        "fields": fields,
        "matching": matching,
        "referencia": {
            "x_ref": x_ref,
            "y_ref": y_ref,
            "num_etiquetas": len(etiquetas_encontradas),
        },
    }

    print(json.dumps(salida_json, ensure_ascii=False, indent=2))

    # --- Modo de depuración ---
    if args.debug:
        try:
            imagen_pagina = render_pdf_page_to_image(pdf_path, page_index=0, dpi=dpi)
            imagen_bboxes = generar_imagen_debug(imagen_pagina, detecciones, fields, etiquetas_encontradas)
            rutas = guardar_archivos_debug(pdf_path, imagen_pagina, imagen_bboxes, salida_json, output_dir=output_dir)
            print(f"\n[DEBUG] Ficheros generados:", file=sys.stderr)
            print(f"  - Imagen primera página: {rutas['p1_png']}", file=sys.stderr)
            print(f"  - Imagen con bboxes:     {rutas['bboxes_png']}", file=sys.stderr)
            print(f"  - JSON completo:         {rutas['debug_json']}", file=sys.stderr)
        except Exception as e:
            print(f"[DEBUG] ERROR generando ficheros de depuración: {e}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))