#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Prueba de Indra OCR con words=True sobre un mecanografiado y un manuscrito.

Objetivo: verificar si words=True (bboxes por palabra) permite:
  1. Reconstruir campos que antes fallaban (p. ej. dni partido en "12345678" + "Z").
  2. Habilitar matching por etiquetas usando bboxes por palabra.
  3. Reducir errores sistematicos.

Compara el resultado con y sin words=True.

Uso:
    C:\autHovaes\python312-temp\python.exe scripts/probar_indra_words.py
"""
import json
import re
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_PROJECT = _HERE.parent
if str(_PROJECT / "libs_indra") not in sys.path:
    sys.path.insert(0, str(_PROJECT / "libs_indra"))

import indra_ocr  # noqa: E402

_MECANOGRAFIADO = _PROJECT / "recursos" / "pdfs-exemplo" / "mecanografiados" / "mecanografiado-001.pdf"
_MANUSCRITO = _PROJECT / "recursos" / "pdfs-exemplo" / "manuscritos" / "manuscrito-001.pdf"
_SALIDA_DIR = _PROJECT / "recursos" / "salida"


def convertir_con_words(pdf_path: Path, dpi: int = 200, max_pages: int = 1):
    converter = indra_ocr.load(
        threads=4,
        dpi=float(dpi),
        mode="ocr",
        image_ocr=True,
        words=True,
    )
    resultado = {"pdf": pdf_path.name, "pages": []}
    for page_index, page in converter.convert(str(pdf_path), max_pages=max_pages):
        page_data = {
            "page_index": page_index,
            "source": page.source,
            "text": page.text,
            "lines": [],
        }
        if hasattr(page, "lines"):
            for line in page.lines:
                line_data = {"text": line.text, "words": []}
                if hasattr(line, "words"):
                    for w in line.words:
                        line_data["words"].append({
                            "text": w.text,
                            "box": w.box,
                        })
                page_data["lines"].append(line_data)
        resultado["pages"].append(page_data)
    return resultado


def convertir_sin_words(pdf_path: Path, dpi: int = 200, max_pages: int = 1):
    converter = indra_ocr.load(
        threads=4,
        dpi=float(dpi),
        mode="ocr",
        image_ocr=True,
        words=False,
    )
    resultado = {"pdf": pdf_path.name, "pages": []}
    for page_index, page in converter.convert(str(pdf_path), max_pages=max_pages):
        page_data = {
            "page_index": page_index,
            "source": page.source,
            "text": page.text,
        }
        resultado["pages"].append(page_data)
    return resultado


def extraer_campo_dni_con_words(pagina_datos):
    lineas = pagina_datos.get("lines", [])
    for linea in lineas:
        palabras = linea.get("words", [])
        digitos = []
        letra_final = None
        for w in palabras:
            texto = w["text"].strip()
            if texto.isdigit() and len(texto) >= 8:
                digitos.append(texto)
            elif len(texto) == 1 and texto.isalpha():
                letra_final = texto
        if digitos and letra_final:
            return {
                "linea_texto": linea["text"],
                "palabras": [(w["text"], w["box"]) for w in palabras],
                "dni_reconstruido": digitos[0] + letra_final,
            }
    return None


def main():
    _SALIDA_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("PRUEBA DE Indra OCR CON words=True")
    print("=" * 70)

    resultados = {}

    for pdf_path, tipo in [(_MECANOGRAFIADO, "mecanografiado"), (_MANUSCRITO, "manuscrito")]:
        print(f"\n{'='*70}")
        print(f"Procesando: {pdf_path.name} ({tipo})")
        print(f"{'='*70}")

        print("\n--- Con words=True ---")
        res_words = convertir_con_words(pdf_path)
        pagina = res_words["pages"][0]
        print(f"Pagina: {pagina['page_index']}, source: {pagina['source']}")
        print(f"Numero de lineas: {len(pagina['lines'])}")
        total_palabras = sum(len(l.get("words", [])) for l in pagina["lines"])
        print(f"Total palabras detectadas: {total_palabras}")

        print("\nPrimeras 20 palabras con bboxes:")
        cont = 0
        for linea in pagina["lines"]:
            for w in linea.get("words", []):
                print(f"  texto={w['text']!r:20s} box={[round(v,1) for v in w['box']]}")
                cont += 1
                if cont >= 20:
                    break
            if cont >= 20:
                break

        dni_info = extraer_campo_dni_con_words(pagina)
        if dni_info:
            print(f"\nDNI reconstruido con words=True: {dni_info['dni_reconstruido']}")
            print(f"  Linea: {dni_info['linea_texto']}")
        else:
            print("\nNo se pudo reconstruir DNI con words=True en esta pagina.")

        print("\n--- Sin words=True (texto plano) ---")
        res_sin_words = convertir_sin_words(pdf_path)
        texto_plano = res_sin_words["pages"][0]["text"]
        print(f"Longitud texto plano: {len(texto_plano)} caracteres")
        match_dni = re.search(r'\d{8}[A-Za-z]', texto_plano)
        if match_dni:
            print(f"DNI encontrado en texto plano: {match_dni.group()}")
        else:
            print("DNI NO encontrado en texto plano (texto plano).")

        resultados[f"{tipo}_{pdf_path.stem}"] = {
            "con_words": res_words,
            "sin_words": res_sin_words,
            "dni_reconstruido": dni_info["dni_reconstruido"] if dni_info else None,
        }

    salida_json = _SALIDA_DIR / "indra_words_resultados.json"
    salida_ligera = {}
    for clave, valor in resultados.items():
        salida_ligera[clave] = {
            "dni_reconstruido_con_words": valor["dni_reconstruido"],
            "texto_plano_longitud": len(valor["sin_words"]["pages"][0]["text"]),
            "texto_con_words_longitud": len(valor["con_words"]["pages"][0]["text"]),
            "num_lineas": len(valor["con_words"]["pages"][0]["lines"]),
            "num_palabras": sum(len(l.get("words", [])) for l in valor["con_words"]["pages"][0]["lines"]),
        }

    with open(salida_json, "w", encoding="utf-8") as f:
        json.dump(salida_ligera, f, ensure_ascii=False, indent=2)

    print(f"\n{'='*70}")
    print("RESUMEN COMPARATIVO")
    print(f"{'='*70}")
    for clave, valor in salida_ligera.items():
        print(f"\n{clave}:")
        print(f"  DNI reconstruido con words=True: {valor['dni_reconstruido_con_words']}")
        print(f"  Lineas: {valor['num_lineas']}, Palabras: {valor['num_palabras']}")
        print(f"  Texto plano longitud: {valor['texto_plano_longitud']}")
        print(f"  Texto con words longitud: {valor['texto_con_words_longitud']}")

    print(f"\nResultado guardado en: {salida_json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())