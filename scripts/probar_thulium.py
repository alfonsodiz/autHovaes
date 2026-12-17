#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Prueba de Thulium HTR (multilingüe) sobre el recorte de "PERICO" del
manuscrito-001.

Este script:
  1. Carga el recorte recursos/salida/recorte_perico.png (coordenadas 136,720,670,767).
  2. Intenta usar Thulium (recognize con language='es') para reconocer el texto.
  3. Compara el resultado con "PERICO".
  4. Intenta exportar el modelo HTR de Thulium a ONNX usando torch.onnx.export.
  5. Guarda el modelo ONNX en C:/autHovaes/thulium-onnx/ si la exportación tiene éxito.

NO modifica scripts/ocr.py.
"""

import json
import os
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Path de libs temporales de Thulium (Python 3.12 temporal)
# ---------------------------------------------------------------------------
_THULIUM_LIBS = Path("C:/autHovaes/libs_thulium")
if str(_THULIUM_LIBS) not in sys.path:
    sys.path.insert(0, str(_THULIUM_LIBS))

# ---------------------------------------------------------------------------
# Rutas del proyecto
# ---------------------------------------------------------------------------
_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parent
_SALIDA = _ROOT / "recursos" / "salida"
_RECORTE_PERICO = _SALIDA / "recorte_perico.png"
_ONNX_DIR = Path("C:/autHovaes/thulium-onnx")

TEXTO_ESPERADO = "PERICO"

# ---------------------------------------------------------------------------
# 1. Probar Thulium recognize
# ---------------------------------------------------------------------------

def probar_thulium_recognize():
    """Intenta reconocer el texto del recorte PERICO usando Thulium."""
    print("=" * 60)
    print("PRUEBA DE THULIUM RECOGNIZE (language='es')")
    print("=" * 60)

    try:
        from thulium.api import recognize
    except ImportError as e:
        print(f"[ERROR] No se pudo importar thulium.api.recognize: {e}")
        return None, None, False

    if not _RECORTE_PERICO.is_file():
        print(f"[ERROR] No existe el recorte: {_RECORTE_PERICO}")
        return None, None, False

    print(f"Recorte: {_RECORTE_PERICO}")
    print(f"Texto esperado: {TEXTO_ESPERADO}")

    try:
        resultado = recognize(
            str(_RECORTE_PERICO),
            model="cnn_transformer_ctc_base",
            language="es",
            return_confidence=True,
            device="cpu",
        )
        texto_obtenido = resultado.text if hasattr(resultado, "text") else str(resultado)
        confianza = resultado.confidence if hasattr(resultado, "confidence") else None
        print(f"Texto obtenido: '{texto_obtenido}'")
        print(f"Confianza: {confianza}")
        print(f"Coincide con '{TEXTO_ESPERADO}': {texto_obtenido.strip() == TEXTO_ESPERADO}")
        return texto_obtenido, confianza, (texto_obtenido.strip() == TEXTO_ESPERADO)
    except Exception as e:
        print(f"[ERROR] Thulium recognize falló: {e}")
        import traceback
        traceback.print_exc()
        return None, None, False


# ---------------------------------------------------------------------------
# 2. Exportar modelo HTR de Thulium a ONNX
# ---------------------------------------------------------------------------

def exportar_modelo_onnx():
    """Intenta exportar el modelo HTR de Thulium a ONNX usando torch.onnx.export."""
    print("\n" + "=" * 60)
    print("EXPORTACIÓN DE MODELO THULIUM A ONNX")
    print("=" * 60)

    try:
        import torch
    except ImportError as e:
        print(f"[ERROR] No se pudo importar torch: {e}")
        return False

    try:
        from thulium.pipeline.htr_pipeline import HTRPipeline
    except ImportError as e:
        print(f"[ERROR] No se pudo importar HTRPipeline: {e}")
        return False

    try:
        # Crear pipeline (inicializa modelos con weights aleatorios, sin cargar checkpoint real)
        pipeline = HTRPipeline(device="cpu", language="es")
        recognizer = pipeline.recognizer
        recognizer.eval()

        # Crear input dummy para exportación (batch=1, channels=3, height=64, width=256)
        dummy_input = torch.randn(1, 3, 64, 256)

        _ONNX_DIR.mkdir(parents=True, exist_ok=True)
        onnx_path = _ONNX_DIR / "thulium_htr_es.onnx"

        print(f"Exportando modelo a: {onnx_path}")
        torch.onnx.export(
            recognizer,
            dummy_input,
            str(onnx_path),
            export_params=True,
            opset_version=13,
            do_constant_folding=True,
            input_names=["pixel_values"],
            output_names=["log_probs"],
            dynamic_axes={
                "pixel_values": {0: "batch", 3: "width"},
                "log_probs": {0: "batch", 1: "sequence"},
            },
        )
        print(f"[OK] Modelo ONNX guardado en: {onnx_path}")
        print(f"   Tamaño: {onnx_path.stat().st_size / 1024 / 1024:.2f} MB")
        return True
    except Exception as e:
        print(f"[ERROR] Exportación a ONNX falló: {e}")
        import traceback
        traceback.print_exc()
        return False


# ---------------------------------------------------------------------------
# 3. Probar modelo ONNX con onnxruntime (si está disponible)
# ---------------------------------------------------------------------------

def probar_modelo_onnx():
    """Intenta cargar y ejecutar el modelo ONNX exportado con onnxruntime."""
    print("\n" + "=" * 60)
    print("PRUEBA DE MODELO ONNX CON ONNXRUNTIME")
    print("=" * 60)

    onnx_path = _ONNX_DIR / "thulium_htr_es.onnx"
    if not onnx_path.is_file():
        print(f"[AVISO] No existe el modelo ONNX: {onnx_path}")
        return False

    try:
        import onnxruntime as ort
    except ImportError as e:
        print(f"[ERROR] No se pudo importar onnxruntime: {e}")
        return False

    try:
        session = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
        print(f"[OK] Sesión ONNX creada: {onnx_path.name}")

        # Ejecutar con input dummy
        import numpy as np
        dummy_input = np.random.randn(1, 3, 64, 256).astype(np.float32)
        outputs = session.run(None, {"pixel_values": dummy_input})
        print(f"   Salidas: {[o.shape for o in outputs]}")
        return True
    except Exception as e:
        print(f"[ERROR] Prueba ONNX falló: {e}")
        import traceback
        traceback.print_exc()
        return False


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    resultados = {
        "recorte_perico": str(_RECORTE_PERICO),
        "texto_esperado": TEXTO_ESPERADO,
        "thulium_disponible": False,
        "texto_obtenido": None,
        "confianza": None,
        "coincide": False,
        "onnx_exportado": False,
        "onnx_path": str(_ONNX_DIR / "thulium_htr_es.onnx"),
        "onnx_probado": False,
    }

    # 1. Probar Thulium recognize
    texto, confianza, coincide = probar_thulium_recognize()
    resultados["thulium_disponible"] = texto is not None or confianza is not None
    resultados["texto_obtenido"] = texto
    resultados["confianza"] = confianza
    resultados["coincide"] = coincide

    # 2. Exportar a ONNX
    onnx_ok = exportar_modelo_onnx()
    resultados["onnx_exportado"] = onnx_ok

    # 3. Probar ONNX
    if onnx_ok:
        onnx_ok2 = probar_modelo_onnx()
        resultados["onnx_probado"] = onnx_ok2

    # Guardar resultados JSON
    salida_json = _SALIDA / "thulium_prueba.json"
    with open(salida_json, "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 60)
    print("RESUMEN DE PRUEBA THULIUM")
    print("=" * 60)
    print(f"Texto esperado:  {TEXTO_ESPERADO}")
    print(f"Texto obtenido:  {resultados['texto_obtenido']}")
    print(f"Coincide:        {resultados['coincide']}")
    print(f"ONNX exportado:  {resultados['onnx_exportado']}")
    print(f"ONNX probado:    {resultados['onnx_probado']}")
    print(f"Resultados:      {salida_json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
