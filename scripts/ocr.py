#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Pipeline OCR con matching por palabras clave y matching territorial.

Fase actual: PDF -> imagen -> OCR -> matching por etiquetas -> matching territorial -> JSON.

Uso:
    python scripts/ocr.py <ruta_al_pdf> [dpi]

Salida:
    - Imprime por stdout un JSON con el contrato de DATA_MODEL.md.
    - Guarda la imagen en recursos/salida/<nombre_pdf>_p1.png
"""

import json
import math
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_LIBS = _HERE.parent / "recursos" / "libs"
if str(_LIBS) not in sys.path:
    sys.path.insert(0, str(_LIBS))

import pypdfium2 as pdfium

_PADDLE_OCR_JSON = _HERE.parent / "recursos" / "paddleocr-json" / "PaddleOCR-json.exe"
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
    if not bbox or len(bbox) != 4:
        return (0, 0)
    xs = [p[0] for p in bbox]
    ys = [p[1] for p in bbox]
    return (sum(xs) / 4, sum(ys) / 4)


# ---------------------------------------------------------------------------
# Etiquetas conocidas
# ---------------------------------------------------------------------------

ETIQUETAS = [
    ("nome", "nome", 1),
    ("nombre", "nome", 1),
    ("primeiro apelido", "primeiroApelido", 2),
    ("primer apellido", "primeiroApelido", 2),
    ("segundo apelido", "segundoApelido", 2),
    ("segundo apellido", "segundoApelido", 2),
    ("nif pasaporte", "dni", 1),
    ("nif", "dni", 1),
    ("dni", "dni", 1),
    ("tipo de via", "tipoVia", 2),
    ("nome da via", "nomeVia", 2),
    ("nombre de la via", "nomeVia", 2),
    ("numero", "numero", 2),
    ("bloque", "bloque", 2),
    ("andar", "andar", 2),
    ("piso", "andar", 2),
    ("porta", "porta", 2),
    ("puerta", "porta", 2),
    ("parroquia", "parroquia", 2),
    ("lugar", "lugar", 2),
    ("cp", "cp", 2),
    ("codigo postal", "cp", 2),
    ("provincia", "provincia", 2),
    ("concello", "concello", 2),
    ("ayuntamiento", "concello", 2),
    ("localidade", "localidade", 2),
    ("localidad", "localidade", 2),
    ("telefono", "telefono", 1),
    ("telefono mobil", "telefonoMovil", 2),
    ("telefono movil", "telefonoMovil", 2),
    ("correo electronico", "correo", 2),
    ("data de nacemento", "dataNacemento", 1),
    ("fecha de nacimiento", "dataNacemento", 1),
    ("sexo", "sexo", 1),
    ("xenero", "sexo", 1),
    ("genero", "sexo", 1),
    ("feminino", None, 0),
    ("femenino", None, 0),
    ("masculino", None, 0),
    ("nome razon social", "nomeRepresentante", 1),
    ("nombre razon social", "nomeRepresentante", 1),
    ("nome do titulo e ou estudos no sistema educativo estranxeiro", "tituloEstranxeiro", 1),
    ("nombre del titulo y o estudios en el sistema educativo extranjero", "tituloEstranxeiro", 1),
    ("pais", "paisTitulo", 2),
    ("nome do centro", "nomeCentro", 1),
    ("nombre del centro", "nomeCentro", 1),
    ("ano academico", "anoAcademico", 1),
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
# Extracción PDF -> imagen
# ---------------------------------------------------------------------------

def extraer_primera_pagina_como_imagen(pdf_path: Path, salida_dir: Path, dpi: int = 300) -> Path:
    if not pdf_path.is_file():
        raise FileNotFoundError(f"No existe el PDF: {pdf_path}")

    salida_dir.mkdir(parents=True, exist_ok=True)
    salida_img = salida_dir / f"{pdf_path.stem}_p1.png"

    pdf = pdfium.PdfDocument(str(pdf_path))
    try:
        if len(pdf) < 1:
            raise ValueError(f"El PDF no tiene páginas: {pdf_path}")
        page = pdf[0]
        scale = dpi / 72.0
        bitmap = page.render(scale=scale)
        pil_image = bitmap.to_pil()
        pil_image.save(str(salida_img), format="PNG")
    finally:
        pdf.close()

    return salida_img


# ---------------------------------------------------------------------------
# OCR con PaddleOCR-json
# ---------------------------------------------------------------------------

def ejecutar_paddleocr_json(imagen_path: Path) -> list:
    if not _PADDLE_OCR_JSON.is_file():
        raise FileNotFoundError(f"No existe PaddleOCR-json: {_PADDLE_OCR_JSON}")

    resultado = subprocess.run(
        [str(_PADDLE_OCR_JSON), f'-image_path={imagen_path}'],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(_PADDLE_OCR_JSON.parent),
        timeout=300,
    )

    if resultado.returncode != 0:
        raise RuntimeError(
            f"PaddleOCR-json falló (código {resultado.returncode}): "
            f"{resultado.stderr.strip()}"
        )

    salida = resultado.stdout.strip()
    if not salida:
        return []

    try:
        datos = json.loads(salida)
    except json.JSONDecodeError:
        inicio = salida.find("{")
        fin = salida.rfind("}")
        if inicio != -1 and fin != -1 and fin > inicio:
            datos = json.loads(salida[inicio : fin + 1])
        else:
            raise

    if isinstance(datos, dict):
        if datos.get("code") != 100:
            raise RuntimeError(
                f"PaddleOCR-json devolvió código {datos.get('code')}: "
                f"{datos.get('msg', 'sin mensaje')}"
            )
        datos = datos.get("data", [])
    elif not isinstance(datos, list):
        datos = []

    detecciones = []
    for item in datos:
        if not isinstance(item, dict):
            continue
        texto = item.get("text", "")
        box = item.get("box", [])
        score = item.get("score", 0.0)
        detecciones.append({
            "raw_text": texto,
            "bbox": box if isinstance(box, list) else [],
            "confidence": float(score) if score else 0.0,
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
        return bool(re.fullmatch(r"\d{5}", valor))
    if campo == "dni":
        return bool(re.fullmatch(r"\d{8}[A-Za-z]|[XYZxyz]\d{7}[A-Za-z]", valor))
    if campo == "correo":
        return "@" in valor
    if campo == "dataNacemento":
        return bool(re.fullmatch(r"\d{2}/\d{2}/\d{4}", valor))
    if campo in ("telefono", "telefonoMovil"):
        return bool(re.fullmatch(r"\d{9}", valor.replace(" ", "")))
    if campo in ("numero", "bloque", "andar", "porta"):
        return bool(re.fullmatch(r"\d{1,4}[A-Za-zº]?", valor))
    if campo == "sexo":
        return valor in ("F", "M")
    if campo == "anoAcademico":
        return bool(re.fullmatch(r"\d{3,4}", valor))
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

        if len(d["bbox"]) == 4:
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

        # Caso normal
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

            if 0 < dy < 3 * altura_e and dx < ancho_e * 0.8:
                dist = dy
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
# Main
# ---------------------------------------------------------------------------

def main(argv):
    if len(argv) not in (2, 3):
        print("Uso: python scripts/ocr.py <ruta_al_pdf> [dpi]", file=sys.stderr)
        return 1

    pdf_path = Path(argv[1]).resolve()
    dpi = int(argv[2]) if len(argv) == 3 else 300
    salida_dir = _HERE.parent / "recursos" / "salida"

    try:
        img_path = extraer_primera_pagina_como_imagen(pdf_path, salida_dir, dpi)
        detecciones = ejecutar_paddleocr_json(img_path)
    except Exception as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 2

    # Calcular posiciones relativas (para futura mejora del matching)
    # Necesitamos las etiquetas encontradas. Las calculamos aquí de nuevo (o podríamos
    # pasarlas desde asignar_etiquetas_a_campos, pero por simplicidad las recalculamos).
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
    fields = aplicar_matching_territorial(fields, detecciones)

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
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))