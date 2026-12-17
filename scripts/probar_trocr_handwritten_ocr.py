import sys
sys.path.insert(0, 'recursos/libs')
import os
import json
import numpy as np
import onnxruntime
from PIL import Image
from transformers import TrOCRProcessor, VisionEncoderDecoderConfig

# 1. Cargar procesador y configuración de TrOCR handwritten
repo_path = "trocr-handwritten-onnx"
processor = TrOCRProcessor.from_pretrained("ifesther/trocr-spanish-handwritten", backend="pil")
config = VisionEncoderDecoderConfig.from_pretrained(repo_path)

# 2. Cargar modelos ONNX
providers = ['CPUExecutionProvider']
encoder = onnxruntime.InferenceSession(os.path.join(repo_path, "encoder_model.onnx"), providers=providers)
decoder = onnxruntime.InferenceSession(os.path.join(repo_path, "decoder_model.onnx"), providers=providers)

# 3. Función de generación
def generate(decoder, encoder_outputs, batch_size, config, max_length=128):
    decoder_input_ids = np.full((batch_size, 1), config.decoder_start_token_id, dtype=np.int64)
    finished = np.zeros(batch_size, dtype=bool)
    for step in range(max_length):
        decoder_outputs = decoder.run(None, {"input_ids": decoder_input_ids, "encoder_hidden_states": encoder_outputs})[0]
        next_token_logits = decoder_outputs[:, -1, :]
        next_tokens = np.argmax(next_token_logits, axis=-1)
        just_finished = (next_tokens == config.eos_token_id)
        finished = finished | just_finished
        next_tokens[finished] = config.pad_token_id
        next_tokens = next_tokens.reshape(-1, 1)
        decoder_input_ids = np.concatenate([decoder_input_ids, next_tokens], axis=1)
        if np.all(finished):
            break
    return decoder_input_ids

# 4. Cargar las detecciones del OCR (PaddleOCR-json)
# Usamos el JSON de matching como base, pero necesitamos las detecciones originales.
# Para ello, ejecutamos el pipeline o usamos un archivo de detecciones guardado.
# Opción: leer el JSON de matching y extraer los bbox de los campos detectados.

# Pero para tener TODAS las detecciones (no solo los campos), necesitamos ejecutar
# el OCR de nuevo o tener un archivo con las detecciones.
# Vamos a ejecutar el OCR directamente usando el script ocr.py (pero sin matching).

import subprocess

# Ejecutar PaddleOCR-json sobre la imagen del manuscrito
imagen_path = "recursos/salida/manuscrito-001_p1.png"
paddleocr_path = "recursos/paddleocr-json/PaddleOCR-json.exe"

resultado = subprocess.run(
    [paddleocr_path, f'-image_path={os.path.abspath(imagen_path)}'],
    capture_output=True,
    text=True,
    encoding="utf-8",
    errors="replace",
    cwd=os.path.dirname(os.path.abspath(paddleocr_path)),
    timeout=300,
)

if resultado.returncode != 0:
    print(f"ERROR: PaddleOCR-json falló: {resultado.stderr}")
    sys.exit(1)

# Parsear la salida del OCR
salida = resultado.stdout.strip()
# Buscar el JSON en la salida (puede haber texto antes)
inicio = salida.find("{")
fin = salida.rfind("}")
if inicio == -1 or fin == -1:
    print("ERROR: No se encontró JSON en la salida del OCR")
    sys.exit(1)

datos = json.loads(salida[inicio:fin+1])
detecciones = datos.get("data", [])

print(f"Total de detecciones del OCR: {len(detecciones)}")

# 5. Probar TrOCR handwritten con cada detección (o con las que nos interesen)
img = Image.open(imagen_path).convert("RGB")

# Opcional: filtrar detecciones por texto (para no procesar todo)
# Por ejemplo, solo las que contengan "PERICO", "DE LOS PALOTES", etc.
# O procesar todas y ver qué sale.

print(f"{'#':<4} {'Texto OCR':<30} {'TrOCR handwritten':<50}")
print("-" * 90)

for i, det in enumerate(detecciones):
    texto_ocr = det.get("text", "")
    box = det.get("box", [])
    if len(box) != 4:
        continue
    
    x1 = min(p[0] for p in box)
    y1 = min(p[1] for p in box)
    x2 = max(p[0] for p in box)
    y2 = max(p[1] for p in box)
    
    # Recortar y pasar a TrOCR
    crop = img.crop((x1, y1, x2, y2))
    pixel_values = processor(crop, return_tensors="np").pixel_values
    encoder_outputs = encoder.run(None, {"pixel_values": pixel_values})[0]
    generated_ids = generate(decoder, encoder_outputs, pixel_values.shape[0], config)
    text_trocr = processor.batch_decode(generated_ids, skip_special_tokens=True, clean_up_tokenization_spaces=False)[0]
    
    print(f"{i:<4} {texto_ocr[:30]:<30} {text_trocr[:50]:<50}")