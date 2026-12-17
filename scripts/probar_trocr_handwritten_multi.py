import sys
sys.path.insert(0, 'recursos/libs')
import os
import numpy as np
import onnxruntime
from PIL import Image
from transformers import TrOCRProcessor, VisionEncoderDecoderConfig
import json

# 1. Cargar procesador e configuración
repo_path = "trocr-handwritten-onnx"
processor = TrOCRProcessor.from_pretrained("ifesther/trocr-spanish-handwritten", backend="pil")
config = VisionEncoderDecoderConfig.from_pretrained(repo_path)

# 2. Cargar modelos ONNX
providers = ['CPUExecutionProvider']
encoder = onnxruntime.InferenceSession(os.path.join(repo_path, "encoder_model.onnx"), providers=providers)
decoder = onnxruntime.InferenceSession(os.path.join(repo_path, "decoder_model.onnx"), providers=providers)

# 3. Función de xeración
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

# 4. Ler o JSON de matching para obter os bbox
json_path = "recursos/salida/manuscrito-001_matching.json"
with open(json_path, "r", encoding="utf-8") as f:
    data = json.load(f)

# 5. Probar varios campos (os que teñan bbox)
imaxe_path = "recursos/salida/manuscrito-001_p1.png"
img = Image.open(imaxe_path).convert("RGB")

campos_a_probar = ["nome", "primeiroApelido", "segundoApelido", "tipoVia", "nomeVia", "lugar", "telefono", "telefonoMovil", "correo", "dataNacemento", "tituloEstranxeiro", "nomeCentro", "paisTitulo"]

print(f"{'Campo':<20} {'TrOCR handwritten':<50} {'Esperado (do _esperado.json)':<50}")
print("-" * 120)

for campo in campos_a_probar:
    if campo in data["fields"] and "bbox" in data["fields"][campo]:
        bbox = data["fields"][campo]["bbox"]
        x1 = min(p[0] for p in bbox)
        y1 = min(p[1] for p in bbox)
        x2 = max(p[0] for p in bbox)
        y2 = max(p[1] for p in bbox)
        
        crop = img.crop((x1, y1, x2, y2))
        pixel_values = processor(crop, return_tensors="np").pixel_values
        encoder_outputs = encoder.run(None, {"pixel_values": pixel_values})[0]
        generated_ids = generate(decoder, encoder_outputs, pixel_values.shape[0], config)
        text = processor.batch_decode(generated_ids, skip_special_tokens=True, clean_up_tokenization_spaces=False)[0]
        
        # Ler o valor esperado do _esperado.json
        esperado_path = "recursos/pdfs-exemplo/manuscritos/manuscrito-001_esperado.json"
        with open(esperado_path, "r", encoding="utf-8") as f:
            esperado = json.load(f)
        valor_esperado = esperado["fields"].get(campo, {}).get("value", "?")
        
        print(f"{campo:<20} {text:<50} {str(valor_esperado):<50}")

print("\n(Nota: se un campo non aparece, é porque non ten bbox no JSON de matching.)")