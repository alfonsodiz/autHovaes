#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Prueba exhaustiva de TrOCR handwritten (ONNX) sobre TODOS los recortes de
PaddleOCR-json de los 9 manuscritos (manuscrito-001 .. manuscrito-009).

Para cada manuscrito:
  1. Ejecuta PaddleOCR-json sobre recursos/salida/<m>_p1.png para obtener todas las detecciones.
  2. Para cada detección, recorta el bbox y lo pasa a TrOCR handwritten (modelo ONNX trocr-handwritten-onnx/).
  3. Guarda el texto de PaddleOCR y el texto de TrOCR handwritten para cada detección.
  4. Compara ambos con el _esperado.json (por similitud de texto sobre los valores de los campos).

Guarda un JSON con los resultados en recursos/salida/trocr_handwritten_todos.json.

NO modifica scripts/ocr.py.
"""

import json
import os
import subprocess
import sys
import unicodedata
from pathlib import Path

# ---------------------------------------------------------------------------
# Path de libs portables (antes de importar PIL/numpy/onnxruntime/transformers)
# ---------------------------------------------------------------------------
_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parent
_LIBS = _ROOT / "recursos" / "libs"
if str(_LIBS) not in sys.path:
    sys.path.insert(0, str(_LIBS))

from PIL import Image
import numpy as np
import onnxruntime

# ---------------------------------------------------------------------------
# Rutas
# ---------------------------------------------------------------------------
_SALIDA = _ROOT / "recursos" / "salida"
_MANUSCRITOS_DIR = _ROOT / "recursos" / "pdfs-exemplo" / "manuscritos"
_TROCR_ONNX = _ROOT / "trocr-handwritten-onnx"
_PADDLE_EXE = _ROOT / "recursos" / "paddleocr-json" / "PaddleOCR-json.exe"

MANUSCRITOS = [f"manuscrito-{i:03d}" for i in range(1, 10)]

UMBRAL_ACIERTO = 0.80

# ---------------------------------------------------------------------------
# Normalización de texto (igual que scripts/ocr.py)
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
# PaddleOCR-json
# ---------------------------------------------------------------------------

def ejecutar_paddleocr_json(imagen_path: Path) -> list:
    if not _PADDLE_EXE.is_file():
        raise FileNotFoundError(f"No existe PaddleOCR-json: {_PADDLE_EXE}")

    resultado = subprocess.run(
        [str(_PADDLE_EXE), f'-image_path={imagen_path}'],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(_PADDLE_EXE.parent),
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
# TrOCR handwritten (ONNX)
# ---------------------------------------------------------------------------

def cargar_trocr():
    from transformers import TrOCRProcessor, VisionEncoderDecoderConfig

    processor = TrOCRProcessor.from_pretrained(
        "ifesther/trocr-spanish-handwritten", backend="pil"
    )
    config = VisionEncoderDecoderConfig.from_pretrained(str(_TROCR_ONNX))
    providers = ["CPUExecutionProvider"]
    encoder = onnxruntime.InferenceSession(
        str(_TROCR_ONNX / "encoder_model.onnx"), providers=providers
    )
    decoder = onnxruntime.InferenceSession(
        str(_TROCR_ONNX / "decoder_model.onnx"), providers=providers
    )
    return processor, config, encoder, decoder


def trocr_ocr(processor, config, encoder, decoder, img_crop, max_length=128):
    pixel_values = processor(img_crop, return_tensors="np").pixel_values
    encoder_outputs = encoder.run(None, {"pixel_values": pixel_values})[0]

    batch_size = pixel_values.shape[0]
    decoder_input_ids = np.full(
        (batch_size, 1), config.decoder_start_token_id, dtype=np.int64
    )
    finished = np.zeros(batch_size, dtype=bool)
    for _ in range(max_length):
        decoder_outputs = decoder.run(
            None, {"input_ids": decoder_input_ids, "encoder_hidden_states": encoder_outputs}
        )[0]
        next_token_logits = decoder_outputs[:, -1, :]
        next_tokens = np.argmax(next_token_logits, axis=-1)
        just_finished = next_tokens == config.eos_token_id
        finished = finished | just_finished
        next_tokens[finished] = config.pad_token_id
        next_tokens = next_tokens.reshape(-1, 1)
        decoder_input_ids = np.concatenate([decoder_input_ids, next_tokens], axis=1)
        if np.all(finished):
            break

    texto = processor.batch_decode(
        decoder_input_ids, skip_special_tokens=True, clean_up_tokenization_spaces=False
    )[0]
    return texto


# ---------------------------------------------------------------------------
# Carga del esperado
# ---------------------------------------------------------------------------

def cargar_esperado(manuscrito: str) -> dict:
    path = _MANUSCRITOS_DIR / f"{manuscrito}_esperado.json"
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def valores_esperados(esperado: dict) -> list:
    salida = []
    for campo, datos in esperado.get("fields", {}).items():
        valor = datos.get("value")
        if valor:
            salida.append({
                "campo": campo,
                "valor": valor,
                "valor_norm": normalizar(valor),
            })
    return salida


# ---------------------------------------------------------------------------
# Proceso principal
# ---------------------------------------------------------------------------

def procesar_manuscrito(manuscrito: str, processor, config, encoder, decoder):
    print(f"\n=== {manuscrito} ===")
    imagen_path = _SALIDA / f"{manuscrito}_p1.png"
    if not imagen_path.is_file():
        print(f"  [AVISO] No existe la imagen: {imagen_path}")
        return None
    esperado = cargar_esperado(manuscrito)
    valores_exp = valores_esperados(esperado)
    detecciones = ejecutar_paddleocr_json(imagen_path)
    print(f"  Detecciones PaddleOCR: {len(detecciones)}")
    img = Image.open(imagen_path).convert("RGB")
    det_resultados = []
    n_correctas_paddle = 0
    n_correctas_trocr = 0
    n_vacias = 0

    for i, det in enumerate(detecciones):
        texto_paddle = det["raw_text"]
        box = det["bbox"]
        if len(box) != 4:
            continue
        x1 = min(p[0] for p in box)
        y1 = min(p[1] for p in box)
        x2 = max(p[0] for p in box)
        y2 = max(p[1] for p in box)
        try:
            crop = img.crop((x1, y1, x2, y2))
            texto_trocr = trocr_ocr(processor, config, encoder, decoder, crop)
        except Exception as e:
            print(f"  [ERROR TrOCR det {i}]: {e}")
            texto_trocr = ""
        texto_paddle_norm = normalizar(texto_paddle)
        texto_trocr_norm = normalizar(texto_trocr)
        mejor_paddle = 0.0
        campo_paddle = ""
        mejor_trocr = 0.0
        campo_trocr = ""
        for ve in valores_exp:
            s_p = similitud(texto_paddle_norm, ve["valor_norm"])
            if s_p > mejor_paddle:
                mejor_paddle = s_p
                campo_paddle = ve["campo"]
            s_t = similitud(texto_trocr_norm, ve["valor_norm"])
            if s_t > mejor_trocr:
                mejor_trocr = s_t
                campo_trocr = ve["campo"]
        paddle_correcto = mejor_paddle >= UMBRAL_ACIERTO
        trocr_correcto = mejor_trocr >= UMBRAL_ACIERTO
        vacio = not texto_trocr.strip()
        if paddle_correcto:
            n_correctas_paddle += 1
        if trocr_correcto:
            n_correctas_trocr += 1
        if vacio:
            n_vacias += 1
        det_resultados.append({
            "indice": i,
            "texto_paddle": texto_paddle,
            "texto_trocr": texto_trocr,
            "texto_paddle_norm": texto_paddle_norm,
            "texto_trocr_norm": texto_trocr_norm,
            "bbox": box,
            "centro": [round(centro_bbox(box)[0], 2), round(centro_bbox(box)[1], 2)],
            "mejor_similitud_paddle": round(mejor_paddle, 4),
            "campo_paddle": campo_paddle,
            "mejor_similitud_trocr": round(mejor_trocr, 4),
            "campo_trocr": campo_trocr,
            "paddle_correcto": paddle_correcto,
            "trocr_correcto": trocr_correcto,
            "vacio": vacio,
        })

    n_det = len(det_resultados)
    n_incorrectas = n_det - n_correctas_trocr - n_vacias
    resultado = {
        "manuscrito": manuscrito,
        "num_detecciones": n_det,
        "num_correctas_paddle": n_correctas_paddle,
        "num_correctas_trocr": n_correctas_trocr,
        "num_incorrectas": n_incorrectas,
        "num_vacias": n_vacias,
        "precision_paddle": round(n_correctas_paddle / n_det, 4) if n_det else 0.0,
        "precision_trocr": round(n_correctas_trocr / n_det, 4) if n_det else 0.0,
        "detecciones": det_resultados,
    }
    print(
        f"  Detecciones: {n_det} | Paddle correctas: {n_correctas_paddle} "
        f"| TrOCR correctas: {n_correctas_trocr} | Vacías: {n_vacias} | "
        f"Precisión TrOCR: {resultado['precision_trocr']:.2%}"
    )
    return resultado


def main():
    if not _TROCR_ONNX.is_dir():
        print(f"ERROR: No existe el directorio del modelo ONNX: {_TROCR_ONNX}")
        return 1

    print("Cargando modelo TrOCR handwritten (ONNX) ...")
    processor, config, encoder, decoder = cargar_trocr()
    print("Modelo cargado.")

    resultados = {"manuscritos": [], "resumen_global": {}}

    total_det = 0
    total_paddle_correct = 0
    total_trocr_correct = 0
    total_vacias = 0

    for m in MANUSCRITOS:
        res = procesar_manuscrito(m, processor, config, encoder, decoder)
        if res is None:
            continue
        resultados["manuscritos"].append(res)
        total_det += res["num_detecciones"]
        total_paddle_correct += res["num_correctas_paddle"]
        total_trocr_correct += res["num_correctas_trocr"]
        total_vacias += res["num_vacias"]

    total_incorrectas = total_det - total_trocr_correct - total_vacias
    resumen = {
        "total_detecciones": total_det,
        "total_correctas_paddle": total_paddle_correct,
        "total_correctas_trocr": total_trocr_correct,
        "total_incorrectas": total_incorrectas,
        "total_vacias": total_vacias,
        "precision_paddle_global": round(total_paddle_correct / total_det, 4) if total_det else 0.0,
        "precision_trocr_global": round(total_trocr_correct / total_det, 4) if total_det else 0.0,
        "mejora_puntos": round(
            (total_trocr_correct - total_paddle_correct) / total_det * 100, 2
        ) if total_det else 0.0,
        "umbral_acierto": UMBRAL_ACIERTO,
        "nota": (
            "Los ficheros _esperado.json de los manuscritos son plantillas idénticas "
            "(fuente: mecanografiado-001.pdf), por lo que la precisión absoluta es "
            "indicativa. La comparación relativa PaddleOCR vs TrOCR sobre los mismos "
            "recortes sí es válida."
        ),
    }
    resultados["resumen_global"] = resumen

    salida_path = _SALIDA / "trocr_handwritten_todos.json"
    with open(salida_path, "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 60)
    print("RESUMEN GLOBAL")
    print("=" * 60)
    print(f"Total detecciones:      {total_det}")
    print(f"PaddleOCR correctas:    {total_paddle_correct} ({resumen['precision_paddle_global']:.2%})")
    print(f"TrOCR correctas:        {total_trocr_correct} ({resumen['precision_trocr_global']:.2%})")
    print(f"Incorrectas:            {total_incorrectas}")
    print(f"Vacías:                 {total_vacias}")
    print(f"Mejora (puntos):        {resumen['mejora_puntos']} pp")
    print(f"\nResultado guardado en: {salida_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())