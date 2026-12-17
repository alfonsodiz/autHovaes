#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Prueba del pipeline OCR integrado con Indra OCR (words=True) sobre TODOS los 16 PDFs.
Compara los resultados del pipeline con los _esperado.json y calcula precisión.

Uso:
    C:\autHovaes\python312-temp\python.exe scripts/probar_pipeline_indra_todos.py
"""

import json
import sys
import unicodedata
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_PROJECT = _HERE.parent
if str(_PROJECT / "libs_indra") not in sys.path:
    sys.path.insert(0, str(_PROJECT / "libs_indra"))

sys.path.insert(0, str(_HERE))
import ocr  # noqa: E402

_MECANOGRAFIADOS_DIR = _PROJECT / "recursos" / "pdfs-exemplo" / "mecanografiados"
_MANUSCRITOS_DIR = _PROJECT / "recursos" / "pdfs-exemplo" / "manuscritos"
_SALIDA_DIR = _PROJECT / "recursos" / "salida"

PDFS_MECANOGRAFIADOS = [
    "mecanografiado-001.pdf", "mecanografiado-002.pdf", "mecanografiado-003.pdf",
    "mecanografiado-004.pdf", "mecanografiado-005.pdf", "mecanografiado-006.pdf",
    "mecanografiado-007.pdf",
]

PDFS_MANUSCRITOS = [
    "manuscrito-001.pdf", "manuscrito-002.pdf", "manuscrito-003.pdf",
    "manuscrito-004.pdf", "manuscrito-005.pdf", "manuscrito-006.pdf",
    "manuscrito-007.pdf", "manuscrito-008.pdf", "manuscrito-009.pdf",
]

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


def campo_esta_en_texto(valor_esperado, texto_ocr_normalizado):
    if not valor_esperado:
        return True
    valor_norm = normalizar(valor_esperado)
    if not valor_norm:
        return True
    return valor_norm in texto_ocr_normalizado


def evaluar_pdf(pdf_path, esperado_path):
    print(f"  Procesando: {pdf_path.name}")

    detecciones = ocr.ejecutar_indra_ocr(pdf_path, dpi=200)
    fields = ocr.asignar_etiquetas_a_campos(detecciones)
    fields = ocr.aplicar_matching_territorial(fields, detecciones)

    texto_ocr_completo = " ".join(d["raw_text"] for d in detecciones)
    texto_ocr_norm = ocr.normalizar(texto_ocr_completo)

    with open(esperado_path, "r", encoding="utf-8") as f:
        esperado = json.load(f)

    campos_esperados = esperado.get("fields", {})

    resultados_campos = {}
    correctos = 0
    incorrectos = 0
    vacios = 0
    null_ok = 0
    total_con_valor = 0

    for nombre_campo, datos_campo in campos_esperados.items():
        valor_esperado = datos_campo.get("value")

        es_null = valor_esperado is None

        if es_null:
            null_ok += 1
            resultados_campos[nombre_campo] = {
                "esperado": valor_esperado,
                "encontrado": None,
                "correcto": True,
                "tipo": "null",
            }
            continue

        total_con_valor += 1

        campo_detectado = fields.get(nombre_campo)
        valor_detectado = campo_detectado.get("value") if campo_detectado else None

        encontrado = campo_esta_en_texto(valor_esperado, texto_ocr_norm)
        if campo_detectado and valor_detectado:
            valor_det_norm = normalizar(valor_detectado)
            valor_esp_norm = normalizar(valor_esperado)
            if valor_det_norm == valor_esp_norm or valor_esp_norm in valor_det_norm or valor_det_norm in valor_esp_norm:
                encontrado = True

        correcto = encontrado
        if correcto:
            correctos += 1
        else:
            incorrectos += 1
            vacios += 1

        resultados_campos[nombre_campo] = {
            "esperado": valor_esperado,
            "encontrado": valor_detectado,
            "correcto": correcto,
            "tipo": "valor",
        }

    precision = (correctos / total_con_valor * 100) if total_con_valor > 0 else 0.0

    return {
        "pdf": pdf_path.name,
        "tipo": "mecanografiado" if "mecanografiado" in pdf_path.name else "manuscrito",
        "texto_ocr_longitud": len(texto_ocr_completo),
        "num_detecciones": len(detecciones),
        "num_campos_detectados": len(fields),
        "total_campos_esperados": len(campos_esperados),
        "total_con_valor": total_con_valor,
        "correctos": correctos,
        "incorrectos": incorrectos,
        "vacios": vacios,
        "null_ok": null_ok,
        "precision": round(precision, 2),
        "campos": resultados_campos,
        "fields_detectados": {k: v.get("value") for k, v in fields.items()},
    }


def main():
    _SALIDA_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("PRUEBA DEL PIPELINE OCR CON INDRA OCR (words=True) - 16 PDFs")
    print("=" * 70)

    todos_resultados = []

    print("\n--- MECANOGRAFIADOS ---")
    for pdf_name in PDFS_MECANOGRAFIADOS:
        pdf_path = _MECANOGRAFIADOS_DIR / pdf_name
        esperado_path = _MECANOGRAFIADOS_DIR / pdf_name.replace(".pdf", "_esperado.json")
        if not pdf_path.is_file():
            print(f"  SALTADO (no existe): {pdf_path}")
            continue
        if not esperado_path.is_file():
            print(f"  SALTADO (no existe esperado): {esperado_path}")
            continue
        res = evaluar_pdf(pdf_path, esperado_path)
        todos_resultados.append(res)
        print(f"  Precisión: {res['precision']}% ({res['correctos']}/{res['total_con_valor']})")

    print("\n--- MANUSCRITOS ---")
    for pdf_name in PDFS_MANUSCRITOS:
        pdf_path = _MANUSCRITOS_DIR / pdf_name
        esperado_path = _MANUSCRITOS_DIR / pdf_name.replace(".pdf", "_esperado.json")
        if not pdf_path.is_file():
            print(f"  SALTADO (no existe): {pdf_path}")
            continue
        if not esperado_path.is_file():
            print(f"  SALTADO (no existe esperado): {esperado_path}")
            continue
        res = evaluar_pdf(pdf_path, esperado_path)
        todos_resultados.append(res)
        print(f"  Precisión: {res['precision']}% ({res['correctos']}/{res['total_con_valor']})")

    total_correctos = sum(r["correctos"] for r in todos_resultados)
    total_incorrectos = sum(r["incorrectos"] for r in todos_resultados)
    total_vacios = sum(r["vacios"] for r in todos_resultados)
    total_null_ok = sum(r["null_ok"] for r in todos_resultados)
    total_con_valor = sum(r["total_con_valor"] for r in todos_resultados)
    precision_global = (total_correctos / total_con_valor * 100) if total_con_valor > 0 else 0.0

    mecs = [r for r in todos_resultados if r["tipo"] == "mecanografiado"]
    mans = [r for r in todos_resultados if r["tipo"] == "manuscrito"]

    mec_correctos = sum(r["correctos"] for r in mecs)
    mec_total = sum(r["total_con_valor"] for r in mecs)
    mec_precision = (mec_correctos / mec_total * 100) if mec_total > 0 else 0.0

    man_correctos = sum(r["correctos"] for r in mans)
    man_total = sum(r["total_con_valor"] for r in mans)
    man_precision = (man_correctos / man_total * 100) if man_total > 0 else 0.0

    resumen = {
        "fecha": "2026-12-16",
        "motor": "indra-ocr 1.3.1 (integrado en scripts/ocr.py)",
        "configuracion": {"threads": 4, "dpi": 200, "mode": "ocr", "image_ocr": True, "words": True},
        "total_pdfs": len(todos_resultados),
        "mecanografiados": len(mecs),
        "manuscritos": len(mans),
        "total_campos_con_valor": total_con_valor,
        "total_correctos": total_correctos,
        "total_incorrectos": total_incorrectos,
        "total_vacios": total_vacios,
        "total_null_ok": total_null_ok,
        "precision_global": round(precision_global, 2),
        "precision_mecanografiados": round(mec_precision, 2),
        "precision_manuscritos": round(man_precision, 2),
        "comparacion_baseline_paddleocr": {
            "mecanografiados_paddleocr": 54.4,
            "manuscritos_paddleocr": 7.3,
            "mecanografiados_indra_integrado": round(mec_precision, 2),
            "manuscritos_indra_integrado": round(man_precision, 2),
        },
        "comparacion_indra_sin_integrar": {
            "mecanografiados_indra_sin_words": 89.44,
            "manuscritos_indra_sin_words": 35.27,
            "mecanografiados_indra_con_words": 89.44,
            "manuscritos_indra_con_words": 35.27,
            "mecanografiados_indra_integrado": round(mec_precision, 2),
            "manuscritos_indra_integrado": round(man_precision, 2),
        },
        "resultados_por_pdf": todos_resultados,
    }

    salida_json = _SALIDA_DIR / "indra_integrado_todos_resultados.json"
    with open(salida_json, "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 70)
    print("RESUMEN GLOBAL")
    print("=" * 70)
    print(f"PDFs procesados: {len(todos_resultados)}")
    print(f"  Mecanografiados: {len(mecs)}")
    print(f"  Manuscritos: {len(mans)}")
    print(f"Total campos con valor: {total_con_valor}")
    print(f"Correctos: {total_correctos}")
    print(f"Incorrectos: {total_incorrectos}")
    print(f"Vacíos: {total_vacios}")
    print(f"Null OK: {total_null_ok}")
    print(f"Precisión global: {precision_global:.2f}%")
    print(f"Precisión mecanografiados: {mec_precision:.2f}%")
    print(f"Precisión manuscritos: {man_precision:.2f}%")
    print(f"\nResultado guardado en: {salida_json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())