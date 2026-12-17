import sys
sys.path.insert(0, 'recursos/libs')
import os
import numpy as np
import onnxruntime
from PIL import Image
from transformers import TrOCRProcessor, VisionEncoderDecoderConfig

# 1. Cargar procesador e configuración (do modelo español)
repo_path = "trocr-spanish-onnx"
processor = TrOCRProcessor.from_pretrained("qantev/trocr-base-spanish", backend="pil")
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

# 4. Recortar o nome do mecanografiado-001
imaxe_path = "recursos/salida/mecanografiado-001_p1.png"
img = Image.open(imaxe_path).convert("RGB")

# Coordenadas do nome no mecanografiado-001
x1, y1, x2, y2 = 158, 665, 276, 705
crop = img.crop((x1, y1, x2, y2))
crop.save("recursos/salida/recorte_nome_mecanografiado.png")

# 5. Pasar ao modelo
pixel_values = processor(crop, return_tensors="np").pixel_values
encoder_outputs = encoder.run(None, {"pixel_values": pixel_values})[0]
generated_ids = generate(decoder, encoder_outputs, pixel_values.shape[0], config)
text = processor.batch_decode(generated_ids, skip_special_tokens=True, clean_up_tokenization_spaces=False)[0]
print("Texto recoñecido polo TrOCR español:", text)
print("(Valor esperado: PERICO)")