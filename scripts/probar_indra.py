#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Prueba de Indra OCR sobre el PDF mecanografiado-001.

Carga indra-ocr, convierte la primera pagina del PDF a texto/markdown y
muestra el resultado para compararlo con _esperado.json y con PaddleOCR-json.

Uso:
    C:\autHovaes\python312-temp\python.exe scripts/probar_indra.py [ruta_pdf] [dpi]
"""
import json
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_PROJECT = _HERE.parent
if str(_PROJECT / "libs_indra") not in sys.path:
    sys.path.insert(0, str(_PROJECT / "libs_indra"))

import indra_ocr  # noqa: E402


def convertir_pdf_a_markdown(pdf_path: Path, dpi: int = 200, max_pages: int = 1):
    """Convierte un PDF a texto/markdown con Indra OCR y devuelve el resultado."""
    converter = indra_ocr.load(
        threads=4,
        dpi=float(dpi),
        mode="ocr",
        image_ocr=True,
        words=False,
    )
    resultados = []
    for page_index, page in converter.convert(str(pdf_path), max_pages=max_pages):
        resultados.append({
            "page_index": page_index,
            "source": page.source,
            "rotation": page.rotation,
            "skew": page.skew,
            "vertical": page.vertical,
            "text": page.text,
            "markdown": page.markdown,
            "note": page.note,
        })
    return resultados


def main(argv):
    if len(argv) < 2:
        pdf_path = _PROJECT / "recursos" / "pdfs-exemplo" / "mecanografiados" / "mecanografiado-001.pdf"
        dpi = 200
    else:
        pdf_path = Path(argv[1]).resolve()
        dpi = int(argv[2]) if len(argv) >= 3 else 200

    if not pdf_path.is_file():
        print(f"ERROR: No existe el PDF: {pdf_path}", file=sys.stderr)
        return 2

    print(f"PDF: {pdf_path}")
    print(f"DPI: {dpi}")
    print("=" * 70)

    try:
        paginas = convertir_pdf_a_markdown(pdf_path, dpi=dpi)
    except Exception as e:
        print(f"ERROR: Indra OCR fallo: {e}", file=sys.stderr)
        return 3

    for pag in paginas:
        print(f"\n--- Pagina {pag['page_index']} (fuente: {pag['source']}) ---")
        if pag["note"]:
            print(f"Nota: {pag['note']}")
        print(f"Rotacion: {pag['rotation']}, Sesgo: {pag['skew']}, Vertical: {pag['vertical']}")
        print("\n=== TEXTO ===")
        print(pag["text"] or "(vacio)")
        print("\n=== MARKDOWN ===")
        print(pag["markdown"] or "(vacio)")

    # Cargar _esperado.json si existe, para comparar
    esperado_path = pdf_path.parent / f"{pdf_path.stem}_esperado.json"
    if esperado_path.is_file():
        print("\n" + "=" * 70)
        print("COMPARACION CON _esperado.json")
        print("=" * 70)
        with open(esperado_path, "r", encoding="utf-8") as f:
            esperado = json.load(f)
        campos_esperados = esperado.get("fields", {})
        texto_ocr = "\n".join(p["text"] or "" for p in paginas)
        print(f"\nCampos esperados: {len(campos_esperados)}")
        for campo, datos in campos_esperados.items():
            valor_esperado = datos.get("value")
            encontrado = "SI" if valor_esperado and valor_esperado.strip() in texto_ocr else "NO"
            print(f"  {campo}: esperado={valor_esperado!r} -> {'encontrado en OCR' if encontrado == 'SI' else 'NO encontrado'}")

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))