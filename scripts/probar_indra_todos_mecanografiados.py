#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Prueba de Indra OCR sobre los 7 PDFs mecanografiados del baseline.

Para cada mecanografiado (001 a 007):
  1. Ejecuta Indra OCR sobre el PDF.
  2. Compara el resultado con su _esperado.json.
  3. Calcula la precisión (campos correctos / campos esperados con valor).

Guarda un JSON con los resultados en recursos/salida/indra_mecanografiados_resultados.json.

Uso:
    C:\autHovaes\python312-temp\python.exe scripts/probar_indra_todos_mecanografiados.py
"""
import json
import sys
import unicodedata
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_PROJECT = _HERE.parent
if str(_PROJECT / "libs_indra") not in sys.path:
    sys.path.insert(0, str(_PROJECT / "libs_indra"))

import indra_ocr  # noqa: E402

_MECANOGRAFIADOS_DIR = _PROJECT / "recursos" / "pdfs-exemplo" / "mecanografiados"
_SALIDA_DIR = _PROJECT / "recursos" / "salida"
_SALIDA_JSON = _SALIDA_DIR / "indra_mecanografiados_resultados.json"

CAMPOS_ESPERADOS = [
    "nome", "primeiroApelido", "segundoApelido", "dni",
    "tipoVia", "nomeVia", "numero", "bloque", "andar", "porta",
    "parroquia", "lugar", "cp", "provincia", "concello", "localidade",
    "telefono", "telefonoMovil", "correo", "dataNacemento", "sexo",
    "tituloEstranxeiro", "paisTitulo", "nomeCentro", "anoAcademico",
    "examesOficiales",
]


def normalizar(texto: str) -> str:
    if not texto:
        return ""
    texto = texto.lower()
    texto = "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    )
    texto = " ".join(texto.split())
    return texto


def convertir_pdf_a_texto(pdf_path: Path, dpi: int = 200, max_pages: int = 1):
    """Convierte un PDF a texto con Indra OCR y devuelve el texto concatenado."""
    converter = indra_ocr.load(
        threads=4,
        dpi=float(dpi),
        mode="ocr",
        image_ocr=True,
        words=False,
    )
    textos = []
    for page_index, page in converter.convert(str(pdf_path), max_pages=max_pages):
        if page.text:
            textos.append(page.text)
    return "\n".join(textos)


def comparar_campo(valor_esperado, texto_ocr_norm):
    """
    Compara un valor esperado contra el texto OCR normalizado.
    Devuelve: ('correcto', valor) | ('incorrecto', valor) | ('vacio', None) | ('null_ok', None)
    """
    if valor_esperado is None:
        return ("null_ok", None)

    valor_norm = normalizar(valor_esperado)
    if not valor_norm:
        return ("null_ok", None)

    if valor_norm in texto_ocr_norm:
        return ("correcto", valor_esperado)
    else:
        return ("incorrecto", valor_esperado)


def evaluar_pdf(pdf_path: Path, dpi: int = 200):
    """Evalúa un PDF mecanografiado contra su _esperado.json."""
    esperado_path = pdf_path.parent / f"{pdf_path.stem}_esperado.json"

    if not esperado_path.is_file():
        return {
            "pdf": pdf_path.name,
            "error": f"No existe _esperado.json: {esperado_path}",
            "fields": {},
            "resumen": {},
        }

    with open(esperado_path, "r", encoding="utf-8") as f:
        esperado = json.load(f)

    campos_esperados = esperado.get("fields", {})
    texto_ocr = convertir_pdf_a_texto(pdf_path, dpi=dpi)
    texto_ocr_norm = normalizar(texto_ocr)

    resultados_campos = {}
    correctos = 0
    incorrectos = 0
    vacios = 0
    null_ok = 0
    total_con_valor = 0

    for campo in CAMPOS_ESPERADOS:
        datos = campos_esperados.get(campo, {})
        valor_esperado = datos.get("value")

        estado, valor = comparar_campo(valor_esperado, texto_ocr_norm)

        resultados_campos[campo] = {
            "esperado": valor_esperado,
            "estado": estado,
            "valor_ocr": valor,
        }

        if estado == "correcto":
            correctos += 1
        elif estado == "incorrecto":
            incorrectos += 1
        elif estado == "vacio":
            vacios += 1
        elif estado == "null_ok":
            null_ok += 1

        if valor_esperado is not None:
            total_con_valor += 1

    precision = (correctos / total_con_valor * 100) if total_con_valor > 0 else 0.0

    return {
        "pdf": pdf_path.name,
        "esperado_pdf": esperado_path.name,
        "texto_ocr_longitud": len(texto_ocr),
        "fields": resultados_campos,
        "resumen": {
            "total_campos": len(CAMPOS_ESPERADOS),
            "campos_con_valor_esperado": total_con_valor,
            "correctos": correctos,
            "incorrectos": incorrectos,
            "vacios": vacios,
            "null_correctamente_no_detectados": null_ok,
            "precision_porcentaje": round(precision, 2),
        },
    }


def main():
    _SALIDA_DIR.mkdir(parents=True, exist_ok=True)

    pdfs = sorted(_MECANOGRAFIADOS_DIR.glob("mecanografiado-00*.pdf"))
    if not pdfs:
        print(f"No se encontraron PDFs mecanografiados en {_MECANOGRAFIADOS_DIR}", file=sys.stderr)
        return 1

    todos_resultados = []
    total_correctos = 0
    total_incorrectos = 0
    total_vacios = 0
    total_null_ok = 0
    total_con_valor = 0

    for pdf_path in pdfs:
        print(f"\n{'='*70}")
        print(f"Procesando: {pdf_path.name}")
        print(f"{'='*70}")

        resultado = evaluar_pdf(pdf_path)
        todos_resultados.append(resultado)

        if "error" in resultado:
            print(f"ERROR: {resultado['error']}")
            continue

        res = resultado["resumen"]
        print(f"  Campos con valor esperado: {res['campos_con_valor_esperado']}")
        print(f"  Correctos: {res['correctos']}")
        print(f"  Incorrectos: {res['incorrectos']}")
        print(f"  Vacios: {res['vacios']}")
        print(f"  Null correctamente no detectados: {res['null_correctamente_no_detectados']}")
        print(f"  Precision: {res['precision_porcentaje']}%")

        for campo, datos in resultado["fields"].items():
            if datos["estado"] == "incorrecto":
                print(f"    [INCORRECTO] {campo}: esperado={datos['esperado']!r}")
            elif datos["estado"] == "vacio":
                print(f"    [VACIO] {campo}: esperado={datos['esperado']!r}")

        total_correctos += res["correctos"]
        total_incorrectos += res["incorrectos"]
        total_vacios += res["vacios"]
        total_null_ok += res["null_correctamente_no_detectados"]
        total_con_valor += res["campos_con_valor_esperado"]

    precision_global = (total_correctos / total_con_valor * 100) if total_con_valor > 0 else 0.0

    salida = {
        "version": "1.0",
        "motor": "indra-ocr 1.3.1",
        "configuracion": {
            "threads": 4,
            "dpi": 200,
            "mode": "ocr",
            "image_ocr": True,
            "words": False,
        },
        "total_pdfs": len(pdfs),
        "resumen_global": {
            "total_campos_con_valor_esperado": total_con_valor,
            "correctos": total_correctos,
            "incorrectos": total_incorrectos,
            "vacios": total_vacios,
            "null_correctamente_no_detectados": total_null_ok,
            "precision_porcentaje": round(precision_global, 2),
        },
        "resultados_por_pdf": todos_resultados,
    }

    with open(_SALIDA_JSON, "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=2)

    print(f"\n{'='*70}")
    print("RESUMEN GLOBAL")
    print(f"{'='*70}")
    print(f"PDFs procesados: {len(pdfs)}")
    print(f"Total campos con valor esperado: {total_con_valor}")
    print(f"Correctos: {total_correctos}")
    print(f"Incorrectos: {total_incorrectos}")
    print(f"Vacios: {total_vacios}")
    print(f"Null correctamente no detectados: {total_null_ok}")
    print(f"Precision global: {precision_global:.2f}%")
    print(f"\nResultado guardado en: {_SALIDA_JSON}")

    return 0


if __name__ == "__main__":
    sys.exit(main())